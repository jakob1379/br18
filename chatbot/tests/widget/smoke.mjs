// Browser smoke test of the chat widget (loader + Deep Chat glue) on the built docs site, under
// the production CSP, against the real BFF with the fake WeKnora (tests/widget/smoke_server.py).
//
//   node tests/widget/smoke.mjs http://localhost:PORT/ [screenshot.png]
//
// Normally run through pytest: uv run pytest tests/test_widget_smoke.py (starts the server).
// Exit 0 = all checks passed, 1 = a check failed, 77 = Playwright/Chromium unavailable (skip).
import assert from "node:assert/strict";
import { createRequire } from "node:module";

let chromium;
try {
  ({ chromium } = createRequire(import.meta.url)("playwright"));
} catch {
  console.log("SKIP: the playwright package is not installed");
  process.exit(77);
}

const BASE = new URL(process.argv[2] || "http://localhost:29123/");
const SHOT = process.argv[3] || "";
const Q1 = "What is the cap on liability under the Master Services Agreement, and what is excluded from it?";
const Q2 = "How long do the confidentiality obligations survive?";
const results = [];
const csp = [];
const external = [];
const pageErrors = [];

async function check(name, fn) {
  try {
    await fn();
    results.push(["PASS", name]);
  } catch (err) {
    results.push(["FAIL", name, String(err && err.message ? err.message : err).slice(0, 600)]);
  }
}

// ----------------------------------------------------------------------------- page helpers

async function newPage(browser, opts = {}) {
  const ctx = await browser.newContext({ viewport: { width: 1200, height: 860 }, ...opts });
  const page = await ctx.newPage();
  const chatPosts = [];
  page.on("pageerror", (e) => pageErrors.push(String(e).slice(0, 300)));
  page.on("request", (r) => {
    if (new URL(r.url()).host !== BASE.host) external.push(r.url());
    if (r.method() === "POST" && r.url().endsWith("/api/chat")) chatPosts.push({ headers: r.headers(), body: JSON.parse(r.postData()) });
  });
  // CDP bindings are not subject to the page's CSP; reports survive navigations.
  await page.exposeFunction("__lbReportCsp", (v) => csp.push(v));
  await page.addInitScript(() => {
    document.addEventListener("securitypolicyviolation", (e) => window.__lbReportCsp(`${e.violatedDirective} ${e.blockedURI} ${e.sample || ""}`));
  });
  const mode = { value: "" };
  await page.route("**/api/chat", (route) => (mode.value
    ? route.continue({ headers: { ...route.request().headers(), "x-test-mode": mode.value } })
    : route.continue()));
  return { ctx, page, chatPosts, mode };
}

const inChat = (page, fn, arg) => page.evaluate(([src, a]) => {
  const dc = document.querySelector("#legalbot-widget").shadowRoot.querySelector("deep-chat");
  return new Function("dc", "root", "a", src)(dc, dc && dc.shadowRoot, a); // test-side only (no CSP on evaluate)
}, [fn, arg]);
const live = (page) => page.evaluate(() => document.querySelector("#legalbot-widget").shadowRoot.querySelector("[role=status]").textContent);
const aiCount = (page) => inChat(page, "return root.querySelectorAll('.ai-message-text').length;");

async function open(page) {
  await page.locator("#legalbot-widget >> .lb-launcher").click();
  await page.waitForFunction(() => {
    const dc = document.querySelector("#legalbot-widget").shadowRoot.querySelector("deep-chat");
    return dc && dc.shadowRoot && dc.shadowRoot.querySelector("#text-input");
  }, null, { timeout: 15000 });
}

async function ask(page, text) {
  const before = await aiCount(page);
  await page.locator("deep-chat >> #text-input").click();
  await page.keyboard.type(text);
  await page.keyboard.press("Enter");
  return before;
}

/** Wait until the turn is over: no stop icon, no loading dots, a new AI bubble. */
async function settled(page, before, timeout = 30000) {
  await page.waitForFunction(([n]) => {
    const r = document.querySelector("#legalbot-widget").shadowRoot.querySelector("deep-chat").shadowRoot;
    return r.querySelectorAll(".ai-message-text").length > n && !r.querySelector("#stop-icon")
      && !r.querySelector(".loading-message-dots, .deep-chat-loading-message-bubble");
  }, [before], { timeout });
  await page.waitForTimeout(150);
}

const lastAnswer = (page) => inChat(page, `
  const els = root.querySelectorAll(".ai-message-text");
  const el = els[els.length - 1];
  return { text: el.textContent, html: el.innerHTML,
    links: [...el.querySelectorAll("a")].map((a) => ({ text: a.textContent, href: a.getAttribute("href"), target: a.getAttribute("target") })),
    imgs: el.querySelectorAll("img").length, scripts: el.querySelectorAll("script").length,
    handlers: [...el.querySelectorAll("*")].filter((n) => [...n.attributes].some((x) => x.name.startsWith("on"))).length };`);

const panelState = (page) => page.evaluate(() => {
  const s = document.querySelector("#legalbot-widget").shadowRoot;
  const dc = s.querySelector("deep-chat");
  const r = dc && dc.shadowRoot;
  return { ai: r ? r.querySelectorAll(".ai-message-text").length : -1, user: r ? r.querySelectorAll(".user-message-text").length : -1,
    dots: r ? !!r.querySelector(".loading-message-dots, .deep-chat-loading-message-bubble") : false,
    stop: r ? !!r.querySelector("#stop-icon") : false, input: r ? r.querySelector("#text-input").innerText : null };
});
const typeInto = async (page, text) => {
  await page.locator("deep-chat >> #text-input").click();
  await page.keyboard.type(text);
};

const isAllowed = (href) => typeof href === "string" && href.startsWith(BASE.origin + "/");
const loaderState = (page) => page.evaluate(() => {
  const s = document.querySelector("#legalbot-widget").shadowRoot;
  return { panelHidden: s.querySelector(".lb-panel").hidden, launcherHidden: s.querySelector(".lb-launcher").hidden,
    focus: s.activeElement ? s.activeElement.className : null };
});

// ----------------------------------------------------------------------------- scenarios

let browser;
try {
  browser = await chromium.launch();
} catch (err) {
  console.log(`SKIP: Chromium could not be launched (${String(err).split("\n")[0]})`);
  process.exit(77);
}

try {
  const { ctx, page, chatPosts, mode } = await newPage(browser);
  const assetRequests = [];
  page.on("request", (r) => assetRequests.push(r.url()));
  await page.goto(new URL("contracts/msa/", BASE).href);

  await check("lazy load: no chat module or Deep Chat bundle before the first open", async () => {
    await page.waitForTimeout(400);
    assert.ok(!assetRequests.some((u) => /legalbot-chat|deepChat\.bundle/.test(u)), assetRequests.join(" "));
  });

  await check("a11y: launcher is a named button, first in tab order, opens with the keyboard", async () => {
    const name = await page.locator("#legalbot-widget >> .lb-launcher").evaluate((b) => [b.tagName, b.textContent.trim(), b.getAttribute("aria-expanded")]);
    assert.deepEqual(name, ["BUTTON", "Ask a question", "false"]);
    await page.keyboard.press("Tab");
    assert.equal((await loaderState(page)).focus, "lb-launcher");
    await page.keyboard.press("Enter");
    await page.waitForFunction(() => {
      const dc = document.querySelector("#legalbot-widget").shadowRoot.querySelector("deep-chat");
      return dc && dc.shadowRoot && dc.shadowRoot.activeElement && dc.shadowRoot.activeElement.id === "text-input";
    }, null, { timeout: 15000 });
    assert.ok(assetRequests.some((u) => /deepChat\.bundle\.mjs$/.test(u)), "bundle loaded on open");
  });

  await check("a11y: Escape closes the panel and returns focus to the launcher", async () => {
    await page.keyboard.press("Escape");
    const s = await loaderState(page);
    assert.deepEqual([s.panelHidden, s.launcherHidden, s.focus], [true, false, "lb-launcher"]);
    await open(page);
  });

  await check("a11y: submit control is named, live region exists, disclaimer shown", async () => {
    const btn = await inChat(page, "const b = root.querySelector('.input-button'); return [b.getAttribute('role'), b.getAttribute('aria-label'), b.tabIndex];");
    assert.deepEqual(btn, ["button", "Send question", 0]);
    const region = await page.evaluate(() => {
      const r = document.querySelector("#legalbot-widget").shadowRoot.querySelector("[role=status]");
      return [r.getAttribute("aria-live"), !!document.querySelector("#legalbot-widget").shadowRoot.querySelector(".lb-disclaimer:not([hidden])")];
    });
    assert.deepEqual(region, ["polite", true]);
    const log = await inChat(page, "const m = root.querySelector('#messages'); return ['role', 'aria-live', 'aria-label', 'tabindex'].map((a) => m.getAttribute(a));");
    assert.deepEqual(log, ["log", "polite", "Conversation", "0"]);
  });

  await check("a11y: the question box shows a visible focus indicator", async () => {
    const outline = () => inChat(page, "const c = root.querySelector('#text-input-container'); const st = getComputedStyle(c); return [st.outlineStyle, st.outlineWidth];");
    await page.locator("#legalbot-widget >> .lb-head h2").click();
    assert.equal((await outline())[0], "none");
    await page.locator("deep-chat >> #text-input").focus();
    assert.deepEqual(await outline(), ["solid", "2px"]);
  });

  let lengths = [];
  await check("streaming: the answer renders progressively, then links its citations", async () => {
    mode.value = "slow";
    await inChat(page, `window.__lbLens = []; window.__lbBusy = []; window.__lbTexts = [];
      new MutationObserver(() => { const e = root.querySelectorAll('.ai-message-text');
      window.__lbLens.push(e[e.length - 1].textContent.length); window.__lbTexts.push(e[e.length - 1].textContent);
      window.__lbBusy.push(root.querySelector('#messages').getAttribute('aria-busy')); }).observe(root, { subtree: true, childList: true, characterData: true });`);
    const before = await ask(page, Q1);
    await page.waitForFunction(() => /Answering|Searching|Reading|Writing|Reasoning/.test(document.querySelector("#legalbot-widget").shadowRoot.querySelector("[role=status]").textContent), null, { timeout: 5000 });
    await settled(page, before);
    lengths = [...new Set(await page.evaluate(() => window.__lbLens))];
    assert.ok(lengths.length >= 4, `distinct lengths ${lengths}`);
    const texts = await page.evaluate(() => window.__lbTexts);
    assert.ok(texts.some((t) => /^(Searching the documents|Reading the relevant sections|Reasoning|Writing the answer)…$/.test(t.trim())),
      "the progress stage is visible in the bubble before the first words");
    assert.ok((await page.evaluate(() => window.__lbBusy)).includes("true"), "transcript is aria-busy while streaming");
    assert.equal(await inChat(page, "return root.querySelector('#messages').getAttribute('aria-busy');"), null);
    const a = await lastAnswer(page);
    assert.ok(a.links.length >= 2, a.html);
    assert.ok(a.links.every((l) => isAllowed(l.href) && !l.target), JSON.stringify(a.links));
    assert.ok(a.links.some((l) => l.href.endsWith("/contracts/msa/#s9-2")), JSON.stringify(a.links));
    assert.match(a.text, /Sources/);
    const sem = await inChat(page, `const els = root.querySelectorAll(".ai-message-text"); const el = els[els.length - 1];
      return { items: [...el.querySelectorAll("ul > li")].map((li) => li.textContent.trim().slice(0, 4)),
        markers: [...el.querySelectorAll("a")].filter((x) => /^\\[\\d+\\]$/.test(x.textContent)).map((x) => [x.textContent, x.getAttribute("aria-label")]) };`);
    assert.ok(sem.items.length >= 2 && sem.items.every((t) => /^\[\d+\]/.test(t)), JSON.stringify(sem.items));
    assert.ok(sem.markers.length >= 2, JSON.stringify(sem.markers));
    for (const [text, label] of sem.markers) assert.match(label, new RegExp(`^Source ${text.slice(1, -1)}: \\S`), JSON.stringify(sem.markers));
    assert.ok(sem.markers.some(([, label]) => /Master Services Agreement › .*9\.2/.test(label)), JSON.stringify(sem.markers));
    await page.waitForFunction(() => /Answer ready with \d+ source/.test(document.querySelector("#legalbot-widget").shadowRoot.querySelector("[role=status]").textContent));
    mode.value = "";
  });

  await check("turn 2 sends the conversation token and a fresh Turnstile token", async () => {
    const before = await ask(page, Q2);
    await settled(page, before);
    assert.equal(chatPosts.length, 2);
    assert.equal(chatPosts[0].body.conversation, null);
    assert.equal(typeof chatPosts[1].body.conversation, "string");
    assert.ok(chatPosts[1].body.conversation.length > 20);
    assert.deepEqual(Object.keys(chatPosts[1].body).sort(), ["conversation", "message"]);
    assert.deepEqual(chatPosts.map((p) => p.headers["x-turnstile-token"]), ["test-turnstile-1", "test-turnstile-2"]);
    assert.equal(chatPosts[1].headers["content-type"], "application/json");
  });

  if (SHOT) {
    const shotCtx = await browser.newContext({ viewport: { width: 1200, height: 860 }, deviceScaleFactor: 2 });
    const shot = await shotCtx.newPage();
    await shot.goto(new URL("contracts/msa/", BASE).href);
    await shot.evaluate((s) => sessionStorage.setItem(...s), await page.evaluate(() => [Object.keys(sessionStorage)[0], Object.values(sessionStorage)[0]]));
    await shot.reload();
    await shot.waitForFunction(() => {
      const dc = document.querySelector("#legalbot-widget").shadowRoot.querySelector("deep-chat");
      return dc && dc.shadowRoot && dc.shadowRoot.querySelectorAll(".ai-message-text a").length > 2;
    }, null, { timeout: 15000 });
    await shot.waitForTimeout(500);
    await shot.screenshot({ path: SHOT });
    await shotCtx.close();
  }

  await check("same-page citation: scrolls to and flashes the cited section, panel stays open", async () => {
    const link = page.locator('deep-chat >> .ai-message-text a[href$="/contracts/msa/#s9-2"]').first();
    await link.click();
    await page.waitForTimeout(400);
    const r = await page.evaluate(() => {
      const t = document.getElementById("s9-2");
      const box = t.getBoundingClientRect();
      return { hash: location.hash, path: location.pathname, flash: t.classList.contains("legalbot-flash"),
        tinted: t.classList.contains("legalbot-target"), inView: box.top >= -5 && box.top < innerHeight };
    });
    assert.deepEqual(r, { hash: "#s9-2", path: "/contracts/msa/", flash: true, tinted: true, inView: true });
    assert.equal((await loaderState(page)).panelHidden, false);
  });

  await check("cross-page citation: navigates, chat and token survive (sessionStorage)", async () => {
    const link = page.locator('deep-chat >> .ai-message-text a[href*="/amendments/amendment-1/"]').first();
    await Promise.all([page.waitForURL(/\/amendments\/amendment-1\//), link.click()]);
    await page.waitForFunction(() => {
      const dc = document.querySelector("#legalbot-widget").shadowRoot.querySelector("deep-chat");
      return dc && dc.shadowRoot && dc.shadowRoot.querySelectorAll(".ai-message-text a").length > 0;
    }, null, { timeout: 15000 });
    assert.equal((await loaderState(page)).panelHidden, false, "panel reopened");
    const restored = await inChat(page, "return [root.querySelectorAll('.user-message-text').length, [...root.querySelectorAll('.ai-message-text a')].map(a => a.getAttribute('href'))];");
    assert.equal(restored[0], 2);
    assert.ok(restored[1].every(isAllowed), JSON.stringify(restored[1]));
    const before = await ask(page, "Which law governs the Data Processing Agreement?");
    await settled(page, before);
    assert.equal(chatPosts[2].body.conversation, chatPosts[1].body.conversation);
  });

  await check("stop button: named, stops the stream, no stuck loader", async () => {
    mode.value = "slow";
    const before = await ask(page, Q1);
    await page.waitForFunction(() => {
      const r = document.querySelector("#legalbot-widget").shadowRoot.querySelector("deep-chat").shadowRoot;
      const e = r.querySelectorAll(".ai-message-text");
      return r.querySelector("#stop-icon") && e[e.length - 1].textContent.length > 40;
    }, null, { timeout: 15000 });
    const label = await inChat(page, "return root.querySelector('.input-button').getAttribute('aria-label');");
    assert.equal(label, "Stop answering");
    await page.locator("deep-chat >> .input-button").click();
    await settled(page, before);
    const len1 = (await lastAnswer(page)).text.length;
    await page.waitForTimeout(1500);
    const a = await lastAnswer(page);
    assert.equal(a.text.length, len1, "no growth after stop");
    assert.match(a.text, /Stopped\./);
    assert.equal(await live(page), "Stopped.");
    mode.value = "";
  });

  for (const when of ["mid-stream", "before the first token"]) {
    await check(`new chat ${when}: no orphaned bubble or loading dots from the old answer`, async () => {
      mode.value = "slow";
      const turns = chatPosts.length;
      await ask(page, Q1);
      await page.waitForFunction((w) => {
        const r = document.querySelector("#legalbot-widget").shadowRoot.querySelector("deep-chat").shadowRoot;
        const e = r.querySelectorAll(".ai-message-text");
        const last = e[e.length - 1].textContent;
        return w === "mid-stream" ? e.length > 1 && last.length > 30 && /^Here is/.test(last)
          : !!r.querySelector("#stop-icon, .loading-message-dots, .deep-chat-loading-message-bubble") && !/^Here is/.test(last);
      }, when, { timeout: 15000 });
      await page.locator("#legalbot-widget >> .lb-new").click();
      for (const wait of [50, 600, 2500]) {
        await page.waitForTimeout(wait);
        const st = await panelState(page);
        assert.deepEqual([st.ai, st.user, st.dots, st.stop], [1, 0, false, false], `after ${wait} ms: ${JSON.stringify(st)}`);
      }
      mode.value = "";
      const before = await ask(page, Q2);
      await settled(page, before);
      const st = await panelState(page);
      assert.deepEqual([st.ai, st.user], [2, 1], JSON.stringify(st));
      assert.equal(chatPosts.length, turns + 2);
      assert.equal(chatPosts[chatPosts.length - 1].body.conversation, null);
      await page.locator("#legalbot-widget >> .lb-new").click();
      await page.waitForTimeout(200);
    });
  }

  await check("own message: Ctrl+Enter does not send and leaves the text untouched; Enter sends it verbatim", async () => {
    const posts = chatPosts.length;
    await typeInto(page, "a [b] <c>");
    await page.keyboard.press("Control+Enter");
    await page.waitForTimeout(300);
    assert.equal(chatPosts.length, posts, "Ctrl+Enter does not send (Deep Chat's rule)");
    assert.equal((await panelState(page)).input, "a [b] <c>");
    const before = await aiCount(page);
    await page.keyboard.press("Enter");
    await settled(page, before);
    assert.equal(chatPosts[chatPosts.length - 1].body.message, "a [b] <c>");
    const mine = await inChat(page, "const u = root.querySelectorAll('.user-message-text'); return u[u.length - 1].textContent.trim();");
    assert.equal(mine, "a [b] <c>");
  });

  await check("own message: the send button sends the text verbatim and keeps focus in the box", async () => {
    await typeInto(page, "via [button]");
    const before = await aiCount(page);
    await page.locator("deep-chat >> .input-button").click();
    await settled(page, before);
    assert.equal(chatPosts[chatPosts.length - 1].body.message, "via [button]");
    assert.equal(await inChat(page, "return root.activeElement && root.activeElement.id;"), "text-input");
  });

  await check("new chat: clears messages and starts without a conversation token", async () => {
    await page.locator("#legalbot-widget >> .lb-new").click();
    await page.waitForTimeout(300);
    assert.equal(await inChat(page, "return root.querySelectorAll('.user-message-text').length;"), 0);
    const before = await ask(page, Q2);
    await settled(page, before);
    assert.equal(chatPosts[chatPosts.length - 1].body.conversation, null);
  });

  for (const [name, fulfil, expect] of [
    ["403 (Turnstile)", { status: 403, contentType: "application/json", body: JSON.stringify({ message: "Please complete the verification challenge.", retry_after: null }) }, /complete the verification challenge/],
    ["5xx", { status: 502, contentType: "text/html", body: "<h1>Bad gateway</h1>" }, /temporarily unavailable/],
  ]) {
    await check(`error ${name}: message bubble, no stuck loader, input usable`, async () => {
      await page.route("**/api/chat", (route) => route.fulfill(fulfil), { times: 1 });
      const before = await ask(page, "error path");
      await settled(page, before, 10000);
      assert.match((await lastAnswer(page)).text, expect);
      assert.match(await live(page), expect);
      assert.equal((await panelState(page)).input, "error path", "the failed question is back in the box");
      // Enter retries it as is.
      const posts = chatPosts.length;
      await page.route("**/api/chat", (route) => route.fulfill(fulfil), { times: 1 });
      await page.locator("deep-chat >> #text-input").focus();
      await page.keyboard.press("Enter");
      await settled(page, before + 1, 10000);
      assert.equal(chatPosts[posts].body.message, "error path");
      await inChat(page, "root.querySelector('#text-input').textContent = ''; root.querySelector('#text-input').dispatchEvent(new Event('input'));");
    });
  }

  await check("error: network failure shows a message, no stuck loader", async () => {
    await page.route("**/api/chat", (route) => route.abort("failed"), { times: 1 });
    const before = await ask(page, "network path");
    await settled(page, before, 10000);
    assert.match((await lastAnswer(page)).text, /Could not reach the assistant/);
    assert.equal((await panelState(page)).input, "network path");
    await inChat(page, "root.querySelector('#text-input').textContent = ''; root.querySelector('#text-input').dispatchEvent(new Event('input'));");
  });

  for (const [m, expect] of [["midstream", /Upstream failed mid-answer/], ["cut", /The answer was interrupted/]]) {
    await check(`error: ${m} stream keeps the partial answer and adds a note`, async () => {
      mode.value = m;
      const before = await ask(page, Q1);
      await settled(page, before, 15000);
      const a = await lastAnswer(page);
      assert.match(a.text, expect);
      assert.match(a.text, /^Here is/, "partial answer kept");
      mode.value = "";
      await inChat(page, "root.querySelector('#text-input').textContent = ''; root.querySelector('#text-input').dispatchEvent(new Event('input'));");
    });
  }

  await check("error 429: retry_after cooldown disables sending, then re-enables", async () => {
    await page.route("**/api/chat", (route) => route.fulfill({ status: 429, contentType: "application/json", headers: { "retry-after": "3" },
      body: JSON.stringify({ message: "Too many questions. Please wait a little before asking again.", retry_after: 3 }) }), { times: 1 });
    const posts = chatPosts.length;
    const before = await ask(page, "rate limited");
    await settled(page, before, 10000);
    assert.match((await lastAnswer(page)).text, /Too many questions.*about 3 seconds/);
    await page.waitForTimeout(200);
    assert.equal((await panelState(page)).input, "rate limited");
    await page.locator("deep-chat >> #text-input").click();
    await page.keyboard.press("Control+A");
    await page.keyboard.type("during cooldown");
    await page.keyboard.press("Enter");
    await page.waitForTimeout(400);
    assert.equal(chatPosts.length, posts + 1, "no request during the cooldown"); // +1: the fulfilled 429 itself
    assert.equal(await inChat(page, "return root.querySelector('.input-button').classList.contains('disabled-button');"), true);
    await page.waitForTimeout(3000);
    await page.keyboard.press("Enter");
    await settled(page, before + 1, 15000);
    assert.equal(chatPosts.length, posts + 2, "sent after the cooldown");
    assert.equal(chatPosts[posts + 1].body.message, "during cooldown");
  });

  await check("XSS: injected model text and citation URLs stay inert", async () => {
    mode.value = "xss";
    const before = await ask(page, Q1);
    await settled(page, before, 15000);
    const a = await lastAnswer(page);
    assert.match(a.text, /INJECTED/);
    assert.match(a.text, /\[click me\]\(javascript:/, "shown as text");
    assert.deepEqual([a.imgs, a.scripts, a.handlers], [0, 0, 0]);
    assert.ok(a.links.length > 0 && a.links.every((l) => isAllowed(l.href)), JSON.stringify(a.links));
    for (let i = 0; i < a.links.length; i++) assert.ok(!/javascript|data:|evil/i.test(a.links[i].href));
    assert.equal(await page.evaluate(() => window.__xss), undefined);
    mode.value = "";
  });

  await check("XSS: the visitor's own message is not rendered as markdown/HTML", async () => {
    const before = await ask(page, "[x](javascript:window.__xss=1) <img src=x onerror=window.__xss=1> ![p](https://evil.example/p.png)");
    await settled(page, before, 15000);
    const mine = await inChat(page, "const u = root.querySelectorAll('.user-message-text'); const e = u[u.length - 1]; return [e.querySelectorAll('a,img').length, e.textContent];");
    assert.equal(mine[0], 0, mine[1]);
    assert.equal(await page.evaluate(() => window.__xss), undefined);
  });

  await check("privacy: no message text in localStorage", async () => {
    assert.deepEqual(await page.evaluate(() => Object.keys(localStorage)), []);
  });

  await ctx.close();

  await check("third-party page (dark OS theme, no Material variables): new-tab citations with rel=noopener noreferrer, dark panel", async () => {
    const { ctx: c2, page: p2 } = await newPage(browser, { colorScheme: "dark" });
    const embed = new URL("embed-test.html", BASE).href;
    await p2.route(embed, (route) => route.fulfill({ contentType: "text/html", body: `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
      <title>Embedding page</title></head><body><h1>Some other site</h1>
      <script src="${new URL("assets/legalbot-widget.js", BASE).href}" data-endpoint="${BASE.origin}" data-title="Legal assistant"></script></body></html>` }));
    await p2.goto(embed);
    await open(p2);
    const before = await ask(p2, Q1);
    await settled(p2, before);
    const links = await inChat(p2, `const els = root.querySelectorAll(".ai-message-text"); const el = els[els.length - 1];
      return [...el.querySelectorAll("a")].map((a) => [a.getAttribute("href"), a.getAttribute("target"), a.getAttribute("rel")]);`);
    assert.ok(links.length > 0, "links");
    for (const [href, target, rel] of links) {
      assert.ok(isAllowed(href), href);
      assert.deepEqual([target, rel], ["_blank", "noopener noreferrer"], JSON.stringify(links));
    }
    const colours = await p2.evaluate(() => {
      const s = document.querySelector("#legalbot-widget").shadowRoot;
      const r = s.querySelector("deep-chat").shadowRoot;
      const bubbles = r.querySelectorAll(".ai-message-text");
      const bubble = getComputedStyle(bubbles[bubbles.length - 1]);
      return [getComputedStyle(s.querySelector(".lb-panel")).backgroundColor, bubble.backgroundColor, bubble.color];
    });
    assert.deepEqual(colours, ["rgb(22, 27, 34)", "rgb(33, 38, 45)", "rgb(230, 237, 243)"]);
    await c2.close();
  });

  await check("narrow screen: a same-page citation closes the full-screen panel; a cross-page one keeps it closed there", async () => {
    const { ctx: c3, page: p3 } = await newPage(browser, { viewport: { width: 390, height: 800 } });
    await p3.goto(new URL("contracts/msa/", BASE).href);
    await open(p3);
    const before = await ask(p3, Q1);
    await settled(p3, before);
    await p3.locator('deep-chat >> .ai-message-text a[href$="/contracts/msa/#s9-2"]').first().click();
    await p3.waitForTimeout(400);
    assert.equal((await loaderState(p3)).panelHidden, true, "panel closed to uncover the clause");
    assert.deepEqual(await p3.evaluate(() => [location.hash, document.getElementById("s9-2").classList.contains("legalbot-flash")]), ["#s9-2", true]);
    await p3.locator("#legalbot-widget >> .lb-launcher").click();
    const link = p3.locator('deep-chat >> .ai-message-text a[href*="/amendments/amendment-1/"]').first();
    await Promise.all([p3.waitForURL(/\/amendments\/amendment-1\//), link.click()]);
    await p3.waitForTimeout(500);
    assert.equal((await loaderState(p3)).panelHidden, true, "panel stays closed on the new page");
    const saved = await p3.evaluate(() => JSON.parse(Object.values(sessionStorage)[0]));
    assert.equal(saved.messages.length, 2);
    assert.equal(typeof saved.conversation, "string");
    await open(p3);
    assert.deepEqual([(await panelState(p3)).user, (await panelState(p3)).ai], [1, 2]);
    await c3.close();
  });

  await check("own message on a mobile user agent: Enter is a line break, the text is sent verbatim and in order", async () => {
    const ua = "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Mobile Safari/537.36";
    const { ctx: c4, page: p4, chatPosts: posts4 } = await newPage(browser, { userAgent: ua });
    await p4.goto(new URL("contracts/msa/", BASE).href);
    await open(p4);
    await typeInto(p4, "see [3]");
    await p4.keyboard.press("Enter");
    await p4.keyboard.type("and <x>");
    await p4.waitForTimeout(200);
    assert.equal(posts4.length, 0, "Enter did not send");
    const before = await aiCount(p4);
    await p4.locator("deep-chat >> .input-button").click();
    await settled(p4, before);
    assert.equal(posts4.length, 1);
    assert.match(posts4[0].body.message, /^see \[3\]\n+and <x>$/);
    await c4.close();
  });

  await check("lang da: the loader shell is Danish too", async () => {
    const { ctx: c5, page: p5 } = await newPage(browser);
    await p5.addInitScript(() => {
      Object.defineProperty(window, "LegalBotConfig", { configurable: true, set(v) { this.__cfg = Object.assign(v, { lang: "da" }); }, get() { return this.__cfg; } });
    });
    await p5.goto(new URL("da/saerlige-vilkaar/", BASE).href);
    const shell = () => p5.evaluate(() => {
      const s = document.querySelector("#legalbot-widget").shadowRoot;
      return [s.querySelector(".lb-launcher").textContent.trim(), s.querySelector(".lb-new").textContent, s.querySelector(".lb-close").getAttribute("aria-label")];
    });
    assert.deepEqual(await shell(), ["Stil et spørgsmål", "Ny samtale", "Luk assistenten"]);
    await open(p5);
    assert.equal(await inChat(p5, "return root.querySelector('.input-button').getAttribute('aria-label');"), "Send spørgsmål");
    await c5.close();
  });

  await check("a11y: while the chat loads, focus is held in the panel and Escape closes it", async () => {
    const { ctx: c6, page: p6 } = await newPage(browser);
    await p6.route("**/api/config", async (route) => { await new Promise((r) => setTimeout(r, 2500)); await route.continue(); });
    await p6.goto(new URL("contracts/msa/", BASE).href);
    await p6.keyboard.press("Tab");
    await p6.keyboard.press("Enter");
    await p6.waitForTimeout(300);
    assert.equal((await loaderState(p6)).focus, "lb-panel");
    await p6.keyboard.press("Escape");
    assert.deepEqual(Object.values(await loaderState(p6)), [true, false, "lb-launcher"]);
    await p6.waitForTimeout(2800); // the load finishes: focus must not jump into the closed panel
    assert.equal((await loaderState(p6)).focus, "lb-launcher");
    await p6.keyboard.press("Enter");
    await p6.waitForFunction(() => {
      const dc = document.querySelector("#legalbot-widget").shadowRoot.querySelector("deep-chat");
      return dc && dc.shadowRoot && dc.shadowRoot.activeElement && dc.shadowRoot.activeElement.id === "text-input";
    }, null, { timeout: 15000 });
    await c6.close();
  });

  await check("disclaimer: shown from the stream's meta event when /api/config fails", async () => {
    const { ctx: c7, page: p7 } = await newPage(browser);
    await p7.route("**/api/config", (route) => route.abort("failed"));
    await p7.goto(new URL("contracts/msa/", BASE).href);
    await open(p7);
    const visible = () => p7.evaluate(() => {
      const d = document.querySelector("#legalbot-widget").shadowRoot.querySelector(".lb-disclaimer");
      return d.hidden ? "" : d.textContent;
    });
    assert.equal(await visible(), "");
    const before = await ask(p7, Q2);
    await settled(p7, before);
    assert.match(await visible(), /not legal advice/);
    await p7.reload(); // kept for the tab: shown on the next page although /api/config still fails
    await p7.waitForFunction(() => {
      const dc = document.querySelector("#legalbot-widget").shadowRoot.querySelector("deep-chat");
      return dc && dc.shadowRoot && dc.shadowRoot.querySelector("#text-input");
    }, null, { timeout: 15000 }); // the panel reopens by itself (it was open)
    assert.match(await visible(), /not legal advice/);
    await c7.close();
  });

  await check("no CSP violations, no external requests (e.g. fonts.googleapis.com), no page errors", async () => {
    assert.deepEqual(csp, []);
    assert.deepEqual(external, []);
    assert.deepEqual(pageErrors, []);
  });
} finally {
  await browser.close();
}

for (const [status, name, detail] of results) console.log(`${status} ${name}${detail ? `\n     ${detail}` : ""}`);
const failed = results.filter((r) => r[0] === "FAIL").length;
console.log(`\n${results.length - failed} passed, ${failed} failed`);
process.exit(failed ? 1 : 0);
