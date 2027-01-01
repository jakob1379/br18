/*!
 * LegalBot loader: the one <script> to embed. Classic script, no dependencies, tiny on purpose.
 * It draws the launcher and an empty panel (Shadow DOM), tints cited sections on the docs site,
 * and only on first open imports legalbot-chat.mjs, which loads the vendored Deep Chat bundle
 * (~387 KB) - so ordinary page views never pay for the chat UI.
 *
 * Config (later wins): defaults < window.LegalBotConfig < data-* attributes on this <script>.
 *   endpoint (data-endpoint)   BFF base URL. Default: the page origin.
 *   docsUrl  (data-docs-url)   docs site_url. Default: `site_url` from GET {endpoint}/api/config.
 *   sameSite (data-same-site)  set on the docs site itself: citations are re-rooted on this site,
 *                              navigate in place, and same-page ones scroll to + flash the section.
 *   title    (data-title)      panel title.
 *   lang     (data-lang)       "en" (default) or "da" for all UI strings (this shell and the chat).
 *   getTurnstileToken          optional async () => string, sent as X-Turnstile-Token every turn.
 *
 * Third-party pages: the modules are fetched in CORS mode from the docs site (served with
 * Access-Control-Allow-Origin, deploy/Caddyfile); allow the docs site's /assets/ in script-src.
 */
(function (root) {
  "use strict";
  const doc = root.document;
  const script = doc && doc.currentScript;
  if (!doc || root.__legalbotMounted) return;
  root.__legalbotMounted = true;

  const CSS = `
:host{all:initial;position:fixed;z-index:2147483000;right:1rem;bottom:1rem;
--lb-d-fg:#1f2328;--lb-d-muted:#57606a;--lb-d-bg:#fff;--lb-d-line:#d0d7de;--lb-d-soft:#f3f4f6;--lb-d-accent:#4051b5;--lb-d-on:#fff;
--lb-fg:var(--md-default-fg-color,var(--lb-d-fg));--lb-muted:var(--md-default-fg-color--light,var(--lb-d-muted));
--lb-bg:var(--md-default-bg-color,var(--lb-d-bg));--lb-line:var(--md-default-fg-color--lighter,var(--lb-d-line));
--lb-soft:var(--md-code-bg-color,var(--lb-d-soft));--lb-accent:var(--md-primary-fg-color,var(--lb-d-accent));
--lb-on:var(--md-primary-bg-color,var(--lb-d-on));--lb-link:var(--md-typeset-a-color,var(--lb-accent));
font:15px/1.5 var(--md-text-font-family,system-ui),system-ui,-apple-system,"Segoe UI",sans-serif;color:var(--lb-fg)}
/* Fallback palette for pages without Material/Zensical colour variables (third-party embeds). */
@media (prefers-color-scheme:dark){:host{--lb-d-fg:#e6edf3;--lb-d-muted:#9da7b3;--lb-d-bg:#161b22;--lb-d-line:#3d444d;--lb-d-soft:#21262d;--lb-d-accent:#8c9eff;--lb-d-on:#0d1117}}
*,::before,::after{box-sizing:border-box}
[hidden]{display:none!important}
button{font:inherit;cursor:pointer}
:focus-visible{outline:2px solid var(--lb-accent);outline-offset:2px}
.lb-panel:focus{outline:none}
.lb-launcher{display:flex;align-items:center;gap:.5rem;border:0;border-radius:999px;padding:.75rem 1.1rem;background:var(--lb-accent);color:var(--lb-on);font-weight:600;box-shadow:0 4px 14px rgb(0 0 0/.25)}
.lb-launcher svg{width:1.25rem;height:1.25rem;fill:currentColor}
.lb-panel{position:absolute;right:0;bottom:0;width:min(420px,calc(100vw - 2rem));height:min(640px,calc(100vh - 2rem));display:flex;flex-direction:column;background:var(--lb-bg);color:var(--lb-fg);border:1px solid var(--lb-line);border-radius:12px;box-shadow:0 12px 40px rgb(0 0 0/.3);overflow:hidden}
.lb-head{display:flex;align-items:center;gap:.25rem;padding:.6rem .75rem;background:var(--lb-accent);color:var(--lb-on)}
.lb-head h2{flex:1;margin:0;font-size:1.05em}
.lb-head button{border:0;background:transparent;color:inherit;padding:.3rem .55rem;border-radius:6px}
.lb-head button:hover{background:rgb(255 255 255/.18)}
.lb-head :focus-visible{outline-color:currentColor}
.lb-disclaimer,.lb-loading{margin:0;padding:.5em .75em;font-size:.8em;color:var(--lb-muted)}
.lb-disclaimer{border-bottom:1px solid var(--lb-line)}
.lb-body{flex:1;min-height:0;display:flex}
.lb-sr{position:absolute;width:1px;height:1px;padding:0;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;border:0}
@media (max-width:640px){:host{right:.5rem;bottom:.5rem}.lb-panel{position:fixed;inset:0;width:auto;height:auto;border-radius:0}}`;

  const SHELL = `<button type="button" class="lb-launcher" aria-controls="lb-panel" aria-expanded="false">
<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M4 3h16a2 2 0 0 1 2 2v11a2 2 0 0 1-2 2H9l-5 4v-4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z"/></svg>
<span class="lb-launch-text"></span></button>
<section class="lb-panel" id="lb-panel" role="dialog" aria-modal="false" aria-labelledby="lb-title" tabindex="-1" hidden>
<header class="lb-head"><h2 id="lb-title"></h2><button type="button" class="lb-new"></button>
<button type="button" class="lb-close">✕</button></header>
<p class="lb-disclaimer" hidden></p><div class="lb-body"><p class="lb-loading"></p></div>
<div class="lb-sr" role="status" aria-live="polite"></div></section>`;

  const STRINGS = {
    en: { launch: "Ask a question", reset: "New chat", close: "Close assistant", loading: "Loading…",
      failed: "The assistant could not be loaded. Please reload the page." },
    da: { launch: "Stil et spørgsmål", reset: "Ny samtale", close: "Luk assistenten", loading: "Indlæser…",
      failed: "Assistenten kunne ikke indlæses. Genindlæs siden." },
  };

  function readConfig() {
    const cfg = Object.assign({ endpoint: "", docsUrl: "", sameSite: false, title: "Legal assistant", lang: "en" }, root.LegalBotConfig);
    const data = (script && script.dataset) || {};
    for (const key of ["endpoint", "docsUrl", "title", "lang"]) if (data[key]) cfg[key] = data[key];
    if (data.sameSite) cfg.sameSite = data.sameSite !== "false";
    const endpoint = new URL(cfg.endpoint || "/", root.location.href);
    cfg.endpoint = /^https?:$/.test(endpoint.protocol) ? endpoint.origin + endpoint.pathname.replace(/\/$/, "") : root.location.origin;
    return cfg;
  }

  /** The elements of a cited section: its heading and following siblings up to the next heading
   * of the same or a higher level, so a clause includes its subclauses. */
  function sectionNodes(target) {
    const level = (el) => Number((/^H([1-6])$/.exec(el.tagName) || [])[1] || 0);
    const own = level(target);
    const section = [target];
    if (own) for (let n = target.nextElementSibling; n && !(level(n) && level(n) <= own); n = n.nextElementSibling) section.push(n);
    return section;
  }
  const byFragment = (hash) => {
    let id = hash.slice(1);
    try { id = decodeURIComponent(id); } catch (_) { /* keep the raw fragment */ }
    return id ? doc.getElementById(id) : null;
  };

  /** Tint the whole cited section (legalbot.css alone stops at the next heading of any level). */
  function markTarget() {
    doc.querySelectorAll(".legalbot-target").forEach((n) => n.classList.remove("legalbot-target"));
    const target = byFragment(root.location.hash);
    if (target && target.closest("article.md-typeset")) sectionNodes(target).forEach((n) => n.classList.add("legalbot-target"));
  }

  function flashSection(target) {
    const section = sectionNodes(target);
    section.forEach((n) => {
      n.classList.remove("legalbot-flash");
      void n.offsetWidth; // restart the animation
      n.classList.add("legalbot-flash");
    });
    root.setTimeout(() => section.forEach((n) => n.classList.remove("legalbot-flash")), 2000);
  }

  /** Same-site mode: bring a section of the current page into view and flash it. */
  function goToSection(hash) {
    const behavior = root.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth";
    const target = byFragment(hash);
    if (!target) root.scrollTo({ top: 0, behavior }); // bare page URL = the page's H1 section
    else if (root.location.hash !== hash) root.location.hash = hash; // sets :target; browser scrolls
    else target.scrollIntoView({ block: "start", behavior });
    if (target) flashSection(target);
  }

  function mount() {
    const cfg = readConfig();
    const storeKey = "legalbot:v2:" + cfg.endpoint;
    const store = {
      load() {
        try { const s = JSON.parse(root.sessionStorage.getItem(storeKey) || "null"); return s && typeof s === "object" ? s : {}; } catch (_) { return {}; }
      },
      save(patch) {
        try { root.sessionStorage.setItem(storeKey, JSON.stringify(Object.assign(store.load(), patch))); } catch (_) { /* blocked or full */ }
      },
    };
    const host = doc.createElement("div");
    host.id = "legalbot-widget";
    const shadow = host.attachShadow({ mode: "open" });
    shadow.innerHTML = SHELL; // static markup only, never model or server text
    const sheet = new root.CSSStyleSheet();
    sheet.replaceSync(CSS); // constructable sheets are not blocked by a strict style-src CSP
    shadow.adoptedStyleSheets = [sheet];
    const $ = (sel) => shadow.querySelector(sel);
    const [launcher, panel, status, body] = [".lb-launcher", ".lb-panel", "[role=status]", ".lb-body"].map($);
    const T = STRINGS[cfg.lang] || STRINGS.en;
    $("#lb-title").textContent = cfg.title;
    $(".lb-launch-text").textContent = T.launch;
    $(".lb-new").textContent = T.reset;
    $(".lb-close").setAttribute("aria-label", T.close);
    $(".lb-loading").textContent = T.loading;
    doc.body.prepend(host); // first in tab order: keyboard users reach the launcher at once

    let chat = null; // the glue's API once mounted: {focus(), reset()}
    let loading = null;
    const narrow = () => root.matchMedia("(max-width: 640px)").matches;
    const announce = (text) => { status.textContent = ""; root.setTimeout(() => (status.textContent = text), 60); };
    const ui = { cfg, store, shadow, body, panel, announce, goToSection, narrow, setOpen: (o, f) => setOpen(o, f),
      disclaimer: (text) => { $(".lb-disclaimer").textContent = text; $(".lb-disclaimer").hidden = !text; } };

    function load() {
      loading = loading || import(new URL("legalbot-chat.mjs", script ? script.src : root.location.href).href)
        .then((m) => m.mount(ui))
        .then((api) => { chat = api; })
        .catch(() => { $(".lb-loading").textContent = T.failed; });
      return loading;
    }

    function setOpen(isOpen, focus) {
      panel.hidden = !isOpen;
      launcher.hidden = isOpen;
      launcher.setAttribute("aria-expanded", String(isOpen));
      store.save({ open: isOpen });
      if (isOpen && focus) {
        // Focus must not fall to <body> while the chat loads (Escape would stop working): hold it
        // on the dialog, then hand it to the input - unless the visitor has moved on meanwhile.
        panel.focus();
        load().then(() => {
          const at = shadow.activeElement;
          if (chat && !panel.hidden && (at === panel || panel.contains(at))) chat.focus();
        });
      } else if (isOpen) load();
      else if (focus) launcher.focus();
    }

    launcher.addEventListener("click", () => setOpen(true, true));
    $(".lb-close").addEventListener("click", () => setOpen(false, true));
    $(".lb-new").addEventListener("click", () => load().then(() => chat && chat.reset()));
    // Keys typed in the panel are the chat's: the theme's page hotkeys (e.g. "s" = search) only
    // see one shadow level deep and would otherwise steal focus from Deep Chat's nested input.
    panel.addEventListener("keydown", (e) => {
      e.stopPropagation();
      if (e.key === "Escape") setOpen(false, true);
    });

    if (store.load().open === true) setOpen(true, false); // reopened after a cross-page citation
    markTarget();
    root.addEventListener("hashchange", markTarget);
  }

  if (doc.readyState === "loading") doc.addEventListener("DOMContentLoaded", mount, { once: true });
  else mount();
})(globalThis);
