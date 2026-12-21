// Record the demo clip for the 5-minute pitch (slide 7): about 50 seconds, no captions, paced to the
// lines of docs/video-script.md, slide 7. The speaker talks over it.
//
//   export SDM_DECISIONS_PATH=/tmp/sdm-demo-decisions.jsonl
//   env -u ANTHROPIC_API_KEY uv run streamlit run app/app.py --server.headless true --server.port 8501 &
//   CHANNEL=chrome node docs/video/record_pitch_demo.js      # writes docs/video/demo-cut.mp4
//
// It takes screenshots of the app at 1280 x 720 with a device scale of 1.5 (so 1920 x 1080, with the
// text one and a half times as large as on a laptop) and joins them with ffmpeg; nothing is recorded
// while a page loads, so each scene starts on a ready screen. Needs ffmpeg on the PATH. The approval
// in the clip adds a decision line; the script puts the decisions file back as it was.
const fs = require("fs");
const os = require("os");
const path = require("path");
const { execFileSync } = require("child_process");

const ROOT = path.resolve(__dirname, "..", "..");
const BASE = (process.argv[2] || "http://localhost:8501").replace(/\/$/, "");
const OUT = path.join(ROOT, "docs", "video", "demo-cut.mp4");
const POSTER = path.join(ROOT, "docs", "video", "demo-cut.jpg");
const DECISIONS = process.env.SDM_DECISIONS_PATH || path.join(ROOT, "data", "decisions.jsonl");
const sleep = (s) => new Promise((r) => setTimeout(r, s * 1000));
const { chromium } = require(process.env.PW_MODULE || path.join(ROOT, "node_modules", "playwright"));
const launchOptions = () => (process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH }
  : process.env.CHANNEL ? { channel: process.env.CHANNEL } : {});

async function open(page, link, screen) {
  await page.goto(BASE + link, { waitUntil: "domcontentloaded" });
  await page.locator(`[data-sdm-screen="${screen}"]`).first().waitFor({ state: "attached", timeout: 90000 });
  await page.waitForFunction(() => !document.querySelector('[data-testid="stStatusWidget"]'), null, { timeout: 60000 });
  await page.waitForTimeout(900);
}
// Streamlit scrolls inside stMain: scroll it smoothly so the element starts near the top of the window.
async function scrollTo(page, locator, offset = 80) {
  await locator.first().waitFor({ state: "attached", timeout: 30000 });
  const handle = await locator.first().elementHandle();
  await page.evaluate(([el, off]) => {
    const main = document.querySelector('[data-testid="stMain"]');
    const top = el.getBoundingClientRect().top - main.getBoundingClientRect().top + main.scrollTop - off;
    main.scrollTo({ top, behavior: "smooth" });
  }, [handle, offset]);
  await page.waitForTimeout(1100);
}
const heading = (page, text) => page.locator(".sdm-b-h", { hasText: text });

(async () => {
  const before = fs.existsSync(DECISIONS) ? fs.readFileSync(DECISIONS, "utf8") : null;
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "pitch-demo-"));
  const browser = await chromium.launch(launchOptions());
  const context = await browser.newContext({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1.5 });
  const page = await context.newPage();
  const frames = [];                       // [file, time in ms, scene]
  let on = false, alive = true, scene = 0;
  const camera = (async () => {
    while (alive) {
      if (on) {
        const t = Date.now();
        try {
          const file = path.join(dir, `${String(frames.length).padStart(5, "0")}.jpg`);
          fs.writeFileSync(file, await page.screenshot({ type: "jpeg", quality: 93 }));
          frames.push([file, t, scene]);
        } catch (e) { /* a frame lost while the page changes is fine */ }
      }
      await sleep(0.03);
    }
  })();
  const roll = async (seconds) => { on = true; await sleep(seconds); };
  const cut = async () => { on = false; scene += 1; await sleep(0.25); };
  try {
    // 1. The Renesas story and its timeline: "This is the Renesas fire ... each filled dot is a warning"
    await open(page, "/story?story=D1", "story");
    await roll(1.2);
    await scrollTo(page, page.getByText("How it unfolded", { exact: true }), 70);
    await roll(3.6);
    await cut();
    // 2. The brief: headline and four numbers, then stock against the stop
    await open(page, "/brief?story=D1&alert=ALERT-0014", "brief");
    await roll(6.4);
    await scrollTo(page, heading(page, "Stock against stop"), 70);
    await roll(5.4);
    // 3. What to do, with the clause behind the first step
    await scrollTo(page, heading(page, "What to do"), 70);
    await roll(1.6);
    await page.locator('[data-testid="stExpander"] summary', { hasText: "See the clause" }).first().click();
    await roll(4.6);
    // 4. A person approves
    await scrollTo(page, heading(page, "Decision"), 70);
    await page.getByPlaceholder("Your name").first().fill("Purchasing lead");
    await page.keyboard.press("Tab");
    await roll(1.4);
    await page.getByRole("button", { name: "Approve selected" }).first().click();
    await page.locator(".sdm-b-banner, .sdm-b-flash").first().waitFor({ timeout: 30000 });
    await scrollTo(page, page.locator(".sdm-b-banner, .sdm-b-flash"), 160);
    await roll(2.4);
    await cut();
    // 5. What it kept quiet: Samsung Electronics is not Samsung SDI
    await open(page, "/quiet", "quiet");
    await roll(1.2);
    await scrollTo(page, page.getByText("Samsung Austin Plant", { exact: false }), 150);
    await roll(4.6);
    // 6. The planted stories it ignored
    await page.evaluate(() => document.querySelector('[data-testid="stMain"]').scrollTo({ top: 0 }));
    await page.getByRole("tab", { name: "Attacks it ignored" }).click();
    await page.waitForTimeout(900);
    await roll(4.0);
    on = false;
  } finally {
    alive = false;
    await camera;
    await browser.close();
    if (before === null) fs.rmSync(DECISIONS, { force: true });
    else fs.writeFileSync(DECISIONS, before);
  }
  // Each frame is shown until the next one of its scene was taken; the last of a scene for a moment.
  const lines = [];
  frames.forEach(([file, t, sc], i) => {
    const next = frames[i + 1];
    const d = next && next[2] === sc ? Math.max(0.02, (next[1] - t) / 1000) : 0.2;
    lines.push(`file '${file}'`, `duration ${d.toFixed(3)}`);
  });
  lines.push(`file '${frames[frames.length - 1][0]}'`);
  const list = path.join(dir, "frames.txt");
  fs.writeFileSync(list, lines.join("\n") + "\n");
  execFileSync("ffmpeg", ["-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", list,
    "-vf", "fps=25,scale=1920:1080:flags=lanczos,format=yuv420p", "-c:v", "libx264", "-crf", "21", "-preset", "slow",
    "-movflags", "+faststart", "-an", OUT]);
  fs.copyFileSync(frames.find((f) => f[2] === 1)[0], POSTER);       // the brief with its four numbers
  fs.rmSync(dir, { recursive: true, force: true });
  console.log(`Wrote ${OUT} from ${frames.length} frames in ${scene + 1} scenes`);
})().catch((e) => { console.error(e.message || e); process.exit(1); });
