import type { ToSite, ToWindow } from "./messages"

// The site loads this file as a classic script, so it must import nothing at run time.
;(() => {
  const script = document.currentScript as HTMLScriptElement | null
  if (!script || document.getElementById("legalbot")) return
  const page = new URL("./", script.src)

  const memory = {
    get(key: "open" | "target") {
      try {
        return sessionStorage.getItem(`legalbot:${key}`) ?? ""
      } catch {
        return ""
      }
    },
    set(key: "open" | "target", value: string) {
      try {
        sessionStorage.setItem(`legalbot:${key}`, value)
      } catch {
        // Blocked storage: the panel only forgets its state on a full page load.
      }
    },
  }

  const host = document.createElement("div")
  host.id = "legalbot"
  const root = host.attachShadow({ mode: "open" })
  const sheet = new CSSStyleSheet()
  // Zensical sets the root font size to 125%, so 1rem is 20px here.
  sheet.replaceSync(`
    :host {
      all: initial;
      --accent: var(--md-primary-fg-color, #0b5a83);
      position: fixed; inset: auto 1rem 1rem auto; z-index: 100;
      font: 600 0.75rem/1.4 system-ui, sans-serif;
    }
    button {
      display: flex; align-items: center; gap: 0.5rem;
      margin-left: auto; padding: 0.5rem 0.75rem;
      border: 0; border-radius: 0.625rem;
      background: var(--accent); color: var(--md-default-bg-color, #fff);
      font: inherit; cursor: pointer;
      box-shadow: 0 2px 8px rgb(0 0 0 / 0.24);
    }
    button:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
    svg { width: 1rem; height: 1rem; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
    iframe {
      display: block; box-sizing: border-box;
      width: min(21rem, 100vw - 2rem); height: min(34rem, 100dvh - 2rem);
      border: 1px solid var(--md-default-fg-color--lighter, #0002); border-radius: 0.625rem;
      background: var(--md-default-bg-color, #fff);
      box-shadow: 0 8px 32px rgb(0 0 0 / 0.24);
    }
    iframe[hidden], iframe[data-ready]:not([hidden]) + button { display: none; }
    iframe:not([hidden]) + button { position: absolute; right: 0.5rem; top: 0.5rem; }
    @media (max-width: 40rem) {
      iframe { position: fixed; inset: 0; width: 100%; height: 100%; border: 0; border-radius: 0; }
      iframe:not([hidden]) + button { position: fixed; }
      iframe[hidden] + button { padding: 0.625rem; border-radius: 50%; }
      iframe[hidden] + button span { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
    }
    @media print { :host { display: none; } }
  `)
  root.adoptedStyleSheets = [sheet]

  const highlight = new CSSStyleSheet()
  highlight.replaceSync(`
    .legalbot-target {
      --legalbot-tint: color-mix(in srgb, var(--md-typeset-a-color, #0b5a83) 12%, transparent);
      background-color: var(--legalbot-tint);
      box-shadow: -0.4rem 0 0 var(--legalbot-tint), -0.55rem 0 0 var(--md-typeset-a-color, #0b5a83);
      outline: none;
    }
  `)
  document.adoptedStyleSheets.push(highlight)

  const launcher = document.createElement("button")
  launcher.type = "button"
  const icon = document.createElementNS("http://www.w3.org/2000/svg", "svg")
  icon.setAttribute("viewBox", "0 0 24 24")
  icon.setAttribute("aria-hidden", "true")
  const path = document.createElementNS("http://www.w3.org/2000/svg", "path")
  path.setAttribute(
    "d",
    "M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"
  )
  icon.append(path)
  const name = document.createElement("span")
  launcher.append(icon, name)

  const frame = document.createElement("iframe")
  frame.title = "Spørg om loven"
  root.append(frame, launcher)

  const narrow = matchMedia("(max-width: 40rem)")
  const dark = () => document.body.dataset.mdColorScheme === "slate"

  function post(message: ToWindow) {
    if (frame.dataset.ready !== undefined) {
      frame.contentWindow?.postMessage(message, page.origin)
    }
  }

  function setOpen(open: boolean, focus = true) {
    if (open && !frame.src) frame.src = page.href + (dark() ? "#dark" : "")
    frame.hidden = !open
    launcher.setAttribute("aria-expanded", String(open))
    name.textContent = open ? "Luk" : "Spørg om loven"
    memory.set("open", open ? "1" : "")
    if (!focus) return
    if (open) {
      frame.focus()
      post({ type: "focus" })
    } else launcher.focus()
  }

  /** A heading's whole section, or the block an anchor inside running text sits in. */
  function targetBlocks(target: Element): Element[] {
    const level = (element: Element) =>
      Number(/^H([1-6])$/.exec(element.tagName)?.[1] ?? 0)
    const own = level(target)
    if (!own) return [target.closest("p, li, td, dd, blockquote") ?? target]
    const blocks = [target]
    for (
      let next = target.nextElementSibling;
      next && !(level(next) && level(next) <= own);
      next = next.nextElementSibling
    ) {
      blocks.push(next)
    }
    return blocks
  }

  function clearTarget() {
    for (const block of document.querySelectorAll(".legalbot-target")) {
      block.classList.remove("legalbot-target")
    }
  }

  function showTarget() {
    const wanted = memory.get("target")
    if (!wanted) return
    const url = new URL(wanted)
    if (url.pathname !== location.pathname) return
    memory.set("target", "")
    clearTarget()
    const target = document.getElementById(
      decodeURIComponent(url.hash.slice(1))
    )
    if (!target) return
    const blocks = targetBlocks(target)
    for (const block of blocks) block.classList.add("legalbot-target")
    // After the site's own jump to the fragment, which would hide a short block under the header.
    setTimeout(() => {
      const [first] = blocks as [HTMLElement]
      first.scrollIntoView({ block: blocks.length > 1 ? "start" : "center" })
      if (frame.hidden) {
        first.tabIndex = -1
        first.focus({ preventScroll: true })
      }
    })
  }

  function navigate(wanted: string) {
    const url = new URL(wanted)
    if (url.protocol !== location.protocol || url.origin !== location.origin) {
      return
    }
    if (narrow.matches) setOpen(false, false)
    memory.set("target", url.href)
    const samePage = url.pathname === location.pathname
    if (url.href !== location.href) {
      // navigation.instant takes over clicks on links in the page, and only those.
      const link = document.createElement("a")
      link.href = url.href
      document.body.append(link)
      link.click()
      link.remove()
    }
    if (samePage) showTarget()
  }

  launcher.addEventListener("click", () => setOpen(!!frame.hidden))
  addEventListener(
    "message",
    ({ data, origin, source }: MessageEvent<ToSite>) => {
      if (source !== frame.contentWindow || origin !== page.origin) return
      if (data.type === "ready") {
        frame.dataset.ready = ""
        post({ type: "theme", dark: dark() })
        if (root.activeElement === frame) post({ type: "focus" })
      }
      if (data.type === "close") setOpen(false)
      if (data.type === "navigate") navigate(data.url)
    }
  )
  new MutationObserver(() => post({ type: "theme", dark: dark() })).observe(
    document.body,
    { attributeFilter: ["data-md-color-scheme"] }
  )

  setOpen(memory.get("open") === "1", false)
  document.body.append(host)
  // Zensical's document$ emits now and again each time navigation.instant has replaced the page.
  const { document$ } = window as unknown as {
    document$?: { subscribe(next: () => void): void }
  }
  if (document$) document$.subscribe(showTarget)
  else showTarget()
})()
