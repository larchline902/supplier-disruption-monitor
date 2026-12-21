// Screenshots of every screen of the app at 1440 and 1024 wide, into docs/img/app/<screen>-<width>.png
// (docs/ux-plan.md section 6), with three checks per screen that fail the run:
//   - overflow: an element with overflow hidden whose content is wider than the element (more than 2px),
//     or text that runs past the right edge of the viewport;
//   - no code on the surface: the code pattern below must match nothing in the page text, apart from the
//     collapsed "Why it thinks so" and "Trace" sections;
//   - word budget (docs/ux-plan.md section 8): the visible words on load, counted as the innerText of
//     [data-testid="stMain"] with every expander collapsed and the footer excluded, must stay within
//     the screen's budget. Quiet counts only the words before its first group (the first expander).
//     Every line reports the count, so the run doubles as the word-count record.
//
//   env -u ANTHROPIC_API_KEY uv run streamlit run app/app.py --server.headless true --server.port 8501 &
//   node scripts/capture_app.js [base URL] [--only=<screen>] [--out=<folder>]
//
// The base URL defaults to http://localhost:8501. --only=home (or brief-renesas, story-d1, ...) takes one
// screen; --out writes somewhere else than docs/img/app/. Playwright 1.49.1 comes from the repo root
// (npm i playwright@1.49.1 && npx playwright install chromium; node_modules is gitignored).
// Browser: CHROMIUM_PATH=/path/to/chrome uses that Chromium; CHANNEL=chrome uses the installed Chrome
// (on a Mac); otherwise Playwright's own Chromium. PW_MODULE=/path/to/playwright requires another
// Playwright install instead of the repo's (see docs/blocked.md).
const fs = require("fs");
const path = require("path");

const ROOT = path.resolve(__dirname, "..");
const args = process.argv.slice(2);
const flag = (name) => (args.find((a) => a.startsWith(`--${name}=`)) || "").split("=").slice(1).join("=") || null;
const BASE = (args.find((a) => !a.startsWith("--")) || "http://localhost:8501").replace(/\/$/, "");
const ONLY = flag("only");
const OUT = path.resolve(flag("out") || path.join(ROOT, "docs", "img", "app"));
const WIDTHS = [1440, 1024];
const CODE_RE = "\\b(S\\d{2}|SS\\d{2}|PT\\d{2}|P[1-5]|L[1-5]|CASE-\\d+|ALERT-\\d+|D[1-5]-\\d+|DX-\\d+)\\b";
const COLLAPSED = ["Why it thinks so", "Trace"];
// Visible words on load per screen kind; "before" counts only the words above the first expander.
const BUDGETS = { home: { max: 400 }, story: { max: 450 }, brief: { max: 500 }, quiet: { max: 80, before: true } };

function playwright() {
  const where = process.env.PW_MODULE || path.join(ROOT, "node_modules", "playwright");
  return require(where);
}

function launchOptions() {
  if (process.env.CHROMIUM_PATH) return { executablePath: process.env.CHROMIUM_PATH };
  if (process.env.CHANNEL) return { channel: process.env.CHANNEL };
  return {};
}

// The key warning of each story: the earliest warning with the story's peak severity (Home's
// "What we should do" button). The capture checks the page's marker names the same warning.
const KEY_BRIEFS = [
  ["brief-renesas", "D1", "ALERT-0014"],
  ["brief-texas", "D3", "ALERT-0001"],
  ["brief-suez", "D2", "ALERT-0008"],
  ["brief-red-sea", "D4", "ALERT-0020"],
  ["brief-magnets", "D5", "ALERT-0011"],
];

const SCREENS = [
  { name: "home", url: "/", screen: "home" },
  ...["D1", "D3", "D2", "D4", "D5"].map((d) => ({ name: `story-${d.toLowerCase()}`, url: `/story?story=${d}`,
    screen: "story", attrs: { story: d } })),
  ...KEY_BRIEFS.map(([name, d, a]) => ({ name, url: `/brief?story=${d}&alert=${a}`, screen: "brief",
    attrs: { story: d, alert: a } })),
  { name: "quiet", url: "/quiet", screen: "quiet" },
  { name: "quiet-attacks", url: "/quiet", screen: "quiet", tab: "Attacks it ignored" },
  { name: "run", url: "/run", screen: "run" },
];

// Runs in the page. The visible words on load: footer excluded; with before=true only the words above
// the first visible expander. Collapsed expanders are not rendered, so innerText leaves them out.
// Streamlit draws icons from a font, so an expander arrow is the text "keyboard_arrow_right" in
// innerText; icon names (snake_case, never a plain English word) are not counted.
function wordCount({ before }) {
  const main = document.querySelector('[data-testid="stMain"]');
  const count = (t) => (t.replace(/\b[a-z]+(?:_[a-z]+)+\b/g, " ").match(/[A-Za-z0-9][A-Za-z0-9'’.,%-]*/g) || []).length;
  let text = main.innerText;
  const footer = main.querySelector(".sdm-footer");
  if (footer) text = text.split(footer.innerText).join(" ");
  if (before) {
    const first = [...main.querySelectorAll('[data-testid="stExpander"] summary')].find((e) => e.offsetParent !== null);
    if (first && first.innerText.trim()) text = text.split(first.innerText.trim())[0];
  }
  return count(text);
}

// Runs in the page. Returns a list of problems, empty when the screen is clean.
function pageChecks({ codeRe, collapsed }) {
  const problems = [];
  const main = document.querySelector('[data-testid="stMain"]');
  if (!main) return ["no stMain element"];
  const name = (el) => {
    const id = el.getAttribute("data-testid") || el.className || el.tagName;
    const text = (el.innerText || "").trim().replace(/\s+/g, " ").slice(0, 70);
    return `${el.tagName.toLowerCase()}[${String(id).slice(0, 60)}] "${text}"`;
  };
  const vw = document.documentElement.clientWidth;
  for (const el of main.querySelectorAll("*")) {
    const style = getComputedStyle(el);
    if (style.display === "none" || style.visibility === "hidden") continue;
    if (el.closest("details:not([open])")) continue;
    const clips = ["hidden", "clip"].includes(style.overflowX) || ["hidden", "clip"].includes(style.overflow);
    if (clips && el.scrollWidth - el.clientWidth > 2 && el.clientWidth > 2) {
      problems.push(`overflow: ${name(el)} is ${el.scrollWidth}px wide inside ${el.clientWidth}px`);
    }
    if (el.children.length === 0 && (el.textContent || "").trim()) {
      const r = el.getBoundingClientRect();
      if (r.width > 0 && r.right > vw + 2) problems.push(`clipped: ${name(el)} ends at ${Math.round(r.right)}px of ${vw}px`);
    }
  }
  // Page text, without the collapsed sections in case their content is in innerText.
  let text = main.innerText;
  for (const exp of main.querySelectorAll('[data-testid="stExpander"]')) {
    const summary = exp.querySelector("summary");
    const label = summary ? summary.innerText.trim() : "";
    if (collapsed.some((c) => label.startsWith(c))) text = text.split(exp.innerText).join(" ");
  }
  const re = new RegExp(codeRe, "g");
  const hits = [...new Set(text.match(re) || [])];
  if (hits.length) {
    const lines = text.split("\n").filter((l) => new RegExp(codeRe).test(l)).slice(0, 3);
    problems.push(`codes on the surface: ${hits.join(", ")} in: ${lines.map((l) => JSON.stringify(l.slice(0, 120))).join(" | ")}`);
  }
  return problems;
}

async function settle(page) {
  // Streamlit shows a "Running..." status widget while a script run is in progress.
  await page.waitForFunction(() => !document.querySelector('[data-testid="stStatusWidget"]'), null,
    { timeout: 60000 }).catch(() => {});
  await page.waitForTimeout(600);
  await page.waitForFunction(() => !document.querySelector('[data-testid="stStatusWidget"]'), null,
    { timeout: 60000 });
}

async function capture(browser, s, width) {
  const page = await browser.newPage({ viewport: { width, height: 900 } });
  const failures = [];
  let words = null;
  try {
    await page.goto(BASE + s.url, { waitUntil: "domcontentloaded" });
    const marker = page.locator(`[data-sdm-screen="${s.screen}"]`);
    await marker.first().waitFor({ state: "attached", timeout: 90000 });
    await settle(page);
    for (const [k, v] of Object.entries(s.attrs || {})) {
      const got = await marker.first().getAttribute(`data-sdm-${k}`);
      if (got !== v) failures.push(`marker ${k}=${got}, expected ${v}`);
    }
    if (s.tab) {
      await page.getByRole("tab", { name: s.tab }).click();
      await page.waitForTimeout(800);
    }
    const budget = BUDGETS[s.screen];
    if (budget) {
      words = await page.evaluate(wordCount, { before: Boolean(budget.before) });
      if (words > budget.max) failures.push(`over the word budget: ${words} visible words, budget ${budget.max}`);
    }
    const h = await page.evaluate(() => document.querySelector('[data-testid="stMain"]').scrollHeight);
    await page.setViewportSize({ width, height: Math.max(600, h) });
    await page.waitForTimeout(500);
    failures.push(...(await page.evaluate(pageChecks, { codeRe: CODE_RE, collapsed: COLLAPSED })));
    const file = path.join(OUT, `${s.name}-${width}.png`);
    await page.screenshot({ path: file, fullPage: true });
    return { file, failures, words };
  } catch (e) {
    return { file: null, failures: [...failures, String(e.message || e).split("\n")[0]], words };
  } finally {
    await page.close();
  }
}

(async () => {
  const screens = ONLY ? SCREENS.filter((s) => s.name === ONLY) : SCREENS;
  if (!screens.length) {
    console.error(`No screen called ${ONLY}. Screens: ${SCREENS.map((s) => s.name).join(", ")}`);
    process.exit(2);
  }
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await playwright().chromium.launch(launchOptions());
  let failed = 0;
  try {
    for (const s of screens) {
      for (const width of WIDTHS) {
        const { file, failures, words } = await capture(browser, s, width);
        const budget = BUDGETS[s.screen];
        const count = words === null ? "" : `  ${words}/${budget.max} words${budget.before ? " before the first group" : ""}`;
        if (failures.length) {
          failed += 1;
          console.log(`FAIL ${s.name}-${width}${count}`);
          for (const f of failures.slice(0, 12)) console.log(`  ${f}`);
          if (failures.length > 12) console.log(`  and ${failures.length - 12} more`);
        } else {
          console.log(`ok   ${path.relative(ROOT, file)}${count}`);
        }
      }
    }
  } finally {
    await browser.close();
  }
  console.log(failed ? `${failed} screenshot(s) failed the checks` : `All screenshots written to ${path.relative(ROOT, OUT) || OUT}`);
  process.exit(failed ? 1 : 0);
})();
