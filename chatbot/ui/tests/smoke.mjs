// Browser smoke test of the chat window on a built Zensical site, against the real BFF with the
// fake WeKnora. Run through pytest: uv run pytest tests/test_ui_smoke.py (starts the servers).
import assert from "node:assert/strict"
import { chromium } from "playwright-core"

const BASE = process.argv[2]
const SHOTS = process.env.LEGALBOT_SMOKE_SCREENSHOTS
const QUESTION =
  "What is the cap on liability under the Master Services Agreement, and what is excluded from it?"
const results = []
const violations = []
const pageErrors = []

async function check(name, run) {
  try {
    await run()
    results.push(`PASS ${name}`)
  } catch (error) {
    results.push(`FAIL ${name}\n     ${String(error.message).slice(0, 900)}`)
  }
}

const browser = await chromium.launch({
  executablePath: process.env.CHROMIUM_PATH,
})

async function visit(path, options = {}) {
  const context = await browser.newContext({
    viewport: { width: 1200, height: 860 },
    ...options,
  })
  const page = await context.newPage()
  const mode = { value: "" }
  const posts = []
  page.on("pageerror", (error) => pageErrors.push(String(error)))
  page.on("console", (message) => {
    if (/Content Security Policy/i.test(message.text()))
      violations.push(message.text())
  })
  await context.addInitScript(() => {
    window.__loads = 1
  })
  await page.route("**/api/chat", (route) => {
    const request = route.request()
    posts.push(JSON.parse(request.postData()))
    return route.continue({
      headers: mode.value
        ? { ...request.headers(), "x-test-mode": mode.value }
        : request.headers(),
    })
  })
  await page.goto(new URL(path, BASE).href)
  const launcher = page.locator("#legalbot button")
  const panel = page.locator("#legalbot iframe")
  const chat = panel.contentFrame()
  const status = chat.locator("main > [role=status]")
  const input = chat.getByRole("textbox")
  return {
    context,
    page,
    mode,
    posts,
    launcher,
    panel,
    chat,
    status,
    input,
    async open() {
      await launcher.click()
      await input.waitFor()
    },
    async ask(question = QUESTION) {
      await input.fill(question)
      await input.press("Enter")
    },
    async settled(text = /^Svaret er klar/) {
      await status.filter({ hasText: text }).waitFor({ timeout: 20000 })
    },
  }
}

const highlighted = (page) =>
  page.evaluate(() => {
    const blocks = [...document.querySelectorAll(".legalbot-target")]
    const box = blocks[0]?.getBoundingClientRect()
    const header = document
      .querySelector(".md-header")
      .getBoundingClientRect().bottom
    return {
      hash: location.hash,
      path: location.pathname,
      first: blocks[0] && (blocks[0].id || blocks[0].firstElementChild?.id),
      count: blocks.length,
      visible: !!box && box.top >= header && box.top < innerHeight,
    }
  })

{
  const t = await visit("contracts/msa/")
  const { page, chat, launcher, panel, input, mode, posts } = t

  await check("nothing of the window loads before the first open", async () => {
    await page.waitForTimeout(300)
    assert.ok(page.frames().every((frame) => !frame.url().includes("/chat/")))
    assert.equal(await launcher.textContent(), "Spørg om loven")
    assert.equal(await launcher.getAttribute("aria-expanded"), "false")
  })

  await check(
    "the keyboard opens it, focus lands in the question, Escape closes it",
    async () => {
      await launcher.focus()
      await page.keyboard.press("Enter")
      await input.waitFor()
      await chat.locator("textarea:focus").waitFor({ timeout: 5000 })
      await page.keyboard.press("Escape")
      await panel.waitFor({ state: "hidden" })
      assert.equal(
        await page.evaluate(
          () =>
            document.querySelector("#legalbot").shadowRoot.activeElement
              ?.tagName
        ),
        "BUTTON"
      )
      await page.keyboard.press("Enter")
      await chat.locator("textarea:focus").waitFor({ timeout: 5000 })
    }
  )

  await check(
    "three example questions and the disclaimer are shown",
    async () => {
      assert.equal(
        await chat.locator("[data-slot=empty-content] button").count(),
        3
      )
      await chat.getByText("ikke juridisk rådgivning").waitFor()
    }
  )

  await check(
    "the answer streams, with a working state and a stop button",
    async () => {
      mode.value = "slow"
      await t.ask()
      await chat.getByRole("button", { name: "Stop svaret" }).waitFor()
      const lengths = new Set()
      const stages = new Set()
      while (!stages.has("Svaret er klar med 3 kilder.")) {
        stages.add(await t.status.textContent())
        lengths.add((await chat.getByRole("log").textContent()).length)
        await page.waitForTimeout(20)
      }
      assert.ok(stages.has("Søger i lovteksterne"), [...stages].join())
      assert.ok(stages.has("Skriver svaret"), [...stages].join())
      assert.ok(lengths.size >= 4, `lengths ${[...lengths]}`)
      mode.value = ""
    }
  )

  await check(
    "citations are named links to the exact anchor, inline and in the list",
    async () => {
      const inline = chat.getByRole("link", {
        name: /^Kilde 2: Master Services Agreement, § 9\.2 /,
      })
      assert.ok((await inline.count()) >= 1)
      const links = await chat
        .locator("a[href]")
        .evaluateAll((all) => all.map((a) => a.href))
      assert.ok(links.includes(`${BASE}contracts/msa/#s9-2`), links.join(" "))
      assert.ok(links.every((href) => href.startsWith(BASE)))
      assert.ok((await chat.getByRole("listitem").count()) >= 2)
      const warned = chat.getByRole("listitem").filter({
        hasText: "ændret af 2 senere ændringslove, som ikke er indarbejdet.",
      })
      assert.ok(await warned.first().locator("svg").isVisible())
    }
  )

  if (SHOTS) {
    await page.waitForTimeout(400)
    await page.screenshot({ path: `${SHOTS}/mock-1-answer.png` })
  }

  await check("hovering a citation shows act, locator and quote", async () => {
    await chat
      .getByRole("link", { name: /^Kilde 1:/ })
      .first()
      .hover()
    await chat.locator("[data-slot=hover-card-content] p").waitFor()
    await chat.getByRole("heading", { name: "Spørg om loven" }).hover()
    await chat
      .locator("[data-slot=hover-card-content]")
      .waitFor({ state: "detached" })
  })

  await check(
    "a citation on this page scrolls to the section and highlights it",
    async () => {
      await chat.locator(`a[href="${BASE}contracts/msa/#s9-2"]`).first().click()
      await page.locator(".legalbot-target").first().waitFor()
      await page.waitForTimeout(200)
      const seen = await highlighted(page)
      assert.ok(seen.count > 1, JSON.stringify(seen))
      assert.deepEqual(
        [seen.hash, seen.first, seen.visible],
        ["#s9-2", "s9-2", true]
      )
      assert.ok(await panel.isVisible())
    }
  )

  await check(
    "clicking it again after scrolling away returns to it",
    async () => {
      await page.evaluate(() => scrollTo(0, 0))
      await chat.locator(`a[href="${BASE}contracts/msa/#s9-2"]`).first().click()
      await page.waitForTimeout(300)
      const seen = await highlighted(page)
      assert.deepEqual([seen.hash, seen.visible], ["#s9-2", true])
    }
  )

  await check(
    "a citation of a span on another page: instant navigation, chat kept, paragraph highlighted",
    async () => {
      mode.value = "span"
      await t.ask("How long do the confidentiality obligations survive?")
      await chat
        .getByRole("link", { name: "Kilde 9: Særlige vilkår, § 5, stk. 2" })
        .first()
        .waitFor()
      await t.settled()
      mode.value = ""
      assert.equal(posts[0].conversation, null)
      assert.ok(posts[1].conversation.length > 20)
      assert.deepEqual(Object.keys(posts[1]).sort(), [
        "conversation",
        "message",
      ])
      await page.evaluate(() => {
        window.__loads = "kept"
      })
      await chat
        .getByRole("link", { name: /^Kilde 9:/ })
        .first()
        .click()
      await page.waitForURL(/saerlige-vilkaar\/#p5-stk2$/)
      await page.locator(".legalbot-target:has(#p5-stk2)").waitFor()
      await page.waitForTimeout(300)
      assert.equal(
        await page.evaluate(() => window.__loads),
        "kept",
        "no full page load"
      )
      assert.deepEqual(await highlighted(page), {
        hash: "#p5-stk2",
        path: "/da/saerlige-vilkaar/",
        first: "p5-stk2",
        count: 1,
        visible: true,
      })
      assert.equal(await page.locator("#legalbot").count(), 1)
      assert.equal(await chat.getByText(QUESTION).count(), 1)
    }
  )

  if (SHOTS) await page.screenshot({ path: `${SHOTS}/mock-2-after-click.png` })

  await check(
    "the conversation and the open panel survive a full page load",
    async () => {
      await page.goto(new URL("policies/sla/", BASE).href)
      await chat.getByText(QUESTION).waitFor()
      await t.ask("Which law governs the Data Processing Agreement?")
      await page.waitForTimeout(100)
      await t.settled()
      assert.equal(
        posts[2].conversation.split(".")[0],
        posts[1].conversation.split(".")[0]
      )
    }
  )

  await check("stop ends the answer and says so", async () => {
    mode.value = "slow"
    await t.ask()
    await chat.getByText("Skriver svaret").first().waitFor()
    await chat.getByRole("button", { name: "Stop svaret" }).click()
    await t.settled(/^Svaret blev stoppet/)
    const length = (await chat.getByRole("log").textContent()).length
    await page.waitForTimeout(800)
    assert.equal((await chat.getByRole("log").textContent()).length, length)
  })

  await check(
    "a new conversation in the middle of an answer leaves nothing behind",
    async () => {
      await t.ask()
      await chat.getByText("Skriver svaret").first().waitFor()
      await chat.getByRole("button", { name: "Ny samtale" }).click()
      await page.waitForTimeout(800)
      await chat.getByText("Hvad vil du vide?").waitFor()
      mode.value = ""
      await t.ask()
      await t.settled()
      assert.equal(posts.at(-1).conversation, null)
      assert.equal(await chat.locator("[data-slot=bubble]").count(), 1)
    }
  )

  await check(
    "hostile model text and citation addresses stay inert",
    async () => {
      mode.value = "xss"
      await t.ask()
      await page.waitForTimeout(100)
      await t.settled()
      mode.value = ""
      await chat.getByText("INJECTED").waitFor()
      assert.equal(
        await chat.locator("main img, main script, main iframe").count(),
        0
      )
      const links = await chat
        .locator("a[href]")
        .evaluateAll((all) => all.map((a) => a.href))
      assert.ok(
        links.length && links.every((href) => href.startsWith(BASE)),
        links.join(" ")
      )
      for (const frame of page.frames())
        assert.equal(await frame.evaluate(() => window.__xss), undefined)
    }
  )

  await check("the visitor's own text is shown and sent as typed", async () => {
    const text =
      "[x](javascript:window.__xss=1) <img src=x onerror=window.__xss=1>"
    await t.ask(text)
    await page.waitForTimeout(100)
    await t.settled()
    assert.equal(posts.at(-1).message, text)
    assert.equal(
      await chat.locator("[data-slot=bubble-content]").last().textContent(),
      text
    )
  })

  for (const [name, note] of [
    ["midstream", /Upstream failed mid-answer/],
    ["cut", /Svaret blev afbrudt/],
  ]) {
    await check(
      `a ${name} failure keeps the partial answer and gives the question back`,
      async () => {
        mode.value = name
        await t.ask()
        await t.settled(note)
        mode.value = ""
        assert.equal(await input.inputValue(), QUESTION)
      }
    )
  }

  await check("a 429 blocks sending until retry_after has passed", async () => {
    await page.route(
      "**/api/chat",
      (route) =>
        route.fulfill({
          status: 429,
          json: { message: "For mange.", retry_after: 2 },
        }),
      { times: 1 }
    )
    await t.ask("igen")
    await t.settled(/For mange\. Prøv igen om 2 sekunder/)
    const send = chat.getByRole("button", { name: "Send spørgsmål" })
    assert.ok(await send.isDisabled())
    assert.equal(await input.inputValue(), "igen")
    await page.waitForTimeout(2200)
    assert.ok(await send.isEnabled())
  })

  await check(
    "the window follows the site's theme and leaves its styles alone",
    async () => {
      const styles = () =>
        page.evaluate(() => {
          const { font, color, margin } = getComputedStyle(
            document.querySelector("article h1")
          )
          return [
            font,
            color,
            margin,
            getComputedStyle(document.body).boxSizing,
          ]
        })
      const open = await styles()
      await page.evaluate(() => document.querySelector("#legalbot").remove())
      assert.deepEqual(await styles(), open)
      await page.goto(new URL("policies/sla/", BASE).href)
      await chat.getByRole("log").waitFor()
      await page.evaluate(() =>
        document.body.setAttribute("data-md-color-scheme", "slate")
      )
      await chat.locator("html.dark").waitFor({ timeout: 3000 })
    }
  )

  await check(
    "messages from another window or for another site are ignored",
    async () => {
      const before = page.url()
      await page.evaluate(() =>
        postMessage({ type: "navigate", url: location.origin + "/" }, "*")
      )
      const frame = page.frames().find((f) => f.url().includes("/chat/"))
      await frame.evaluate(() =>
        parent.postMessage(
          { type: "navigate", url: "https://evil.example/" },
          "*"
        )
      )
      await frame.evaluate(() =>
        parent.postMessage(
          { type: "navigate", url: "javascript:window.__xss=1" },
          "*"
        )
      )
      await page.waitForTimeout(300)
      assert.equal(page.url(), before)
      assert.equal(await page.evaluate(() => window.__xss), undefined)
    }
  )

  await t.context.close()
}

await check(
  "360 px: full screen, no sideways scroll, a citation uncovers the page",
  async () => {
    const t = await visit("contracts/msa/", {
      viewport: { width: 360, height: 740 },
      hasTouch: true,
      isMobile: true,
    })
    await t.open()
    const box = await t.panel.boundingBox()
    assert.deepEqual([box.x, box.y, box.width, box.height], [0, 0, 360, 740])
    await t.ask()
    await t.settled()
    const [inner, outer] = await t.chat
      .locator("html")
      .evaluate((html) => [html.scrollWidth, innerWidth])
    assert.ok(inner <= outer, `${inner} > ${outer}`)
    if (SHOTS) await t.page.screenshot({ path: `${SHOTS}/mock-3-360px.png` })
    await t.chat.locator(`a[href="${BASE}contracts/msa/#s9-2"]`).first().click()
    await t.panel.waitFor({ state: "hidden" })
    await t.page.waitForTimeout(300)
    assert.ok((await highlighted(t.page)).visible)
    assert.equal(await t.page.evaluate(() => document.activeElement.id), "s9-2")
    await t.context.close()
  }
)

await check(
  "without an answering BFF the panel says so and can still be closed",
  async () => {
    const t = await visit("contracts/msa/")
    await t.page.route("**/api/config", (route) => route.abort())
    await t.launcher.click()
    await t.chat.getByText("Assistenten svarer ikke").waitFor()
    await t.launcher.click()
    await t.panel.waitFor({ state: "hidden" })
    await t.context.close()
  }
)

await check("no CSP violation and no page error", async () => {
  assert.deepEqual(violations, [])
  assert.deepEqual(pageErrors, [])
})

await browser.close()
console.log(results.join("\n"))
const failed = results.filter((line) => line.startsWith("FAIL")).length
console.log(`\n${results.length - failed} passed, ${failed} failed`)
process.exit(failed ? 1 : 0)
