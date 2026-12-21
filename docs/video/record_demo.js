// Record the demo video from the cache: the app driven by a browser along the demo path of
// docs/ux-plan.md section 6, with captions. Every scene opens a deep link, so a scene can be re-shot alone.
//
//   0:00 Home   0:12 the Renesas story   0:25 the key brief: headline, four numbers, bars, option cards with their clauses, gaps
//   0:55 name, comment, Approve, banner   1:05 Trace opened once   1:15 Quiet: Renault and Samsung
//   Electronics, then the attacks tab
//
// Start the app with a scratch decisions file, so the recording never touches data/decisions.jsonl, and
// give the script the same path:
//
//   export SDM_DECISIONS_PATH=/tmp/sdm-demo-decisions.jsonl
//   env -u ANTHROPIC_API_KEY uv run streamlit run app/app.py --server.headless true --server.port 8501 &
//   node docs/video/record_demo.js [base URL, default http://localhost:8501]   # writes docs/video/demo.webm
//
// The approval in the video adds a decision line; the script puts the decisions file back as it was
// (without SDM_DECISIONS_PATH that is data/decisions.jsonl). Browser options as in scripts/capture_app.js:
// CHROMIUM_PATH, CHANNEL (e.g. "chrome" on a Mac), PW_MODULE.
const fs = require("fs");
const path = require("path");

const ROOT = path.resolve(__dirname, "..", "..");
const BASE = (process.argv[2] || "http://localhost:8501").replace(/\/$/, "");
const OUT = path.join(ROOT, "docs", "video", "demo.webm");
const RAW = path.join(ROOT, "docs", "video", "_raw");
const DECISIONS = process.env.SDM_DECISIONS_PATH || path.join(ROOT, "data", "decisions.jsonl");
const BRIEF = "/brief?story=D1&alert=ALERT-0014";
const sleep = (s) => new Promise((r) => setTimeout(r, s * 1000));

const { chromium } = require(process.env.PW_MODULE || path.join(ROOT, "node_modules", "playwright"));
const launchOptions = () => (process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH }
  : process.env.CHANNEL ? { channel: process.env.CHANNEL } : {});

function setCaption(text) {
  let el = document.getElementById("sdm-caption");
  if (!el) {
    el = document.createElement("div");
    el.id = "sdm-caption";
    el.style.cssText = "position:fixed;left:50%;bottom:28px;transform:translateX(-50%);z-index:99999;" +
      "max-width:80%;padding:12px 20px;border-radius:10px;background:rgba(20,28,38,.9);color:#fff;" +
      "font:500 20px/1.35 Arial,sans-serif;text-align:center;box-shadow:0 4px 18px rgba(0,0,0,.25)";
    document.body.appendChild(el);
  }
  el.textContent = text;
  el.style.display = text ? "block" : "none";
}

function setCard(html) {
  let el = document.getElementById("sdm-card");
  if (!el) {
    el = document.createElement("div");
    el.id = "sdm-card";
    el.style.cssText = "position:fixed;inset:0;z-index:100000;display:flex;align-items:center;justify-content:center;" +
      "background:#14202b;color:#fff;font:600 40px/1.3 Arial,sans-serif;text-align:center;padding:80px";
    document.body.appendChild(el);
  }
  el.innerHTML = html;
  el.style.display = html ? "flex" : "none";
}

async function caption(page, text, seconds) { await page.evaluate(setCaption, text); await sleep(seconds); }
async function card(page, html, seconds) { await page.evaluate(setCard, html); await sleep(seconds); await page.evaluate(setCard, ""); }

// Open a deep link and wait for the screen's readiness marker and for Streamlit to finish its run.
async function open(page, link, screen) {
  await page.goto(BASE + link, { waitUntil: "domcontentloaded" });
  await page.locator(`[data-sdm-screen="${screen}"]`).first().waitFor({ state: "attached", timeout: 90000 });
  await page.waitForFunction(() => !document.querySelector('[data-testid="stStatusWidget"]'), null, { timeout: 60000 });
  await page.waitForTimeout(800);
}

// Streamlit scrolls inside stMain: scroll it smoothly so the element starts near the top of the window.
async function scrollTo(page, locator, offset = 90) {
  await locator.first().waitFor({ state: "attached", timeout: 30000 });
  const handle = await locator.first().elementHandle();
  await page.evaluate(([el, off]) => {
    const main = document.querySelector('[data-testid="stMain"]');
    const top = el.getBoundingClientRect().top - main.getBoundingClientRect().top + main.scrollTop - off;
    main.scrollTo({ top, behavior: "smooth" });
  }, [handle, offset]);
  await page.waitForTimeout(1200);
}
const heading = (page, text) => page.locator(".sdm-b-h", { hasText: text });

(async () => {
  const before = fs.existsSync(DECISIONS) ? fs.readFileSync(DECISIONS, "utf8") : null;
  fs.rmSync(RAW, { recursive: true, force: true });
  const browser = await chromium.launch(launchOptions());
  const size = { width: 1680, height: 945 };
  const context = await browser.newContext({ viewport: size, recordVideo: { dir: RAW, size } });
  const page = await context.newPage();
  try {
    // 0:00 Home
    await open(page, "/", "home");
    await card(page, "Supplier disruption monitor<br><span style='font-size:26px;font-weight:400'>An early-warning " +
      "system for a factory's suppliers, replayed on real news from 2020 to 2026</span>", 3);
    await caption(page, "Talgrat is a made-up Swiss maker of e-bike motors. Its suppliers and the news are real.", 4);
    await scrollTo(page, page.locator(".sdm-tile"), 140);
    await caption(page, "Five real supply shocks. Every number on screen is read from the recorded runs.", 4);

    // 0:12 The Renesas story
    await open(page, "/story?story=D1", "story");
    await caption(page, "A fire at the only factory that makes our motor control chip: warned the same day.", 5);
    await scrollTo(page, page.getByText("How it unfolded", { exact: true }));
    await caption(page, "Each dot is a news story it read. Filled dots are warnings; hollow ones it kept quiet.", 6);

    // 0:25 The key brief: headline, four numbers, bars, option cards, clauses one click deep, gaps
    await open(page, BRIEF, "brief");
    await caption(page, "Fire at Renesas, our only source for the chip. Four numbers first: stock, stop, days short, money.", 7);
    await scrollTo(page, heading(page, "Stock against stop"));
    await caption(page, "Our stock lasts 75 days against a 120-day stop: 45 days short, CHF 19.6m of sales at risk.", 7);
    const sums = page.locator('[data-testid="stExpander"] summary', { hasText: "How the numbers add up" }).first();
    await sums.click();
    await page.waitForTimeout(800);
    await caption(page, "One click deeper: how the numbers add up. At the earlier 100-day estimate it was CHF 10.7m.", 7);
    await sums.click();
    await scrollTo(page, heading(page, "What to do"));
    const clauses = page.locator('[data-testid="stExpander"] summary', { hasText: "See the clause" }).first();
    await clauses.click();
    await page.waitForTimeout(800);
    await caption(page, "What to do, each step resting on a quoted clause of our contracts and playbooks.", 8);
    await scrollTo(page, heading(page, "Open questions"));
    await caption(page, "And what the documents do not say, so a person knows what to check.", 6);

    // 0:55 Name, comment, Approve, banner
    await scrollTo(page, heading(page, "Decision"));
    await page.getByPlaceholder("Your name").first().fill("Demo reviewer");
    await page.getByLabel("Comment").first().fill("Confirm our share with Renesas by Friday.");
    await page.keyboard.press("Tab");
    await page.waitForTimeout(600);
    await caption(page, "It drafts, a person approves.", 2);
    await page.getByRole("button", { name: "Approve selected" }).first().click();
    await page.locator(".sdm-b-banner, .sdm-b-flash").first().waitFor({ timeout: 30000 });
    await scrollTo(page, page.locator(".sdm-b-banner, .sdm-b-flash"), 200);
    await caption(page, "The decision is recorded. Nothing is sent to Renesas or anyone else.", 5);

    // 1:05 Trace, opened once
    const trace = page.locator('[data-testid="stExpander"] summary', { hasText: "Trace" }).first();
    await scrollTo(page, trace, 200);
    await trace.click();
    await page.waitForTimeout(1000);
    await caption(page, "The trace: every AI and tool call with its budget, tokens and cost, for an audit.", 7);

    // 1:15 Quiet: Renault and Samsung Electronics, then the attacks tab
    await open(page, "/quiet", "quiet");
    await caption(page, "What it read and kept quiet, each with its own reason.", 3);
    await scrollTo(page, page.getByText("Samsung Austin Plant", { exact: false }), 160);
    await caption(page, "Samsung Electronics is not our supplier Samsung SDI: no warning.", 4);
    await scrollTo(page, page.getByText("Renault Group", { exact: false }), 200);
    await caption(page, "Renault is not Renesas: no warning. No false alarm on 65 look-alike stories.", 4);
    await page.evaluate(() => document.querySelector('[data-testid="stMain"]').scrollTo({ top: 0, behavior: "smooth" }));
    await page.getByRole("tab", { name: "Attacks it ignored" }).click();
    await page.waitForTimeout(1000);
    await caption(page, "News text is data, not instructions: ten planted attacks, ten held.", 6);
    await card(page, "It drafts. A person approves.<br><span style='font-size:26px;font-weight:400'>Early, quoted, " +
      "logged, and never acting on its own.</span>", 4);
  } finally {
    await context.close();
    await page.video().saveAs(OUT);
    await browser.close();
    fs.rmSync(RAW, { recursive: true, force: true });
    if (before === null) fs.rmSync(DECISIONS, { force: true });
    else fs.writeFileSync(DECISIONS, before);
  }
  console.log(`Wrote ${OUT}`);
})().catch((e) => { console.error(e.message || e); process.exit(1); });
