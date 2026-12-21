// The two app screenshots in the deck, from the Renesas key brief (no captions):
//   docs/slides/img/inbox-renesas.png  the top of the brief: headline, the four numbers, what we buy, the stock bars
//   docs/slides/img/inbox-note.png     the "What to do" part: the option cards, the first one with its quoted
//                                      clauses opened ("See the clauses"), and the open questions
//
//   env -u ANTHROPIC_API_KEY uv run streamlit run app/app.py --server.headless true --server.port 8501 &
//   node docs/slides/capture_screens.js [base URL, default http://localhost:8501] [output folder]
//
// Browser options as in scripts/capture_app.js: CHROMIUM_PATH (a Chromium binary), CHANNEL (e.g. "chrome"
// on a Mac), PW_MODULE (another Playwright install than the repo root's node_modules/playwright).
const path = require("path");

const ROOT = path.resolve(__dirname, "..", "..");
const OUT = process.argv[3] ? path.resolve(process.argv[3]) : path.join(__dirname, "img");
const BASE = (process.argv[2] || "http://localhost:8501").replace(/\/$/, "");
const LINK = "/brief?story=D1&alert=ALERT-0014";

const { chromium } = require(process.env.PW_MODULE || path.join(ROOT, "node_modules", "playwright"));
const launchOptions = () => (process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH }
  : process.env.CHANNEL ? { channel: process.env.CHANNEL } : {});

// Top of a section heading of the brief (class sdm-b-h), in page pixels.
async function headingTop(page, text) {
  return page.evaluate((t) => {
    const el = [...document.querySelectorAll(".sdm-b-h")].find((e) => e.innerText.trim() === t);
    return el ? el.getBoundingClientRect().top : null;
  }, text);
}

(async () => {
  const browser = await chromium.launch(launchOptions());
  const width = 1600;
  const page = await browser.newPage({ viewport: { width, height: 900 }, deviceScaleFactor: 1.5 });
  try {
    await page.goto(BASE + LINK, { waitUntil: "domcontentloaded" });
    await page.locator('[data-sdm-screen="brief"][data-sdm-alert="ALERT-0014"]').waitFor({ state: "attached", timeout: 90000 });
    await page.waitForFunction(() => !document.querySelector('[data-testid="stStatusWidget"]'), null, { timeout: 60000 });
    await page.waitForTimeout(800);
    // The clauses sit one click deep (docs/ux-plan.md section 8): open the first option's for the slide.
    await page.locator('[data-testid="stExpander"] summary', { hasText: "See the clause" }).first().click();
    await page.waitForTimeout(600);
    const h = await page.evaluate(() => document.querySelector('[data-testid="stMain"]').scrollHeight);
    await page.setViewportSize({ width, height: h });
    await page.waitForTimeout(600);

    const box = await page.evaluate(() => {
      const b = document.querySelector('[data-testid="stMainBlockContainer"]') || document.querySelector(".block-container");
      const r = b.getBoundingClientRect();
      return { x: r.left, width: r.width };
    });
    const head = await page.evaluate(() => {
      const el = document.querySelector(".sdm-b-headline");
      return el ? el.getBoundingClientRect().top : null;
    });
    const todo = await headingTop(page, "What to do");
    const gapsEnd = await headingTop(page, "Decision");
    if (head === null || todo === null || gapsEnd === null) {
      throw new Error("brief sections not found (headline, What to do, Decision)");
    }
    const x = Math.max(0, box.x - 24);
    const w = Math.min(width - x, box.width + 48);
    await page.screenshot({ path: path.join(OUT, "inbox-renesas.png"), clip: { x, y: Math.max(0, head - 24), width: w, height: todo - head + 8 } });
    await page.screenshot({ path: path.join(OUT, "inbox-note.png"), clip: { x, y: todo - 16, width: w, height: gapsEnd - todo + 8 } });
    console.log(`Wrote inbox-renesas.png and inbox-note.png to ${OUT}`);
  } finally {
    await browser.close();
  }
})().catch((e) => { console.error(e.message || e); process.exit(1); });
