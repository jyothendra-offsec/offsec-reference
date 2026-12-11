#!/usr/bin/env node
/*
 * Browser tests for the built site: search, navigation, table of contents, copy
 * buttons, layout at six widths, the no-JavaScript fallback, and an axe-core
 * accessibility scan. Run `make e2e` (it builds first) or, after `make build`:
 *
 *     node tests/e2e/run.js [--grep text]
 *
 * Needs Node 18+ and the devDependencies in package.json (`npm ci`, then
 * `npx playwright install chromium`). Screenshots go to tests/e2e/screenshots/.
 */
"use strict";

const assert = require("assert/strict");
const fs = require("fs");
const http = require("http");
const path = require("path");
const { chromium } = require("playwright");

const SITE = path.resolve(__dirname, "..", "..", "site");
const SHOTS = path.join(__dirname, "screenshots");
/* 320px is the WCAG 1.4.10 reflow width; the rest are common device widths. */
const WIDTHS = [320, 375, 390, 768, 1024, 1440, 1920];
const DOC = "linux-privilege-escalation/sudo.html";
const TYPES = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".svg": "image/svg+xml",
};

/* ---------- Static server: serves site/, with 404.html for missing paths ---------- */
function serve() {
  const server = http.createServer((req, res) => {
    const { pathname } = new URL(req.url, "http://localhost");
    let file = path.normalize(path.join(SITE, decodeURIComponent(pathname)));
    if (!file.startsWith(SITE)) {
      res.writeHead(403).end();
      return;
    }
    if (fs.existsSync(file) && fs.statSync(file).isDirectory()) file = path.join(file, "index.html");
    if (!fs.existsSync(file)) {
      res.writeHead(404, { "content-type": TYPES[".html"] });
      fs.createReadStream(path.join(SITE, "404.html")).pipe(res);
      return;
    }
    res.writeHead(200, { "content-type": TYPES[path.extname(file)] || "application/octet-stream" });
    fs.createReadStream(file).pipe(res);
  });
  return new Promise((resolve) => {
    server.listen(0, "127.0.0.1", () => resolve({ server, base: `http://127.0.0.1:${server.address().port}/` }));
  });
}

/* ---------- Tiny test harness ---------- */
const tests = [];
function test(name, fn) {
  tests.push({ name, fn });
}

let browser;
let base;
const contexts = [];

/* Open a page; collect script errors, console errors and failed requests. */
async function open(url, { width = 1440, height = 900, js = true, motion, permissions } = {}) {
  const context = await browser.newContext({
    viewport: { width, height },
    deviceScaleFactor: 1,
    javaScriptEnabled: js,
    reducedMotion: motion,
  });
  contexts.push(context);
  if (permissions) await context.grantPermissions(permissions, { origin: base.slice(0, -1) });
  const page = await context.newPage();
  page.problems = [];
  page.on("pageerror", (e) => page.problems.push(`script error: ${e.message}`));
  page.on("console", (m) => {
    if (m.type() === "error" && !/status of 404/.test(m.text())) page.problems.push(`console: ${m.text()}`);
  });
  page.on("requestfailed", (r) => page.problems.push(`request failed: ${r.url()}`));
  await page.goto(base + url);
  return page;
}

function noProblems(page) {
  assert.deepEqual(page.problems, [], "the page reported errors");
}

const focusedId = (page) => page.evaluate(() => document.activeElement && document.activeElement.id);
const isVisible = (page, selector) => page.locator(selector).first().isVisible();

/* ---------- Pages and layout ---------- */
test("pages load without script errors or failed requests", async () => {
  for (const url of ["index.html", "getting-started.html", DOC, "active-directory/index.html",
    "search.html?q=chisel", "404.html", "no/such/page.html"]) {
    const page = await open(url);
    await page.waitForTimeout(100);
    noProblems(page);
  }
});

test("landing page exposes both entry paths on a 375px viewport", async () => {
  const page = await open("index.html", { width: 375 });
  const hero = page.locator(".home-hero");
  await hero.getByRole("link", { name: "Browse the reference" }).click();
  assert.equal(new URL(page.url()).hash, "#osr-home-categories");
  await hero.getByRole("link", { name: "Explore learning paths" }).click();
  assert.match(page.url(), /learning\/index\.html$/);
  noProblems(page);
});

test("the shared dark palette applies to each page layout", async () => {
  for (const url of ["index.html", DOC, "active-directory/index.html", "learning/oscp.html",
    "search.html?q=chisel", "404.html"]) {
    const page = await open(url);
    const colors = await page.evaluate(() => [
      getComputedStyle(document.body).backgroundColor,
      getComputedStyle(document.querySelector(".site-header")).backgroundColor,
      getComputedStyle(document.querySelector(".sidebar")).backgroundColor,
      getComputedStyle(document.querySelector(".site-footer")).backgroundColor,
    ]);
    assert.deepEqual(colors, ["rgb(13, 17, 23)", "rgb(13, 17, 23)",
      "rgb(22, 27, 34)", "rgb(22, 27, 34)"], url);
  }
});

test("unknown URLs get the styled 404 page", async () => {
  const page = await open("no/such/page.html");
  assert.equal(await page.locator("h1").textContent(), "Page not found");
  const bg = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
  assert.equal(bg, "rgb(13, 17, 23)", "the stylesheet loads from a nested missing path");
  noProblems(page);
});

test("no page scrolls sideways at any tested width", async () => {
  const all = fs.readdirSync(SITE, { recursive: true }).filter((f) => f.endsWith(".html")).map((f) => f.split(path.sep).join("/"));
  fs.mkdirSync(SHOTS, { recursive: true });
  const overflowing = [];
  for (const width of WIDTHS) {
    const page = await open("index.html", { width, height: 900 });
    for (const url of width <= 360 ? all : ["index.html", DOC, "getting-started.html", "search.html?q=sudo"]) {
      await page.goto(base + url);
      const extra = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      if (extra > 0) overflowing.push(`${url} at ${width}px: ${extra}px too wide`);
    }
    for (const [name, url] of [["home", "index.html"], ["doc", DOC]]) {
      await page.goto(base + url);
      await page.screenshot({ path: path.join(SHOTS, `${name}-${width}.png`), fullPage: name === "home" });
    }
    noProblems(page);
  }
  assert.deepEqual(overflowing, []);
});

test("skip link is the first stop and moves focus to the content", async () => {
  const page = await open(DOC);
  await page.keyboard.press("Tab");
  assert.equal(await page.evaluate(() => document.activeElement.className), "skip-link");
  const box = await page.locator(".skip-link").boundingBox();
  assert.ok(box && box.y >= 0, "the focused skip link is on screen");
  await page.keyboard.press("Enter");
  assert.equal(await focusedId(page), "osr-main");
});

/* ---------- Search ---------- */
test("search dialog: '/' opens it, arrows move, Enter opens the result", async () => {
  const page = await open(DOC);
  await page.keyboard.press("/");
  assert.ok(await page.locator("#osr-search").evaluate((d) => d.open));
  assert.equal(await focusedId(page), "osr-search-input");
  await page.keyboard.type("kerberoast");
  const options = page.locator("#osr-search-results [role=option]");
  await options.first().waitFor();
  const input = page.locator("#osr-search-input");
  assert.equal(await input.getAttribute("aria-expanded"), "true");
  const ids = await options.evaluateAll((els) => els.map((e) => e.id));
  assert.ok(ids.length >= 2, "several results");
  assert.equal(await input.getAttribute("aria-activedescendant"), ids[0]);
  assert.equal(await options.first().getAttribute("aria-selected"), "true");
  assert.ok((await page.locator("#osr-search-results [role=group][aria-label]").count()) >= 1, "results are grouped");
  assert.ok((await page.locator("#osr-search-results mark").count()) >= 1, "matches are highlighted");
  await page.keyboard.press("ArrowDown");
  assert.equal(await input.getAttribute("aria-activedescendant"), ids[1]);
  await page.keyboard.press("ArrowUp");
  await page.keyboard.press("ArrowUp");
  assert.equal(await input.getAttribute("aria-activedescendant"), ids[ids.length - 1], "ArrowUp wraps to the end");
  await page.keyboard.press("ArrowDown");
  const href = await options.first().getAttribute("href");
  await Promise.all([page.waitForURL((u) => u.href.endsWith(href.replace(/^\.\.\//, ""))), page.keyboard.press("Enter")]);
  assert.match(page.url(), /active-directory\/roasting\.html#kerberoasting/);
  noProblems(page);
});

test("search dialog: Esc closes and focus returns; Ctrl+K reopens", async () => {
  const page = await open(DOC);
  await page.locator(".search-trigger").click();
  await page.keyboard.type("chisel");
  await page.keyboard.press("Escape");
  assert.equal(await page.locator("#osr-search").evaluate((d) => d.open), false);
  assert.ok(await page.evaluate(() => document.activeElement.classList.contains("search-trigger")));
  await page.keyboard.press("Control+k");
  assert.ok(await page.locator("#osr-search").evaluate((d) => d.open));
  assert.equal(await page.locator("#osr-search-input").inputValue(), "chisel", "the last query is kept");
  noProblems(page);
});

test("search dialog: empty and no-result states", async () => {
  const page = await open(DOC);
  await page.keyboard.press("/");
  const status = page.locator("#osr-search [data-search-status]");
  assert.match(await status.textContent(), /Search every page/);
  await page.locator("#osr-search .search-suggestion", { hasText: "sudo -l" }).click();
  await page.locator("#osr-search-results [role=option]").first().waitFor();
  await page.locator("#osr-search-input").fill("zzqqxv");
  await page.waitForFunction(() => /No results/.test(document.querySelector("#osr-search [data-search-status]").textContent));
  assert.equal(await page.locator("#osr-search-results [role=option]").count(), 0);
  assert.equal(await page.locator("#osr-search-input").getAttribute("aria-expanded"), "false");
  noProblems(page);
});

test("search dialog: a result on the same page focuses its heading", async () => {
  const page = await open(DOC);
  await page.keyboard.press("/");
  await page.keyboard.type("sudo token reuse");
  await page.locator("#osr-search-results [role=option]").first().waitFor();
  await page.keyboard.press("Enter");
  await page.waitForFunction(() => location.hash === "#sudo-token-reuse--caching");
  assert.equal(await page.locator("#osr-search").evaluate((d) => d.open), false);
  const focused = await page.evaluate(() => document.activeElement.closest("h2") && document.activeElement.closest("h2").id);
  assert.equal(focused, "sudo-token-reuse--caching");
  noProblems(page);
});

test("home search box: shows matches, hides on Esc, links to all results", async () => {
  const page = await open("index.html");
  await page.keyboard.press("/");
  assert.equal(await focusedId(page), "osr-home-q");
  await page.keyboard.type("she");
  const popup = page.locator(".home-search-popup");
  await page.locator("#osr-home-results [role=option]").first().waitFor();
  assert.ok(await popup.isVisible());
  await page.keyboard.press("Escape");
  assert.equal(await popup.isVisible(), false);
  assert.equal(await page.locator("#osr-home-q").getAttribute("aria-expanded"), "false");
  await page.keyboard.type("ll");
  await page.waitForFunction(() => document.querySelector("#osr-home-results .search-more"));
  const more = page.locator("#osr-home-results .search-more");
  assert.ok(await more.isVisible(), "a broad query offers the full results page");
  await Promise.all([page.waitForURL(/search\.html\?q=shell$/), more.click()]);
  assert.equal(await page.locator("#osr-page-q").inputValue(), "shell");
  noProblems(page);
});

test("search page: reads ?q=, groups results and updates the address", async () => {
  const page = await open("search.html?q=sudo%20-l");
  const status = page.locator(".search-page > [data-search-status]");
  await page.waitForFunction(() => /results? for/.test(document.querySelector(".search-page > [data-search-status]").textContent));
  assert.match(await status.textContent(), /^\d+ results? for “sudo -l”\.$/);
  assert.ok((await page.locator(".search-page-group h2").count()) >= 1);
  assert.ok((await page.locator(".search-page-results mark").count()) >= 1);
  await page.locator("#osr-page-q").fill("ligolo");
  await page.waitForFunction(() => location.search === "?q=ligolo");
  await page.waitForFunction(() => /ligolo/.test(document.querySelector(".search-page > [data-search-status]").textContent));
  await page.locator("#osr-page-q").fill("");
  await page.waitForFunction(() => document.querySelectorAll(".search-page .search-suggestion").length === 3);
  noProblems(page);
});

/* ---------- Navigation ---------- */
test("study maps lead to canonical pages and ATT&CK metadata is searchable", async () => {
  const page = await open("learning/security-plus.html");
  await page.locator(".doc-body a[href='../detection/account-changes.html']").click();
  assert.match(page.url(), /detection\/account-changes\.html$/);
  await page.locator(".search-trigger").click();
  await page.locator("#osr-search-input").fill("T1098");
  await page.locator("#osr-search-results a[href*='account-changes']").first().waitFor();
  noProblems(page);
});

test("sidebar: current group open, others collapsible, state remembered", async () => {
  const page = await open(DOC);
  const current = page.locator('.nav-group[data-current] .nav-toggle');
  assert.equal(await current.getAttribute("aria-expanded"), "true");
  assert.ok(await isVisible(page, '.nav-link[aria-current="page"]'));
  const ad = page.locator("#osr-nav-active-directory .nav-toggle");
  assert.equal(await ad.getAttribute("aria-expanded"), "false");
  assert.equal(await isVisible(page, "#osr-nav-list-active-directory"), false);
  await ad.click();
  assert.equal(await ad.getAttribute("aria-expanded"), "true");
  assert.ok(await isVisible(page, "#osr-nav-list-active-directory"));
  await page.goto(base + "post-exploitation/shells.html");
  assert.equal(await page.locator("#osr-nav-active-directory .nav-toggle").getAttribute("aria-expanded"), "true");
  noProblems(page);
});

test("mobile drawer: opens as a modal, Esc closes, focus returns", async () => {
  const page = await open(DOC, { width: 390, height: 844 });
  assert.equal(await isVisible(page, ".sidebar .nav"), false);
  await page.locator("#osr-nav-toggle").click();
  await page.waitForTimeout(250);
  assert.ok(await isVisible(page, ".sidebar .nav"));
  assert.equal(await page.locator("#osr-sidebar").getAttribute("role"), "dialog");
  assert.equal(await page.locator("#osr-sidebar").getAttribute("aria-modal"), "true");
  assert.ok(await page.evaluate(() => document.getElementById("osr-main").inert), "the page behind is inert");
  assert.ok(await page.evaluate(() => document.activeElement.classList.contains("sidebar-close")));
  await page.keyboard.press("Escape");
  await page.waitForTimeout(250);
  assert.equal(await isVisible(page, ".sidebar .nav"), false);
  assert.equal(await focusedId(page), "osr-nav-toggle");
  assert.equal(await page.evaluate(() => document.getElementById("osr-main").inert), false);
  noProblems(page);
});

test("menu button only appears where the sidebar is a drawer", async () => {
  for (const [width, shown] of [[390, true], [768, true], [1024, false], [1440, false]]) {
    const page = await open(DOC, { width });
    assert.equal(await isVisible(page, "#osr-nav-toggle"), shown, `menu button at ${width}px`);
    assert.equal(await isVisible(page, ".sidebar .nav"), !shown, `sidebar at ${width}px`);
  }
});

test("table of contents: folds on narrow screens, tracks the section in view", async () => {
  const narrow = await open(DOC, { width: 390, height: 844 });
  const toggle = narrow.locator(".toc-toggle");
  assert.equal(await toggle.getAttribute("aria-expanded"), "false");
  assert.equal(await isVisible(narrow, ".toc-list"), false);
  const folded = await toggle.boundingBox();
  assert.ok(folded.height >= 24, `toggle is ${folded.height}px tall; WCAG 2.5.8 asks for 24px`);
  await toggle.click();
  assert.ok(await isVisible(narrow, ".toc-list"));
  const opened = await toggle.boundingBox();
  const firstLink = await narrow.locator(".toc-list a").first().boundingBox();
  assert.ok(opened.y + opened.height <= firstLink.y, "the open toggle must not overlap the first link");

  const wide = await open(DOC, { width: 1440, height: 900 });
  assert.equal(await wide.locator(".toc-toggle").count(), 0);
  assert.ok(await isVisible(wide, ".toc-list"));
  await wide.locator("#sudo-token-reuse--caching").scrollIntoViewIfNeeded();
  await wide.evaluate(() => document.getElementById("sudo-token-reuse--caching").scrollIntoView());
  await wide.waitForFunction(() => {
    const link = document.querySelector('.toc-list a[aria-current="location"]');
    return link && link.getAttribute("href") === "#sudo-token-reuse--caching";
  });
  noProblems(wide);
});

/* ---------- Code ---------- */
test("copy button copies exactly the code shown", async () => {
  const page = await open(DOC, { permissions: ["clipboard-read", "clipboard-write"] });
  const block = page.locator(".code-block").nth(1);
  const expected = (await block.locator("pre code").textContent()).replace(/\n$/, "");
  await block.locator(".code-copy").click();
  await block.locator(".code-copy", { hasText: /^(Copied|Failed)$/ }).waitFor();
  assert.equal(await block.locator(".code-copy").textContent(), "Copied");
  assert.equal(await page.evaluate(() => navigator.clipboard.readText()), expected);
  await page.waitForFunction(() => /copied/i.test(document.getElementById("osr-live").textContent));
  noProblems(page);
});

test("only code blocks that scroll sideways are tab stops", async () => {
  const seen = { overflows: false, fits: false };
  for (const width of [390, 1440]) {
    const page = await open(DOC, { width, height: 900 });
    const states = await page.locator("pre.code").evaluateAll((pres) =>
      pres.map((p) => ({ overflows: p.scrollWidth > p.clientWidth + 1, focusable: p.getAttribute("tabindex") === "0" })));
    for (const s of states) {
      assert.equal(s.focusable, s.overflows, `at ${width}px a block that ${s.overflows ? "scrolls" : "fits"}`);
      seen[s.overflows ? "overflows" : "fits"] = true;
    }
  }
  assert.ok(seen.overflows && seen.fits, "both cases were exercised");
});

/* ---------- Without JavaScript, and reduced motion ---------- */
test("without JavaScript: content, full navigation, no dead controls", async () => {
  const page = await open(DOC, { width: 390, height: 844, js: false });
  assert.ok(await isVisible(page, "main h1"));
  for (const selector of [".search-trigger", "#osr-nav-toggle", ".code-copy"]) {
    assert.equal(await isVisible(page, selector), false, `${selector} is hidden`);
  }
  const lists = await page.locator(".nav-list").evaluateAll((ls) => ls.map((l) => l.offsetHeight > 0));
  assert.ok(lists.length >= 7 && lists.every(Boolean), "every nav group is expanded");
  const order = await page.evaluate(() => {
    const main = document.getElementById("osr-main").getBoundingClientRect();
    const nav = document.getElementById("osr-sidebar").getBoundingClientRect();
    return nav.top >= main.bottom;
  });
  assert.ok(order, "navigation follows the content on small screens");
  const home = await open("index.html", { js: false });
  assert.equal(await isVisible(home, ".home-search"), false);
  const search = await open("search.html", { js: false });
  assert.match(await search.locator("main").textContent(), /needs JavaScript/);
});

test("reduced motion turns off transitions and smooth scrolling", async () => {
  const page = await open(DOC, { width: 390, motion: "reduce" });
  const styles = await page.evaluate(() => ({
    sidebar: getComputedStyle(document.getElementById("osr-sidebar")).transitionDuration,
    scroll: getComputedStyle(document.documentElement).scrollBehavior,
  }));
  assert.ok(styles.sidebar.split(",").every((d) => parseFloat(d) < 0.001), styles.sidebar);
  assert.equal(styles.scroll, "auto");
});

/* ---------- Accessibility scan ---------- */
test("axe-core finds no WCAG 2.2 A/AA violations", async () => {
  const axeSource = require("axe-core").source;
  const tags = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"];
  const found = [];
  async function scan(page, label) {
    await page.addScriptTag({ content: axeSource });
    const result = await page.evaluate((t) => window.axe.run(document, { runOnly: { type: "tag", values: t } }), tags);
    for (const v of result.violations) {
      found.push(`${label}: ${v.id} (${v.impact}) ${v.help} -> ${v.nodes.slice(0, 3).map((n) => n.target.join(" ")).join(", ")}`);
    }
  }
  for (const width of [390, 1440]) {
    for (const url of ["index.html", DOC, "active-directory/index.html", "getting-started.html",
      "search.html?q=chisel", "404.html", "windows-privilege-escalation/token-privileges.html",
      "contributing.html", "learning/index.html", "detection/account-changes.html"]) {
      const page = await open(url, { width });
      await page.waitForTimeout(150);
      await scan(page, `${url} @${width}`);
    }
  }
  const dialog = await open(DOC);
  await dialog.keyboard.press("/");
  await dialog.keyboard.type("kerberoast");
  await dialog.locator("#osr-search-results [role=option]").first().waitFor();
  await scan(dialog, "search dialog");
  const home = await open("index.html");
  await home.keyboard.press("/");
  await home.keyboard.type("chisel");
  await home.locator("#osr-home-results [role=option]").first().waitFor();
  await scan(home, "home search popup");
  const drawer = await open(DOC, { width: 390 });
  await drawer.locator("#osr-nav-toggle").click();
  await drawer.waitForTimeout(250);
  await scan(drawer, "mobile drawer");
  assert.deepEqual(found, []);
});

/* ---------- Runner ---------- */
(async () => {
  if (!fs.existsSync(path.join(SITE, "index.html"))) {
    console.error("No site/ build found. Run `make build` first.");
    process.exit(2);
  }
  const grep = process.argv.includes("--grep") ? process.argv[process.argv.indexOf("--grep") + 1] : null;
  const { server, base: url } = await serve();
  base = url;
  browser = await chromium.launch();
  let failed = 0;
  let ran = 0;
  for (const t of tests) {
    if (grep && !t.name.includes(grep)) continue;
    ran += 1;
    const started = Date.now();
    try {
      await t.fn();
      console.log(`ok    ${t.name} (${Date.now() - started} ms)`);
    } catch (error) {
      failed += 1;
      console.log(`FAIL  ${t.name}\n      ${String(error.message).split("\n").join("\n      ")}`);
    } finally {
      while (contexts.length) await contexts.pop().close();
    }
  }
  await browser.close();
  server.close();
  console.log(`\n${ran - failed} passed, ${failed} failed`);
  process.exit(failed ? 1 : 0);
})();
