/*
 * LegalBot chat: glue between <deep-chat> (vendored Deep Chat 2.5.1, MIT) and the BFF's
 * POST /api/chat SSE dialect (CONTRACT §5). Imported lazily by legalbot-widget.js on first open;
 * mount(ui) fills the loader's panel and resolves to {focus, reset}.
 *
 * Security (see legalbot-render.mjs): Deep Chat only ever receives {text} produced by
 * renderAnswer()/escapeMd() - never {html}, never remarkable.html. chatStyle.fontFamily is always
 * set: without it the bundle loads Inter from fonts.googleapis.com. Messages live in this tab's
 * sessionStorage only (Deep Chat's localStorage browserStorage stays off). Settings are passed as
 * properties only, never as attributes: Deep Chat parses function-typed attributes with
 * `new Function` (tests/test_vendor.py).
 */
import "./vendor/deep-chat/deepChat.bundle.mjs";
import { cleanCitation, createSSEParser, escapeMd, httpError, normalizeBase, parseEventData, renderAnswer, unescapeMd } from "./legalbot-render.mjs";

const STRINGS = {
  en: {
    placeholder: "Ask about the documents…", hint: "Ask about the published documents. Every answer links to the exact section it relies on.",
    sources: "Sources", send: "Send question", stop: "Stop answering", answering: "Answering…", stopped: "Stopped.",
    ready: (n) => `Answer ready${n ? ` with ${n} source${n === 1 ? "" : "s"}` : ""}.`, reset: "Started a new conversation.",
    retry: (s) => ` Please try again in about ${s} seconds.`, net: "Could not reach the assistant. Check your connection and try again.",
    interrupted: "The answer was interrupted. Please try again.", generic: "Something went wrong. Please try again.",
    unavailable: "The assistant is temporarily unavailable.", conversation: "Conversation", source: (n, label) => `Source ${n}: ${label}`,
    http: { 403: "The assistant is not available on this page.", 413: "Your question is too long.", 422: "Your question could not be processed.", 429: "Too many questions right now." },
    stages: { searching: "Searching the documents…", reading: "Reading the relevant sections…", reasoning: "Reasoning…", writing: "Writing the answer…" },
  },
  da: {
    placeholder: "Spørg om dokumenterne…", hint: "Spørg om de offentliggjorte dokumenter. Hvert svar linker til det afsnit, det bygger på.",
    sources: "Kilder", send: "Send spørgsmål", stop: "Stop svaret", answering: "Svarer…", stopped: "Stoppet.",
    ready: (n) => `Svaret er klar${n ? ` med ${n} kilde${n === 1 ? "" : "r"}` : ""}.`, reset: "Ny samtale startet.",
    retry: (s) => ` Prøv igen om cirka ${s} sekunder.`, net: "Kunne ikke nå assistenten. Tjek forbindelsen og prøv igen.",
    interrupted: "Svaret blev afbrudt. Prøv igen.", generic: "Noget gik galt. Prøv igen.", unavailable: "Assistenten er midlertidigt utilgængelig.",
    conversation: "Samtale", source: (n, label) => `Kilde ${n}: ${label}`,
    http: { 403: "Assistenten er ikke tilgængelig på denne side.", 413: "Dit spørgsmål er for langt.", 422: "Dit spørgsmål kunne ikke behandles.", 429: "For mange spørgsmål lige nu." },
    stages: { searching: "Søger i dokumenterne…", reading: "Læser de relevante afsnit…", reasoning: "Overvejer…", writing: "Skriver svaret…" },
  },
};
const MAX_STORED_MESSAGES = 40;
const MARKER = /^\[(\d{1,3})\]$/;
// Deep Chat 2.5.1's own rule: on these user agents Enter inserts a line break instead of sending.
const MOBILE = /iPhone|iPad|iPod|Android/i.test(navigator.userAgent);

/** Root URL of the current Zensical site (its __config `base`), or null on other pages. */
function zensicalSiteRoot() {
  try {
    const base = JSON.parse(document.getElementById("__config").textContent).base;
    return typeof base === "string" ? new URL(base.replace(/\/?$/, "/"), location.href).href : null;
  } catch {
    return null;
  }
}

/** GET /api/config (CONTRACT §5): disclaimer, docs site_url, max message length. Optional. */
async function serverConfig(endpoint) {
  try {
    const res = await fetch(`${endpoint}/api/config`, { credentials: "omit", cache: "no-store", signal: AbortSignal.timeout(5000) });
    const data = res.ok ? await res.json() : null;
    return data && typeof data === "object" ? data : {};
  } catch {
    return {};
  }
}

const setAttr = (el, name, value) => { if (el.getAttribute(name) !== value) el.setAttribute(name, value); };

export async function mount(ui) {
  const { cfg, store } = ui;
  const T = STRINGS[cfg.lang] || STRINGS.en;
  // The disclaimer comes from /api/config and from every `meta` event; the last one seen is kept
  // in sessionStorage so it shows at once, even when /api/config is slow or blocked.
  let disclaimer = "";
  const showDisclaimer = (text) => {
    if (typeof text !== "string" || !text.trim() || text.slice(0, 1000) === disclaimer) return;
    disclaimer = text.slice(0, 1000);
    ui.disclaimer(disclaimer); // textContent
    store.save({ disclaimer });
  };
  showDisclaimer(store.load().disclaimer);
  // Deep Chat re-renders itself on every property assignment (losing focus and input), so all
  // settings are known before the element is created.
  const server = await serverConfig(cfg.endpoint);
  showDisclaimer(server.disclaimer);
  const docsBase = normalizeBase(cfg.docsUrl) || normalizeBase(server.site_url || "");
  const maxChars = Number.isInteger(server.max_message_chars) && server.max_message_chars > 0 ? Math.min(server.max_message_chars, 20000) : 2000;
  let controller = null; // AbortController of the turn in flight
  let active = null; // Deep Chat stream signals of the turn in flight
  let busy = false;
  let cooldown = null;
  const siteRoot = cfg.sameSite && docsBase ? zensicalSiteRoot() || new URL(new URL(docsBase).pathname, location.href).href : null;
  const render = (turn) => (!turn.answer && turn.stage && !turn.note
    ? renderAnswer("", {}, { note: turn.stage }) // progress line until the first words arrive
    : renderAnswer(turn.answer || "", turn.citations || {}, { docsBase, siteRoot, sourcesLabel: T.sources, note: turn.note }));
  // Persisted turns hold raw text, never rendered markdown: they are re-rendered (re-escaped) on load.
  const saved = () => (Array.isArray(store.load().messages) ? store.load().messages : []);
  const history = saved().filter((m) => m && typeof m === "object").map((m) =>
    m.role === "user" ? { role: "user", text: escapeMd(String(m.text || "")) } : { role: "ai", text: render({ ...m, stage: "" }) });
  const remember = (...turns) => store.save({ messages: saved().concat(turns).slice(-MAX_STORED_MESSAGES) });

  // ------------------------------------------------------------------ accessibility patches
  // Deep Chat re-creates parts of its shadow DOM on state changes (button icons, message bubbles),
  // so these are re-applied from a MutationObserver. Only attributes/inline styles are touched.
  function patchShadow() {
    const root = chat.shadowRoot;
    if (!root) return;
    // The submit/stop control is a <div>: name it per state and make it a focusable button.
    const button = root.querySelector(".input-button");
    if (button) {
      setAttr(button, "aria-label", root.querySelector("#stop-icon") ? T.stop : T.send);
      setAttr(button, "role", "button");
      if (button.tabIndex !== 0) button.tabIndex = 0;
    }
    const input = root.querySelector("#text-input");
    if (input) setAttr(input, "aria-label", T.placeholder);
    // The transcript is a polite log, busy while an answer streams (read once, when complete).
    const log = root.querySelector("#messages");
    if (log) {
      setAttr(log, "role", "log");
      setAttr(log, "aria-live", "polite");
      setAttr(log, "aria-label", T.conversation);
      if (log.tabIndex !== 0) log.tabIndex = 0;
      if (busy) setAttr(log, "aria-busy", "true");
      else if (log.hasAttribute("aria-busy")) log.removeAttribute("aria-busy");
    }
    for (const bubble of root.querySelectorAll(".ai-message-text")) {
      // "[n]" markers are named after their source. The label is taken from the Sources entry for
      // the same n and href whose link text is the label: only renderAnswer() writes such links.
      const labels = new Map();
      for (const li of bubble.querySelectorAll("li")) {
        const n = (/^\[(\d{1,3})\]/.exec(li.textContent.trim()) || [])[1];
        const a = li.querySelector("a[href]");
        if (n && a && !MARKER.test(a.textContent)) labels.set(`${n} ${a.getAttribute("href")}`, a.textContent);
      }
      for (const a of bubble.querySelectorAll("a[href]")) {
        const n = (MARKER.exec(a.textContent) || [])[1];
        const label = n && labels.get(`${n} ${a.getAttribute("href")}`);
        if (label) setAttr(a, "aria-label", T.source(n, label));
        if (a.getAttribute("target") === "_blank") setAttr(a, "rel", "noopener noreferrer");
        if (a.style.color !== "var(--lb-link)") a.style.color = "var(--lb-link)"; // CSSOM: CSP-safe
      }
    }
  }
  const setBusy = (on) => { busy = on; patchShadow(); };

  // Deep Chat renders the visitor's own message as markdown too, before any hook runs. So its
  // submit gestures (Enter in the box, click / Enter / Space on the send control) are taken over
  // here and the text is handed over escaped through submitUserMessage(); the handler unescapes
  // it. The input box itself is never rewritten. Gestures that do not send keep Deep Chat's
  // behaviour: Shift/Ctrl+Enter, IME composition, Enter on mobile (a line break), the stop control.
  let pending = false;
  function takeOverSubmit(e) {
    const root = chat.shadowRoot;
    const input = root.querySelector("#text-input");
    const button = root.querySelector(".input-button");
    if (!input || !button) return;
    const target = e.composedPath()[0];
    let fromButton;
    if (e.type === "click") {
      if (!e.composedPath().includes(button)) return;
      fromButton = true;
    } else if (e.key === "Enter" && target === input) {
      if (e.shiftKey || e.ctrlKey || e.isComposing || e.keyCode === 229 || MOBILE) return;
      fromButton = false;
    } else if ((e.key === "Enter" || e.key === " ") && target === button) {
      e.preventDefault();
      e.stopPropagation();
      button.click(); // comes back here as a click (send) or reaches Deep Chat (stop)
      return;
    } else {
      return;
    }
    const sendState = button.classList.contains("submit-button");
    if (fromButton && !sendState) return; // stop / loading / disabled: Deep Chat's own click handling
    e.preventDefault(); // from here on Deep Chat never sees the gesture, so never the raw text
    e.stopPropagation();
    const raw = input.innerText.trim();
    if (!sendState || pending || !raw) return;
    pending = true;
    chat.submitUserMessage({ text: escapeMd(raw) });
    // Deep Chat submits on a 0 ms timer; this one runs after it, once the button shows "loading".
    setTimeout(() => { pending = false; if (fromButton) chat.focusInput(); }, 0);
  }

  let observer = null;
  let rendered;
  const ready = new Promise((resolve) => (rendered = resolve));

  const chat = document.createElement("deep-chat");
  Object.assign(chat, {
    connect: { stream: true, handler },
    history,
    introMessage: { text: escapeMd(T.hint) },
    textInput: {
      placeholder: { text: T.placeholder }, characterLimit: maxChars,
      // Inline styles via CSSOM (no <style> element). focus: a visible keyboard focus indicator.
      styles: {
        container: { backgroundColor: "var(--lb-bg)", border: "1px solid var(--lb-line)" },
        text: { color: "var(--lb-fg)" },
        focus: { outline: "2px solid var(--lb-accent)", outlineOffset: "2px" },
      },
    },
    remarkable: { typographer: false, linkTarget: cfg.sameSite ? "" : "_blank" }, // html stays false
    // fontFamily is mandatory: without it the bundle fetches Inter from fonts.googleapis.com.
    chatStyle: { fontFamily: "inherit", fontSize: "15px", width: "100%", height: "100%", border: "none", backgroundColor: "var(--lb-bg)", color: "var(--lb-fg)" },
    messageStyles: { default: {
      user: { bubble: { backgroundColor: "var(--lb-accent)", color: "var(--lb-on)" } },
      ai: { bubble: { maxWidth: "92%", backgroundColor: "var(--lb-soft)", color: "var(--lb-fg)" } },
    } },
    errorMessages: { displayServiceErrorMessages: true },
    browserStorage: false, // no message text in localStorage; this tab's sessionStorage only (store)
    onComponentRender: () => {
      if (!observer && chat.shadowRoot) {
        chat.shadowRoot.addEventListener("keydown", takeOverSubmit, true); // capture: before Deep Chat
        chat.shadowRoot.addEventListener("click", takeOverSubmit, true);
        observer = new MutationObserver(patchShadow);
        observer.observe(chat.shadowRoot, { subtree: true, childList: true });
      }
      patchShadow();
      rendered();
    },
  });
  chat.setAttribute("aria-label", cfg.title);
  ui.body.replaceChildren(chat);

  // ------------------------------------------------------------------ one turn
  let generation = 0; // bumped by reset(): a turn from the old conversation must not touch the new one

  /** Read the SSE body into `turn`; resolves to the terminal event: done, error or cut. */
  async function readStream(res, turn, show) {
    const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
    const parser = createSSEParser();
    try {
      for (;;) {
        const { value, done } = await reader.read();
        if (done) return { kind: "cut" };
        for (const ev of parser.feed(value)) {
          const data = parseEventData(ev.data);
          if (!data) continue;
          if (ev.event === "meta") {
            if (typeof data.conversation === "string") store.save({ conversation: data.conversation.slice(0, 1024) });
            showDisclaimer(data.disclaimer);
          } else if (ev.event === "status" && T.stages[data.stage]) {
            ui.announce(T.stages[data.stage]);
            if (!turn.answer) { turn.stage = T.stages[data.stage]; await show(); }
          } else if (ev.event === "citation") { const c = cleanCitation(data); if (c) turn.citations[c.n] = c; }
          else if (ev.event === "delta" && typeof data.text === "string") { turn.answer += data.text; await show(); }
          else if (ev.event === "done") {
            if (typeof data.answer === "string") turn.answer = data.answer; // authoritative
            for (const c of (Array.isArray(data.citations) ? data.citations : []).map(cleanCitation)) if (c) turn.citations[c.n] = c;
            return { kind: "done" };
          } else if (ev.event === "error") return { kind: "error", error: httpError(0, data, null, T) };
        }
      }
    } finally {
      reader.cancel().catch(() => {});
    }
  }

  /** After a failed turn, put the question back into an empty input box: Enter retries it. */
  function restoreQuestion(question) {
    const input = chat.shadowRoot && chat.shadowRoot.querySelector("#text-input");
    if (!input || !question || input.textContent.trim()) return;
    input.textContent = question;
    input.dispatchEvent(new Event("input")); // Deep Chat drops its placeholder styling
    if (chat.shadowRoot.activeElement === input) chat.focusInput(); // caret to the end
  }

  async function handler(body, signals) {
    const mine = generation;
    const last = body && Array.isArray(body.messages) ? body.messages[body.messages.length - 1] : null;
    const question = unescapeMd(String((last && last.text) || "")).trim().slice(0, maxChars); // see takeOverSubmit
    const turn = { role: "ai", answer: "", citations: {}, note: "", stage: "" };
    let started = false;
    const show = async () => {
      if (mine !== generation) return; // the conversation was reset meanwhile
      // The first call starts the bubble; later ones re-render the whole (escaped) answer.
      await signals.onResponse({ text: render(turn), overwrite: started });
      started = true;
    };
    let opened = false;
    const open = () => { if (!opened) { opened = true; signals.onOpen(); } };
    const ctrl = (controller = new AbortController());
    active = signals;
    signals.stopClicked.listener = () => ctrl.abort();
    setBusy(true);
    ui.announce(T.answering);
    let outcome;
    try {
      const headers = { "Content-Type": "application/json", Accept: "text/event-stream" };
      if (typeof cfg.getTurnstileToken === "function") headers["X-Turnstile-Token"] = String(await cfg.getTurnstileToken());
      const res = await fetch(`${cfg.endpoint}/api/chat`, {
        method: "POST", headers, signal: ctrl.signal, credentials: "omit", cache: "no-store",
        body: JSON.stringify({ message: question, conversation: store.load().conversation || null }),
      });
      open();
      if (!res.ok || !(res.headers.get("content-type") || "").includes("text/event-stream") || !res.body) {
        const data = await res.json().catch(() => null);
        outcome = { kind: "error", error: httpError(res.status, data, res.headers.get("retry-after"), T) };
      } else {
        outcome = await readStream(res, turn, show);
      }
    } catch {
      open();
      outcome = { kind: ctrl.signal.aborted ? "stopped" : started && turn.answer ? "cut" : "net" };
    }
    if (controller === ctrl) controller = null;
    if (active === signals) active = null;
    if (mine !== generation) return signals.onClose(); // reset() already closed it; a no-op
    const err = outcome.error;
    turn.stage = "";
    turn.note = { done: "", stopped: T.stopped, cut: T.interrupted, net: T.net }[outcome.kind]
      ?? err.message + (err.retryAfter ? T.retry(err.retryAfter) : "");
    // Every ending, failures included, is an ordinary text bubble followed by onClose(): Deep Chat
    // 2.5.1 leaves its loading dots up forever when {error} arrives before the first {text}.
    await show();
    signals.onClose();
    setBusy(false);
    if (outcome.kind === "stopped" && started) {
      // Deep Chat finalises a stopped stream itself and ignores later output: patch the bubble.
      const index = chat.getMessages().map((m) => m.role).lastIndexOf("ai");
      if (index >= 0) chat.updateMessage({ text: render(turn) }, index);
    }
    remember({ role: "user", text: question }, { role: "ai", answer: turn.answer, citations: turn.citations, note: turn.note });
    ui.announce(outcome.kind === "done" ? T.ready(Object.keys(turn.citations).length) : turn.note);
    if (outcome.kind !== "done" && outcome.kind !== "stopped") restoreQuestion(question);
    if (err && err.retryAfter) startCooldown(err.retryAfter);
  }

  /** 429 / retry_after: block new questions until the server's window has passed. */
  function startCooldown(seconds) {
    clearTimeout(cooldown);
    // After onClose() Deep Chat re-enables the button in the same tick; disable after it settled.
    setTimeout(() => chat.disableSubmitButton(true), 0);
    cooldown = setTimeout(() => { cooldown = null; chat.disableSubmitButton(false); }, seconds * 1000);
  }

  // ------------------------------------------------------------------ citations on the docs site
  // Deep Chat's links live in its shadow root; their click events are composed and reach the panel.
  const pagePath = (p) => p.replace(/index\.html$/, "");
  ui.panel.addEventListener("click", (e) => {
    const a = e.composedPath().find((n) => n instanceof HTMLAnchorElement && n.href);
    if (!a || !cfg.sameSite || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    const url = new URL(a.href);
    if (url.origin !== location.origin || pagePath(url.pathname) !== pagePath(location.pathname)) {
      if (ui.narrow()) store.save({ open: false }); // the full-screen panel would cover the cited clause
      return; // cross-page: normal navigation; the chat is restored from sessionStorage there
    }
    e.preventDefault();
    ui.goToSection(url.hash);
    if (ui.narrow()) ui.setOpen(false, false); // uncover the page
  });

  return {
    focus: () => ready.then(() => chat.focusInput()),
    reset() {
      generation += 1;
      if (controller) controller.abort();
      controller = null;
      // End Deep Chat's stream of the old turn first: clearMessages() keeps "active" bubbles (the
      // loading dots, a bubble still streaming), and a closed stream ignores later output.
      if (active) { const signals = active; active = null; signals.onClose(); }
      setBusy(false);
      store.save({ conversation: null, messages: [] });
      chat.clearMessages(true);
      ui.announce(T.reset);
      ready.then(() => chat.focusInput());
    },
  };
}
