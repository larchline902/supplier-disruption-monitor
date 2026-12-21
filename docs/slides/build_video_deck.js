// Build the deck for the 5-minute pitch video (Moodle brief of 11 Nov 2026). The order follows the
// assessment criteria: problem with evidence, KPIs, business case, solution and demo, results on
// the KPIs, the ask. Every number comes from eval/results/, so the slides match the evaluation.
//
//   uv run python eval/business_case.py    # once, writes eval/results/business_case.json
//   node docs/slides/build_video_deck.js   # writes video-deck.html, .pdf and .pptx, and docs/video-script.md
//
// video-deck.pptx is the file we record in (PowerPoint, lines in the speaker notes, the demo clip on slide 7).
// video-deck.html is the same deck for the browser: one file, animated, opens in any browser. Right arrow or
// space moves on (each press brings in the next piece of a slide), left arrow goes back, F is full
// screen. The .pdf and the .pptx hold the same slides without animation; the .pptx has the script
// in its speaker notes. To change a slide, change this file and rebuild.
// Needs Google Chrome (CHROME=<path> to override) and pdftoppm (poppler).
// The bottom right corner of every slide is left empty for the speaker's camera picture.
const fs = require("fs");
const os = require("os");
const path = require("path");
const { execFileSync } = require("child_process");
const pptxgen = require("pptxgenjs");

const ROOT = path.resolve(__dirname, "..", "..");
const RES = path.join(ROOT, "eval", "results");
const OUT = (ext) => path.join(__dirname, `video-deck.${ext}`);
const read = (f) => JSON.parse(fs.readFileSync(path.join(RES, f), "utf8"));

const DEMO_CLIP = path.join(ROOT, "docs", "video", "demo-cut.mp4"), DEMO_POSTER = path.join(ROOT, "docs", "video", "demo-cut.jpg");
const DEMO_SECONDS = 45;                 // the clip on slide 7 (docs/video/record_pitch_demo.js); checked below when ffprobe is there
let DEMO_FRAME = null;                   // where the clip sits on the slide, set by slide 7
try {
  const d = parseFloat(execFileSync("ffprobe", ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", DEMO_CLIP]).toString());
  if (Math.abs(d - DEMO_SECONDS) > 1.5) throw new Error(`the demo clip runs ${d.toFixed(1)} s, the script assumes ${DEMO_SECONDS}`);
} catch (e) { if (e.code !== "ENOENT") throw e; }

const bc = read("business_case.json");
const test = read("test_final.json").full.metrics;
const dev = read("dev_v2.json").full.metrics;

// Numbers on the slides
const kf = (x) => Math.round(x / 1000);                                   // CHF thousand
const k = (x) => `CHF ${kf(x).toLocaleString("en-US")}k`;
const chf = (x) => `CHF ${(Math.round(x / 1000) * 1000).toLocaleString("en-US")}`;
const devAlerts = fs.readFileSync(path.join(ROOT, "data", "runs", "dev", "alerts.jsonl"), "utf8").trim().split("\n").map(JSON.parse);
const riskMax = Math.max(...devAlerts.map((a) => (a.exposure && a.exposure.report ? a.exposure.report.total_revenue_at_risk_chf : 0)));
const riskM = (riskMax / 1e6).toFixed(1);
const marginDay = bc.margin_per_day_chf, revenueDay = bc.revenue_per_day_chf;
const marginPct = Math.round((100 * marginDay) / revenueDay);
const gained = bc.days_gained_measured, breakEven = bc.break_even_days.toFixed(1);
const premium = -bc.net_run_per_year_chf;
const oneOff = Object.values(bc.one_off_chf), runYear = bc.run_total_per_year_chf, years = bc.horizon_years;
const cash = bc.cumulative_cash_chf, endBase = cash.one_event_base[years];
const tailM = (bc.tail_value_margin_chf / 1e6).toFixed(1);
const worst = bc.max_cash_out_chf.no_event, lowFire = bc.max_cash_out_chf.one_event_base;   // the lowest points of the cash lines
const everyBase = Math.round(bc.break_even_interval_years.base);                              // one such fire every N years
const stockDay = bc.stock_value_per_day_chf, carryDay = bc.carry_per_stock_day_chf, carryPct = Math.round(100 * bc.carrying_rate);
const stockSaving = bc.stock_saving_per_year_chf, stockEnd = cash.stock_route[years];
const [rangeLo, rangeHi] = bc.days_gained_range;
const blind = read("blind.json"), live = read("live_week.json").summary;
const blindItems = fs.readFileSync(path.join(ROOT, "data", "corpus", "blind.jsonl"), "utf8").trim().split("\n").map(JSON.parse);
const blindNear = blindItems.filter((i) => i.disruption_id === "distractor").length, blindFalse = blind.full.metrics.alerting.false_alarms.count;
const strikeRaised = blind.full.metrics.alerting.disruptions.D7.alerts, strikeExpected = blind.meta.expected_alerts.D7.length;
const lookAlikes = test.alerting.false_alarms.distractors + dev.alerting.false_alarms.distractors;
const falseAlarms = test.alerting.false_alarms.count + dev.alerting.false_alarms.count;
const tD1 = dev.alerting.disruptions.D1.time_to_alert_days, tD2 = test.alerting.disruptions.D2.time_to_alert_days;
const tD3 = test.alerting.disruptions.D3.time_to_alert_days;
const wD5 = test.alerting.disruptions.D5.warning_time_days, wD4 = dev.alerting.disruptions.D4.warning_time_days;
const usdTest = test.cost.usd_per_item, usdDev = dev.cost.usd_per_item;
// The script says some numbers in words; stop the build if the evaluation no longer agrees
const expect = (name, got, want) => { if (String(got) !== String(want)) throw new Error(`${name} is ${got}, the script says ${want}`); };
expect("sales at risk, CHF m", riskM, "19.6"); expect("margin a day, k", kf(marginDay), 150); expect("sales a day, k", kf(revenueDay), 444);
expect("days gained", gained, 3.5); expect("break-even days", breakEven, "1.4"); expect("value upper, k", kf(bc.event_value_upper_chf), 525);
expect("value base, k", kf(bc.event_value_base_chf), 262); expect("3-year cost, k", kf(bc.total_cost_chf), 215); expect("premium, k", kf(premium), 16);
expect("ahead after 3 years, k", kf(endBase), 110); expect("rare-earth case, CHF m", tailM, "2.4"); expect("rare-earth warning", wD5, 61);
expect("Red Sea", wD4, -1); expect("times to alert", [tD1, tD2, tD3], [0, 0, 2]); expect("look-alikes", lookAlikes, 65); expect("false alarms", falseAlarms, 0);
expect("pilot, k", kf(oneOff[1]), 23); expect("most it can lose, k", kf(-worst), 153); expect("fire needed every N years", everyBase, 5);
expect("replayed years and stops that outlasted stock", [bc.replay_years, bc.events_outlasting_stock], [5, 1]);
expect("a day of stock a year, k", kf(carryDay), 36); expect("two days of stock a year, k", kf(stockSaving), 71); expect("stock route after 3 years, k", kf(stockEnd), 60);
expect("stock days banked", bc.stock_days_banked, 2); expect("break-even days of stock", bc.break_even_stock_days.toFixed(1), breakEven);
expect("days gained, smallest and largest", [rangeLo, rangeHi], [2.5, 4.5]);
expect("fresh near-misses and their false alarms", [blindNear, blindFalse], [27, 0]); expect("fresh stories", blind.meta.items, 65);
expect("strike warnings on fresh news", [strikeRaised, strikeExpected], [2, 4]);
expect("live week", [live.ran, live.relevant_found, live.relevant, live.lookalikes, live.false_alarms, live.warnings], [7, 5, 5, 2, 0, 0]);
if (!(usdTest < 0.005 && usdDev < 0.01)) throw new Error("cost per item changed");

// ---------------------------------------------------------------- look
const INK = "#1B2633", GREY = "#5B6B7B", RULE = "#DCE3EA", GREEN = "#1F6F5C", GREEN_M = "#5FA391", GREEN_L = "#9CCBBF",
  RED = "#C2402D", RED_BG = "#F6E3DF", AMBER = "#B7791F";
const FONT = path.join(ROOT, "app", "static", "fonts", "InstrumentSans-Bold.ttf");
const MARK = (px) => `<svg width="${px}" height="${px}" viewBox="0 0 24 24"><path d="M20.46 8.92A9 9 0 1 1 13.56 3.14" fill="none" stroke="${GREEN}" stroke-width="2" stroke-linecap="round"/><circle cx="12" cy="12" r="3.5" fill="${GREEN}"/></svg>`;
const CSS = `
@font-face { font-family: "Instrument Sans"; font-weight: 700; src: url("data:font/ttf;base64,${fs.readFileSync(FONT).toString("base64")}") format("truetype"); }
@page { size: 1920px 1080px; margin: 0; }
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body { background: #fff; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { font-family: "Helvetica Neue", Helvetica, Arial, sans-serif; color: ${INK}; font-size: 28px; line-height: 1.32; }
.slide { width: 1920px; height: 1080px; position: relative; overflow: hidden; page-break-after: always; break-after: page; }
.d { font-family: "Instrument Sans", "Helvetica Neue", Arial, sans-serif; font-weight: 700; letter-spacing: -0.01em; }
.abs { position: absolute; }
.head { position: absolute; left: 96px; right: 96px; top: 52px; height: 58px; display: flex; align-items: center; justify-content: space-between; border-bottom: 1.5px solid ${RULE}; }
.brand { display: flex; align-items: center; gap: 12px; font-size: 24px; }
.nav { display: flex; gap: 40px; font-size: 22px; color: ${GREY}; height: 58px; }
.nav span { display: flex; align-items: center; border-bottom: 4px solid transparent; margin-bottom: -1.5px; }
.nav .on { color: ${INK}; font-weight: 700; border-bottom-color: ${GREEN}; }
h1 { position: absolute; left: 96px; top: 150px; width: 1728px; font-size: 62px; line-height: 1.12; }
.foot { position: absolute; left: 96px; bottom: 34px; font-size: 19px; color: ${GREY}; display: flex; gap: 22px; }
.foot b { color: ${INK}; }
.label { font-size: 22px; font-weight: 700; color: ${GREY}; text-transform: uppercase; letter-spacing: 0.06em; padding-bottom: 12px; border-bottom: 2.5px solid ${INK}; }
.item { padding: 20px 0; border-bottom: 1.5px solid ${RULE}; }
.src { font-size: 20px; color: ${GREY}; }
.take { position: absolute; left: 96px; width: 1360px; font-size: 38px; line-height: 1.2; }
.green { color: ${GREEN}; } .red { color: ${RED}; } .grey { color: ${GREY}; } .amber { color: ${AMBER}; }
table { border-collapse: collapse; width: 100%; }
th { text-align: left; font-size: 22px; color: ${GREY}; text-transform: uppercase; letter-spacing: 0.06em; padding: 0 24px 12px 0; border-bottom: 2.5px solid ${INK}; }
td { padding: 0 24px 0 0; border-bottom: 1.5px solid ${RULE}; vertical-align: middle; font-size: 26px; line-height: 1.25; }
td.k { font-weight: 700; } td.n { font-size: 20px; color: ${GREY}; width: 44px; }
.dot { display: inline-block; width: 16px; height: 16px; border-radius: 50%; margin-right: 12px; }
/* builds */
.s { opacity: 0; transform: translateY(18px); transition: opacity .55s ease, transform .6s cubic-bezier(.2,.7,.2,1); }
.s.in { opacity: 1; transform: none; }
.s.fade { transform: none; }
.s.grow { opacity: 1; transform: scaleX(0); transform-origin: left center; transition: transform .9s cubic-bezier(.2,.7,.2,1); }
.s.growy { opacity: 1; transform: scaleY(0); transform-origin: center top; transition: transform .6s cubic-bezier(.2,.7,.2,1); }
.s.grow.in, .s.growy.in { transform: none; }
.s.pop { transform: scale(.4); transition: opacity .3s ease, transform .5s cubic-bezier(.3,1.6,.5,1); }
.s.pop.in { transform: none; }
svg .s.grow { transform-box: fill-box; }
svg .s.draw { transform: none; stroke-dasharray: 1; stroke-dashoffset: 1; transition: stroke-dashoffset 1.3s ease, opacity .05s; }
svg .s.draw.in { stroke-dashoffset: 0; }
tr.s { opacity: 1; transform: none; }
tr.s td { opacity: 0; transform: translateY(16px); transition: opacity .5s ease, transform .55s cubic-bezier(.2,.7,.2,1); transition-delay: inherit; }
tr.s.in td { opacity: 1; transform: none; }
.still .s, .still tr.s td { transition: none !important; }
#hint { position: absolute; right: 96px; bottom: 34px; font-size: 19px; color: ${GREY}; transition: opacity .6s; }
@media screen {
  html, body { height: 100%; overflow: hidden; }
  #stage { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; transform-origin: 0 0; }
  .slide { position: absolute; left: 0; top: 0; display: none; }
  .slide.active { display: block; }
  body.idle { cursor: none; }
}
@media print {
  .s, tr.s td { opacity: 1 !important; transform: none !important; stroke-dashoffset: 0 !important; transition: none !important; }
  #hint { display: none; }
  #stage { transform: none !important; }
  .vid { display: none !important; }
}
`;
const JS = `
const stage = document.getElementById("stage"), slides = [...document.querySelectorAll(".slide")];
let cur = 0, step = 0, idle;
const last = (s) => Math.max(0, ...[...s.querySelectorAll("[data-step]")].map((e) => +e.dataset.step));
function media() {
  document.querySelectorAll("video").forEach((v) => {
    const live = v.closest(".slide") === slides[cur] && v.classList.contains("in");
    if (live) { if (v.paused) { v.currentTime = 0; v.play().catch(() => {}); } }
    else if (!v.paused || v.currentTime) { v.pause(); v.currentTime = 0; }
  });
}
const apply = () => { slides[cur].querySelectorAll("[data-step]").forEach((e) => e.classList.toggle("in", +e.dataset.step <= step)); media(); };
const mark = () => history.replaceState(null, "", "#" + (cur + 1) + "." + step);
function fit() { const k = Math.min(innerWidth / 1920, innerHeight / 1080);
  stage.style.transform = "translate(" + (innerWidth - 1920 * k) / 2 + "px," + (innerHeight - 1080 * k) / 2 + "px) scale(" + k + ")"; }
function show(i, st, instant) {
  cur = i; step = st; const s = slides[i];
  slides.forEach((x, j) => x.classList.toggle("active", j === i));
  s.querySelectorAll("[data-step]").forEach((e) => e.classList.remove("in"));
  void s.offsetWidth;                       // lay the slide out with its pieces hidden, so they animate in
  if (instant) { s.classList.add("still"); apply(); void s.offsetWidth; s.classList.remove("still"); }
  else apply();
  mark();
}
function next() { if (step < last(slides[cur])) { step += 1; apply(); mark(); } else if (cur < slides.length - 1) show(cur + 1, 0); }
function prev() { if (step > 0) { step -= 1; apply(); mark(); } else if (cur > 0) show(cur - 1, last(slides[cur - 1]), true); }
addEventListener("keydown", (e) => {
  const hint = document.getElementById("hint"); if (hint) hint.style.opacity = 0;
  if (["ArrowRight", " ", "PageDown", "Enter"].includes(e.key)) { e.preventDefault(); next(); }
  else if (["ArrowLeft", "PageUp", "Backspace"].includes(e.key)) { e.preventDefault(); prev(); }
  else if (e.key === "Home") show(0, 0);
  else if (e.key === "f" || e.key === "F") { document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen(); }
});
addEventListener("click", next);
addEventListener("mousemove", () => { document.body.classList.remove("idle"); clearTimeout(idle); idle = setTimeout(() => document.body.classList.add("idle"), 1500); });
addEventListener("resize", fit);
fit();
function fromAddress() {
  const m = location.hash.match(/^#(\\d+)(?:\\.(\\d+))?$/), still = location.search.includes("still");
  const i0 = m ? Math.min(slides.length, Math.max(1, +m[1])) - 1 : 0;
  show(i0, m && m[2] !== undefined ? Math.min(+m[2], last(slides[i0])) : (still ? last(slides[i0]) : 0), still);
}
addEventListener("hashchange", fromAddress);
fromAddress();
`;
// A piece of a slide that comes in at a given step (0 = when the slide opens), after a delay in seconds
const A = (step, delay = 0, kind = "", style = "") => `class="s ${kind}" data-step="${step}" style="transition-delay:${delay}s;${style}"`;
const NAV = ["Problem", "KPIs", "Business case", "Solution", "Results"];
let page = 0;
function slide(on, title, body) {
  page += 1;
  const nav = NAV.map((n) => `<span class="${n === on ? "on" : ""}">${n}</span>`).join("");
  return `<section class="slide">
<div class="head"><div class="brand d">${MARK(34)}<span>Supplier disruption monitor</span></div><div class="nav">${nav}</div></div>
<h1 ${A(0, 0.05, "d")}>${title}</h1>
${body}
<div class="foot"><b>${String(page).padStart(2, "0")}</b><span>Talgrat is a made-up company. Its suppliers and the news stories are real.</span></div>
</section>`;
}
const item = (lead, text, src, step = 0, delay = 0) => `<div ${A(step, delay, "item")}><b>${lead}</b> ${text}${src ? ` <span class="src">${src}</span>` : ""}</div>`;

// ---------------------------------------------------------------- slides
const slides = [];
const notes = [];

// 1 Title
page += 1;
slides.push(`<section class="slide">
<div class="abs" style="left:96px; top:270px"><svg width="120" height="120" viewBox="0 0 24 24"><path ${A(0, 0.1, "draw")} pathLength="1" d="M20.46 8.92A9 9 0 1 1 13.56 3.14" fill="none" stroke="${GREEN}" stroke-width="2" stroke-linecap="round"/><circle ${A(0, 0.9, "pop", "transform-box:fill-box; transform-origin:center")} cx="12" cy="12" r="3.5" fill="${GREEN}"/></svg></div>
<div ${A(0, 0.5, "abs d", "left:96px; top:420px; font-size:124px; line-height:1.02")}>Supplier disruption monitor</div>
<div ${A(0, 0.8, "abs", "left:100px; top:576px; font-size:44px; width:1500px")}>What it is worth to hear about a supply shock a few days earlier</div>
<div ${A(0, 1.2, "abs grow", `left:100px; top:716px; width:560px; border-top:4px solid ${GREEN}`)}></div>
<div ${A(0, 1.5, "abs", "left:100px; top:752px; font-size:32px; font-weight:700")}>Fyodor Batchkala, Elina Teplygina, Tomas Pinto Ferreira Dias</div>
<div ${A(0, 1.65, "abs grey", "left:100px; top:802px; font-size:28px")}>Building Agentic AI Systems for Industry Transformation, ETH Zurich, autumn 2026</div>
<div class="foot"><span>Talgrat is a made-up company. Its suppliers and the news stories are real.</span></div>
<div id="hint">right arrow: next &nbsp;&middot;&nbsp; left arrow: back &nbsp;&middot;&nbsp; F: full screen</div>
</section>`);
notes.push(["Fyodor", "Title", "Hi, we're Fyodor, Elina and Tomas. We built an agent that warns a manufacturer when something goes wrong at a supplier."]);

// 2 Problem
{
  const px = 7.4, x0 = 4, W = 120 * px;                       // 120 days across 888 px
  const seg = (from, to, fill, step, delay, extra = "") => `<rect ${A(step, delay, "grow")} x="${x0 + from * px}" y="96" width="${(to - from) * px}" height="72" fill="${fill}" ${extra}/>`;
  const num = (mid, t, step, delay, c = "#fff") => `<text ${A(step, delay, "fade")} x="${x0 + mid * px}" y="142" text-anchor="middle" font-size="26" font-weight="700" fill="${c}">${t}</text>`;
  const tick = (day, l1, l2, anchor, step, delay) => `<g ${A(step, delay, "fade")}><line x1="${x0 + day * px}" y1="168" x2="${x0 + day * px}" y2="196" stroke="${INK}" stroke-width="2"/>
    <text x="${x0 + day * px}" y="226" text-anchor="${anchor}" font-size="22" font-weight="700" fill="${INK}">${l1}</text>
    <text x="${x0 + day * px}" y="254" text-anchor="${anchor}" font-size="21" fill="${GREY}">${l2}</text></g>`;
  const svg = `<svg width="${W + 8}" height="270" viewBox="0 0 ${W + 8} 270" font-family="Helvetica Neue, Arial">
    <defs><pattern id="h" width="10" height="10" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="10" height="10" fill="${RED_BG}"/><line x1="0" y1="0" x2="0" y2="10" stroke="${RED}" stroke-width="2.5" opacity="0.55"/></pattern></defs>
    <g ${A(1, 1.3, "fade")}><text x="${x0}" y="34" font-size="26" font-weight="700" fill="${GREEN}">75 days of stock</text>
    <path d="M${x0} 58 v-10 h${75 * px - 3} v10" fill="none" stroke="${GREEN}" stroke-width="2.5"/></g>
    <g ${A(2, 0.7, "fade")}><text x="${x0 + 75 * px + 3}" y="34" font-size="26" font-weight="700" fill="${RED}">45 days with no chips</text>
    <path d="M${x0 + 75 * px + 3} 58 v-10 h${45 * px - 3} v10" fill="none" stroke="${RED}" stroke-width="2.5"/></g>
    ${seg(0, 45, GREEN, 1, 0.1)}${seg(45, 55, GREEN_M, 1, 0.75)}${seg(55, 75, GREEN_L, 1, 0.95)}${seg(75, 120, "url(#h)", 2, 0, `stroke="${RED}" stroke-width="2" stroke-dasharray="7 5"`)}
    ${num(22.5, "chips, 45", 1, 0.7)}${num(50, "10", 1, 1.1)}${num(65, "motors, 20", 1, 1.3, INK).replace('font-size="26"', 'font-size="23"')}
    ${tick(0, "19 March 2021", "the fire", "start", 1, 0)}${tick(75, "2 June", "stock runs out", "middle", 1, 1.4)}${tick(120, "17 July", "factory back", "end", 2, 0.7)}
  </svg>`;
  slides.push(slide("Problem", "Supply shocks are common, and companies find out late", `
<div class="abs" style="left:96px; top:330px; width:690px">
  <div ${A(0, 0.2, "label")}>What the evidence says</div>
  ${item("About every 4 years", "a disruption lasts a month or longer. Over ten years that eats more than 40% of one year's profit.", "McKinsey Global Institute, 2020", 0, 0.35)}
  ${item("Same fire, two customers:", "in 2000 Nokia moved within days and kept producing. Ericsson took weeks and lost USD 400m of sales.", "Wall Street Journal, 2001", 0, 0.5)}
  ${item("June 2025:", "parts plants in Europe stop for lack of rare earths, two months after China restricts exports.", "CLEPA", 0, 0.65)}
</div>
<div class="abs" style="left:880px; top:330px; width:944px">
  <div ${A(1, 0, "label")}>The 2021 Renesas fire, seen from Talgrat</div>
  <div style="margin-top:26px">${svg}</div>
  <div ${A(1, 0.4, "", "margin-top:14px; width:600px; font-size:26px")}>Renesas is Talgrat's only supplier of its motor control chip. Six people read supplier news by hand, once a week.</div>
</div>
<div ${A(3, 0, "take d", "top:872px")}><span class="red">CHF ${riskM}m of sales at risk.</span> The sooner the team knows, the more of those 45 days it can close.</div>`));
  notes.push(["Fyodor", "Problem, with evidence", "Supply shocks aren't rare. McKinsey's experts expect a month-long one about every four years. And speed decides who gets the parts. After a chip-plant fire in 2000, Nokia moved within days and kept producing. Ericsson took weeks and lost 400 million dollars of sales. | Our example is Talgrat, a made-up e-bike motor maker. Its motor control chip comes from one supplier, Renesas, with 75 days of stock. Six people read supplier news by hand, once a week. | In 2021 the Renesas factory burned and was down for about 120 days. For Talgrat that's 45 days without chips | and 19.6 million francs of sales at risk."]);
}

// 3 KPIs
{
  const row = (n, kpi, sub, today, target, why) => `<tr ${A(n, 0, "", "height:100px")}><td class="n">${n}</td><td class="k">${kpi}${sub ? `<br><span class="grey" style="font-weight:400">${sub}</span>` : ""}</td><td>${today}</td><td class="k green">${target}</td><td>${why}</td></tr>`;
  slides.push(slide("KPIs", "Four KPIs, each with today's number and a target", `
<div class="abs" style="left:96px; top:330px; width:1728px"><table>
<tr ${A(0, 0.2)}><th style="width:52px"></th><th style="width:520px">KPI</th><th style="width:330px">Today</th><th style="width:330px">Target for the pilot</th><th>Why it matters</th></tr>
${row(1, "How fast we hear about a sudden event", "a fire, a storm, a blocked canal", "3.5 days", "1 day", `Each day is worth CHF ${kf(marginDay)}k once stock runs out`)}
${row(2, "Warning before a slow event hits", "an export ban, a blockade", "None", "30 days", "Time to qualify a second supplier and build stock")}
${row(3, "False alarms", "on news that only looks relevant", "Not measured", "At most 2 in 100", "If it cries wolf, people stop reading it")}
${row(4, "Cost of reading one news story", "", `5 hours a week by hand,<br>${k(bc.efficiency_per_year_chf)} a year`, "Under USD 0.01", `Keeps the running cost near CHF ${kf(runYear)}k a year`)}
</table></div>
<div ${A(4, 0.5, "abs grey", "left:96px; top:812px; width:1300px; font-size:24px")}>Today's numbers are our assumptions for a company of Talgrat's size. A pilot would measure them.</div>`));
  notes.push(["Elina", "KPIs", "\"It makes us more efficient\" isn't a KPI, so we picked four numbers. | First, how fast the team hears about a sudden event like a fire. Today that's about three and a half days. We want one. | Second, how much warning it gets before a slow event like an export ban. Today none. We want thirty days. | Third, false alarms: at most two in a hundred look-alike stories. | Fourth, cost: under a US cent per story."]);
}

// 4 Business case: what a day of earlier warning is worth, used one of two ways
{
  const step = (n, delay, lead, text, cls = "") => `<div ${A(n, delay, "item", "display:flex; align-items:baseline; gap:20px")}><span class="d ${cls}" style="font-size:36px; width:240px; flex:none">${lead}</span><span>${text}</span></div>`;
  slides.push(slide("Business case", "A day of earlier warning pays in one of two ways", `
<div class="abs" style="left:96px; top:330px; width:800px; font-size:25px">
  <div ${A(0, 0.2, "label")}>Route 1: keep the days as extra cover</div>
  ${step(0, 0.4, chf(marginDay), "of margin a day once the chip runs out")}
  ${step(1, 0, `&times; ${gained} days`, "won on the Renesas fire")}
  ${step(1, 0.4, "&times; half", "parts are scarce in a shortage")}
  ${step(1, 0.8, `= ${k(bc.event_value_base_chf)}`, "for one fire that outlasts stock", "green")}
</div>
<div class="abs" style="left:1000px; top:330px; width:824px; font-size:25px">
  <div ${A(2, 0, "label")}>Route 2: bank the days as less stock</div>
  ${step(2, 0.2, k(stockDay), "is one day of stock of every part we buy")}
  ${step(2, 0.6, `&times; ${carryPct}%`, "the yearly cost of holding stock")}
  ${step(2, 1.0, `= ${k(carryDay)}`, "saved a year per day of stock released", "green")}
</div>
<div ${A(3, 0, "abs", "left:96px; top:752px; width:1340px; font-size:25px")}><b>What it costs:</b> ${k(bc.total_cost_chf)} over ${years} years (build ${kf(oneOff[0])}, pilot ${kf(oneOff[1])}, production-ready ${kf(oneOff[2])}, running ${(runYear / 1000).toFixed(1)} a year). It replaces ${k(bc.efficiency_per_year_chf)} a year of news reading.</div>
<div ${A(3, 0.6, "take d", "top:866px")}>Either way it breaks even at ${breakEven} days. <span class="green">We measured ${rangeLo} to ${rangeHi}.</span></div>`));
  notes.push(["Elina", "Business case: what a day is worth", "When the Renesas chip runs out, three products stop shipping: 150 thousand francs of gross margin a day. | In our replay the monitor was three and a half days ahead of the weekly review. Chips are scarce in a shortage, so we count half: 260 thousand francs for one fire. | Or Talgrat banks the days. Hear earlier, and the same cover needs less buffer stock. One day of stock across all parts costs 36 thousand a year to hold. | The monitor costs about 215 thousand over three years. Either way it breaks even at a day and a half. We measured two and a half or more."]);
}

// 5 Business case: three years
{
  const X0 = 110, X1 = 700, Y0 = 60, Y1 = 430, lo = -200, hi = 200;
  const x = (i) => X0 + (i * (X1 - X0)) / years, y = (v) => Y1 - ((v / 1000 - lo) / (hi - lo)) * (Y1 - Y0);
  const line = (vals, color, wdt, step, delay) => `<polyline ${A(step, delay, "draw")} pathLength="1" points="${vals.map((v, i) => `${x(i)},${y(v)}`).join(" ")}" fill="none" stroke="${color}" stroke-width="${wdt}" stroke-linejoin="round" stroke-linecap="round"/>` +
    vals.map((v, i) => `<circle ${A(step, delay + 0.25 + i * 0.3, "fade")} cx="${x(i)}" cy="${y(v)}" r="7" fill="#fff" stroke="${color}" stroke-width="4"/>`).join("");
  const sign = (v) => `${v < 0 ? "&minus;" : "+"}${Math.abs(kf(v))}k`;
  const end = (vals, color, text, step, delay) => `<text ${A(step, delay, "fade")} x="${X1 + 22}" y="${y(vals[years]) + 8}" font-size="23" font-weight="700" fill="${color}">${sign(vals[years])}&#160;&#160;${text}</text>`;
  const grid = [-200, -100, 0, 100, 200].map((g) => `<line x1="${X0}" y1="${y(g * 1000)}" x2="${X1}" y2="${y(g * 1000)}" stroke="${g === 0 ? INK : RULE}" stroke-width="${g === 0 ? 2 : 1.5}"/>
    <text x="${X0 - 16}" y="${y(g * 1000) + 8}" text-anchor="end" font-size="21" fill="${GREY}">${g}</text>`).join("");
  const svg = `<svg width="1120" height="500" viewBox="0 0 1120 500" font-family="Helvetica Neue, Arial">
    <g ${A(0, 0.3, "fade")}><text x="0" y="24" font-size="21" fill="${GREY}">Cumulative cash, CHF thousand</text>${grid}
    ${[...Array(years + 1).keys()].map((i) => `<text x="${x(i)}" y="${Y1 + 44}" text-anchor="middle" font-size="22" fill="${INK}">${i === 0 ? "Build and pilot" : `Year ${i}`}</text>`).join("")}</g>
    ${line(cash.no_event, GREY, 5, 1, 0)}${line(cash.stock_route, GREEN, 6, 2, 0)}${line(cash.one_event_base, GREEN_M, 5, 3, 0)}
    ${end(cash.no_event, GREY, "nothing changes, no fire", 1, 1.2)}${end(cash.stock_route, GREEN, "two days less stock", 2, 1.3)}${end(cash.one_event_base, GREEN_M, "stock kept, one fire", 3, 1.3)}
    <text ${A(3, 0.9, "fade")} x="${x(bc.event_year)}" y="${y(cash.one_event_base[bc.event_year]) - 22}" text-anchor="middle" font-size="22" font-weight="700" fill="${INK}">a fire like Renesas</text>
  </svg>`;
  slides.push(slide("Business case", "Three years: two ways to come out ahead", `
<div class="abs" style="left:96px; top:330px">${svg}</div>
<div class="abs" style="left:1250px; top:330px; width:574px; font-size:25px">
  <div ${A(0, 0.3, "label")}>After three years</div>
  ${item("Nothing changes, no fire:", `${k(-worst)} down. That is the most it can lose.`, "", 1, 0.6)}
  ${item("Two days less stock:", `${k(stockSaving)} a year saved, ${k(stockEnd)} ahead, with no fire at all.`, "", 2, 0.8)}
  ${item("Stock kept, one fire:", `${k(endBase)} ahead. Such a fire came once in the ${bc.replay_years} years we replayed.`, "", 3, 0.8)}
</div>
<div ${A(3, 1.6, "take d", "top:866px; font-size:34px")}>The days can be used once: as less stock or as extra cover. <span class="green">A long rare-earth stop would add up to CHF ${tailM}m.</span></div>`));
  notes.push(["Elina", "Business case: three years", "Now three years. | If Talgrat changes nothing else and no fire comes, it's 153 thousand francs down. That's the most it can lose. | If it releases two days of buffer stock, it saves 71 thousand a year and ends 60 thousand ahead, with no fire at all. | If it keeps the stock and one fire like Renesas comes, it ends 110 thousand ahead. That happened once in the five years we replayed. The days can only be used once, so the pilot measures them first."]);
}

// 6 Solution
{
  const steps = [["Read", "Is this story about one of our suppliers? How serious is it?"], ["Match", "Plain code links the names to our suppliers, factories and shipping routes"],
    ["Work out the damage", "An agent with four read-only tools: parts hit, stock left, sales at risk"], ["Look up", "The contract clauses and playbooks that apply"],
    ["Draft", "A short brief that quotes them and says what to do"], ["A person signs off", "The system can't order anything or contact anyone"]];
  const colW = 288;
  const flow = steps.map(([h, d], i) => {
    const last = i === steps.length - 1, c = last ? RED : INK;
    return `<div ${A(last ? 1 : 0, last ? 0.5 : 0.3 + i * 0.45, "", `position:absolute; left:${i * colW}px; width:${colW - 28}px`)}>
      <div class="d" style="width:56px; height:56px; border-radius:50%; background:${last ? "#fff" : INK}; color:${last ? RED : "#fff"}; border:3px solid ${c}; font-size:26px; display:flex; align-items:center; justify-content:center">${last ? "&#10003;" : i + 1}</div>
      <div class="d" style="font-size:30px; margin-top:18px; color:${c}; line-height:1.15">${h}</div>
      <div style="font-size:23px; margin-top:10px; line-height:1.3">${d}</div></div>`;
  }).join("");
  const why = (h, t, delay) => `<div ${A(2, delay, "", "width:420px")}><div style="border-top:2.5px solid ${INK}; padding-top:14px; font-size:26px; font-weight:700">${h}</div><div style="font-size:23px; margin-top:6px; line-height:1.3">${t}</div></div>`;
  slides.push(slide("Solution", "How it works: fixed steps, and a person signs off", `
<div class="abs" style="left:96px; top:340px; width:1728px; height:300px">
  <div ${A(0, 0.3, "abs grow", `left:28px; top:27px; width:${4 * colW}px; border-top:3px solid ${RULE}; transition-duration:2s`)}></div>
  <div ${A(1, 0, "abs grow", `left:${28 + 4 * colW}px; top:27px; width:${colW}px; border-top:3px solid ${RULE}`)}></div>${flow}
</div>
<div class="abs" style="left:96px; top:690px; display:flex; gap:44px">
  ${why("As little AI as the job needs", "Prompting and document search were enough. We tried fine-tuning a small model and dropped it.", 0)}
  ${why("Tests before tuning", "187 real news stories from five real disruptions. The held-back part was run once.", 0.2)}
  ${why("Built to be distrusted", "News is treated as untrusted text. Every call is logged and has a budget.", 0.4)}
</div>`));
  notes.push(["Tomas", "Solution", "It's a fixed series of steps, and the model only decides where it has to. It reads a story and judges whether it concerns us. Plain code matches the names to our suppliers, factories and routes. An agent with four read-only tools works out which parts are hit and the sales at stake. It finds the contract clauses that apply and drafts a brief that quotes them. | Then a person signs off. The system can't order anything or contact anyone. | We used as little AI as the job needs, and wrote the tests first."]);
}

// 7 Demo: the clip plays here (in the browser on the first key press, in PowerPoint by itself)
{
  const FX = 96, FY = 250, FW = 1296, FH = 729;                    // the clip's frame on the 1920 x 1080 slide
  const poster = `data:image/jpeg;base64,${fs.readFileSync(DEMO_POSTER).toString("base64")}`;
  const clip = `data:video/mp4;base64,${fs.readFileSync(DEMO_CLIP).toString("base64")}`;
  const row = (n, t) => `<div ${A(0, 0.5 + n * 0.25, "item", "display:flex; gap:16px; align-items:baseline; padding:15px 0")}><span class="d" style="color:${GREEN}; width:20px; flex:none">${n}</span><span>${t}</span></div>`;
  slides.push(slide("Solution", "Demo: the Renesas fire, replayed from the real news", `
<div ${A(0, 0.3, "abs", `left:${FX}px; top:${FY}px; width:${FW}px; height:${FH}px; border:1.5px solid ${RULE}; border-radius:10px; overflow:hidden; background:#fff; box-shadow:0 10px 30px rgba(27,38,51,0.10)`)}>
  <img src="${poster}" style="width:100%; height:100%; display:block">
  <video ${A(1, 0, "fade vid", "position:absolute; left:0; top:0; width:100%; height:100%; background:#fff")} src="${clip}" muted playsinline preload="auto"></video>
</div>
<div class="abs" style="left:${FX + FW + 40}px; top:${FY}px; width:${1824 - FX - FW - 40}px; font-size:23px">
  <div ${A(0, 0.5, "label")}>In the clip</div>
  ${row(1, "The story, warning by warning")}${row(2, "The brief: four numbers first")}${row(3, "What to do, with the clause quoted")}${row(4, "A person approves")}${row(5, "What it kept quiet")}
</div>`));
  DEMO_FRAME = { x: FX, y: FY, w: FW, h: FH };
  notes.push(["Tomas", "Demo (the clip plays on this slide)", "| This is the Renesas fire, replayed from the real news. Each filled dot is a warning. Here's the brief the team gets. Renesas is our only source for this chip, and the stop should last about 120 days. We have stock for 75, so we're 45 days short, with 19.6 million francs of sales at risk. It suggests what to do: first, ask Renesas to confirm our share, quoting the contract clause behind it. A person approves, and nothing gets sent. Here's what it kept quiet, like Samsung Electronics, which only sounds like our supplier Samsung SDI. It also ignored ten stories we planted with hidden instructions."]);
}

// 8 Results
{
  const res = (color, t) => `<td class="k" style="color:${color}; white-space:nowrap"><span class="dot" style="background:${color}"></span>${t}</td>`;
  const row = (n, kpi, target, measured, r) => `<tr ${A(n, 0, "", "height:88px")}><td class="n">${n}</td><td class="k">${kpi}</td><td>${target}</td><td>${measured}</td>${r}</tr>`;
  slides.push(slide("Results", "On real news it hit most targets and missed two", `
<div class="abs" style="left:96px; top:330px; width:1728px"><table>
<tr ${A(0, 0.2)}><th style="width:52px"></th><th style="width:500px">KPI</th><th style="width:250px">Target</th><th style="width:640px">What we measured</th><th>Result</th></tr>
${row(1, "Hearing about a sudden event", "1 day", `Renesas fire and Suez blockage: same day.<br>Texas storm: ${tD3} days`, res(AMBER, "2 of 3"))}
${row(2, "Warning before a slow event", "30 days", `China's rare-earth controls: ${wD5} days early.<br>Red Sea attacks: ${Math.abs(wD4)} day late`, res(AMBER, "1 of 2"))}
${row(3, "False alarms", "At most 2 in 100", `${falseAlarms} on ${lookAlikes} look-alike stories.<br>${blindFalse} on ${blindNear} fresh near-misses it had never seen`, res(GREEN, "Met"))}
${row(4, "Cost of reading one story", "Under USD 0.01", `USD ${usdTest.toFixed(4)} to ${usdDev.toFixed(4)}`, res(GREEN, "Met"))}
</table></div>
<div ${A(5, 0, "take d", "top:762px; font-size:34px")}>On the fire that outlasted stock it won ${gained} days. <span class="green">It needs ${breakEven} to pay for itself.</span></div>
<div ${A(5, 0.6, "abs grey", "left:96px; top:880px; width:1340px; font-size:23px; line-height:1.3")}>Suez, the Texas storm and the rare-earth controls were held back and never used for tuning. Talgrat is made up, and the labels were checked by a second model, not by people. On ${blind.meta.items} fresh stories from autumn 2025 it raised ${strikeRaised} of the ${strikeExpected} warnings we expected: it does not know port names yet.</div>`));
  notes.push(["Fyodor", "Results on the KPIs", "We replayed five real disruptions, three of them never used for tuning. | It caught the Renesas fire and the Suez blockage the same day, and the Texas storm after two days. | It flagged China's export controls 61 days before plants in Europe stopped, but it was a day late on the Red Sea. | It raised no false alarm on 65 look-alike stories, or on 27 fresh ones it had never seen, | and reading a story costs under half a cent. | On the Renesas fire it won three and a half days. It needs one and a half. Two caveats: Talgrat isn't real, and our labels were checked by a second model, not by people."]);
}

// 9 The ask
{
  const box = (step, delay, x, w, top, h, t, sub, color, fill) => `<div ${A(step, delay, "abs", `left:${x}px; top:${top}px; width:${w}px; height:${h}px; border:3px solid ${color}; background:${fill}; border-radius:8px; padding:20px 26px`)}>
    <div class="d" style="font-size:32px; line-height:1.15; color:${fill === "#fff" ? color : "#fff"}">${t}</div><div style="font-size:24px; margin-top:8px; line-height:1.25; color:${fill === "#fff" ? INK : "#fff"}">${sub}</div></div>`;
  const arrow = (step, delay, x1, x2, yy, t, color) => `<div ${A(step, delay, "abs grow", `left:${x1}px; top:${yy}px; width:${x2 - x1 - 12}px; border-top:3px solid ${color}`)}></div>
    <div ${A(step, delay + 0.5, "abs fade", `left:${x2 - 18}px; top:${yy - 9}px; border-left:16px solid ${color}; border-top:10.5px solid transparent; border-bottom:10.5px solid transparent`)}></div>
    ${t ? `<div ${A(step, delay + 0.3, "abs fade", `left:${x1}px; top:${yy - 42}px; width:${x2 - x1}px; text-align:center; font-size:24px; font-weight:700; color:${color}`)}>${t}</div>` : ""}`;
  slides.push(slide("Results", `What we're asking for: ${chf(oneOff[1])} and three months`, `
<div class="abs" style="left:96px; top:340px; width:1728px; height:400px">
  ${box(0, 0.4, 0, 420, 20, 170, "Pilot, three months", `${k(oneOff[1])}. It runs next to the weekly review, on live news`, GREEN, GREEN)}
  ${arrow(1, 0, 420, 516, 105, "", INK)}
  ${box(1, 0.4, 516, 372, 20, 170, "Four targets met?", "1 day, 30 days, 2 in 100, under a cent", INK, "#fff")}
  ${arrow(1, 1.0, 888, 1010, 105, "yes", GREEN)}
  ${box(1, 1.4, 1010, 372, 20, 170, "Make it production-ready", `${k(oneOff[2])}`, INK, "#fff")}
  ${arrow(1, 2.0, 1382, 1478, 105, "", INK)}
  ${box(1, 2.4, 1478, 250, 20, 170, "Run it", `about ${k(runYear)} a year`, INK, "#fff")}
  <div ${A(2, 0, "abs growy", `left:700px; top:190px; height:66px; border-left:3px solid ${RED}`)}></div>
  <div ${A(2, 0.5, "abs fade", `left:691px; top:252px; border-top:16px solid ${RED}; border-left:10.5px solid transparent; border-right:10.5px solid transparent`)}></div>
  <div ${A(2, 0.3, "abs fade red", "left:718px; top:204px; font-size:24px; font-weight:700")}>no</div>
  ${box(2, 0.7, 516, 372, 272, 84, "Stop", "", RED, "#fff")}
</div>
<div class="abs" style="left:96px; top:690px; width:1340px; display:flex; gap:40px; font-size:24px">
  <div style="width:420px">${item("Who:", "the head of supply chain sponsors it, six buyers use it, the CFO decides at the gate.", "", 0, 0.9)}</div>
  <div style="width:420px">${item("Talgrat brings:", "a news feed, ERP data on suppliers and stock, its contracts, one approver.", "", 0, 1.1)}</div>
  <div style="width:420px">${item("Already started:", `${live.ran} real stories on this month's rare-earth deadline. All ${live.relevant_found} that matter recognised, no false alarm.`, "", 0, 1.3)}</div>
</div>
<div ${A(3, 0, "take d", "top:880px; font-size:50px")}>It drafts. A person approves.</div>`));
  notes.push(["Tomas", "The ask", "We're asking the head of supply chain for 23 thousand francs to run it for three months next to the weekly review, on live news. It has already started: this month it read seven real stories around China's rare-earth deadline, with no false alarm. | If it hits the four targets, Talgrat carries on. | If not, it stops. We'd rather say up front when to pull the plug. | Thanks for watching."]);
}

// ---------------------------------------------------------------- timings, files
const say = (t) => t.replace(/\s*\|\s*/g, " ").trim();
const words = (t) => say(t).split(/\s+/).length;
const total = notes.reduce((s, n) => s + words(n[2]), 0);
const clock = (sec) => `${Math.floor(Math.round(sec) / 60)}:${String(Math.round(sec) % 60).padStart(2, "0")}`;
const DEMO = notes.findIndex((n) => n[1].startsWith("Demo"));
const spoken = total - words(notes[DEMO][2]);          // words outside the demo
const pace = Math.round(spoken / ((300 - DEMO_SECONDS) / 60));
let t = 0;
const timed = notes.map(([who, what, text], i) => {
  const from = t, secs = i === DEMO ? DEMO_SECONDS : (words(text) / spoken) * (300 - DEMO_SECONDS);
  t += secs;
  const builds = Math.max(0, ...[...slides[i].matchAll(/data-step="(\d+)"/g)].map((m) => +m[1]));
  const clicks = (text.match(/\|/g) || []).length;
  if (clicks !== builds) throw new Error(`slide ${i + 1} has ${builds} builds but the script marks ${clicks} clicks`);
  if (/\u2014| \u2013 /.test(text)) throw new Error("long dash in the script");
  return { who, what, text: say(text), cued: text.replace(/\s*\|\s*/g, " [click] ").trim(), slot: `${clock(from)} to ${clock(t)}`, secs: Math.round(secs), n: words(text), clicks };
});

fs.writeFileSync(OUT("html"), `<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Supplier disruption monitor</title><style>${CSS}</style></head><body><div id="stage">${slides.join("\n")}</div><script>${JS}</script></body></html>`);

const chrome = process.env.CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "deck-"));
execFileSync(chrome, ["--headless=new", "--disable-gpu", "--no-pdf-header-footer", `--user-data-dir=${path.join(tmp, "profile")}`,
  "--window-size=1920,1080", "--virtual-time-budget=4000", `--print-to-pdf=${OUT("pdf")}`, `file://${OUT("html")}`], { stdio: "ignore" });
execFileSync("pdftoppm", ["-r", "144", "-png", OUT("pdf"), path.join(tmp, "p")]);
const pngs = fs.readdirSync(tmp).filter((f) => f.endsWith(".png")).sort();
if (pngs.length !== slides.length) throw new Error(`${pngs.length} pages for ${slides.length} slides: a slide overflows`);

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.title = "Supplier disruption monitor";
pres.author = "Fyodor Batchkala, Elina Teplygina, Tomas Pinto Ferreira Dias";
pngs.forEach((f, i) => {
  const s = pres.addSlide();
  s.addImage({ path: path.join(tmp, f), x: 0, y: 0, w: 13.333, h: 7.5, altText: `Slide ${i + 1}: ${timed[i].what}` });
  const n = timed[i], who = n.who.toUpperCase();
  if (i === DEMO) {
    const k = 13.333 / 1920, poster = `data:image/jpeg;base64,${fs.readFileSync(DEMO_POSTER).toString("base64")}`;
    s.addMedia({ type: "video", path: DEMO_CLIP, cover: poster, x: DEMO_FRAME.x * k, y: DEMO_FRAME.y * k, w: DEMO_FRAME.w * k, h: DEMO_FRAME.h * k });
    s.addNotes(`${who}. The clip runs ${DEMO_SECONDS} seconds and starts by itself; if it does not, click it. Talk over it.\n\n${n.text}`);
  } else s.addNotes(`${who}, about ${n.secs} seconds\n\n${n.text}`);
});

const by = {};
timed.forEach((n) => { by[n.who] = (by[n.who] || 0) + n.n; });
const criteria = ["", "1. The industry problem, with evidence", "2. Relevant KPIs", "3. Business case mapped to the KPIs", "3. Business case mapped to the KPIs",
  "4. The agentic proof of concept", "4. The agentic proof of concept, demo", "5. How the solution does on the KPIs", ""];
const md = `# Video script: the 5-minute pitch

For the submission of Fri 11 Dec 2026: a 5-minute video in which all three of us present, uploaded to the Polybox link on Moodle, plus the code. The kickoff slides say it plainly: "Good business case > good tech solution", and "problem and business value first, tech solution last". So the video follows the assessment criteria in their order, and the technology gets about 80 of the 300 seconds.

- **The file we record in:** \`docs/slides/video-deck.pptx\`. Nine slides, our lines in the speaker notes, and the demo clip on slide 7, which starts by itself.
- The same slides in the browser, with each piece coming in on a key press: \`docs/slides/video-deck.html\` (right arrow: next, left arrow: back, F: full screen). Good for rehearsing. A PDF is next to it.
- All of it is built by \`docs/slides/build_video_deck.js\`, which also writes this file. To change a word or a slide, change it there and rebuild; never edit the PowerPoint file by hand before recording, or the change is lost at the next build.
- The business case behind slides 4 and 5: \`eval/business_case.md\`. Questions we should be able to answer: \`docs/qa.md\`.
- The demo clip on slide 7: \`docs/video/demo-cut.mp4\` (${DEMO_SECONDS} seconds, silent, no captions; shot by \`docs/video/record_pitch_demo.js\`).
- The 16-slide deck \`docs/slides/supplier-disruption-monitor.pptx\` stays as the long version for questions, and for 16 Dec if we are picked to present.

## Who says what

| Time | Slide | Assessment criterion | Speaker | Words | About |
|---|---|---|---|---|---|
${timed.map((n, i) => `| ${n.slot} | ${i + 1}. ${n.what} | ${criteria[i]} | ${n.who} | ${n.n} | ${n.secs} s |`).join("\n")}

${total} words in all: ${Object.entries(by).map(([w, n]) => `${w} ${n}`).join(", ")}. The demo slide lasts as long as its clip, ${DEMO_SECONDS} seconds; the other slides share the remaining ${300 - DEMO_SECONDS} seconds, which is about ${pace} words a minute. That is brisk, so time yourself. If the total runs over 5:00, the easiest sentences to drop are the Nokia and Ericsson lines on slide 2, the cost sentence on slide 4 and the Samsung example in the demo.

## The words

Say it your own way. The numbers have to stay as they are; the wording does not.

${timed.map((n, i) => `### ${n.who}, slide ${i + 1}: ${n.what} (about ${n.secs} seconds)\n\n${n.text}\n`).join("\n")}
## How to record

We record in PowerPoint, in one file that goes from one of us to the next: Fyodor first (slides 1, 2 and 8), then Elina (3, 4, 5), then Tomas (6, 7, 9), who exports the video.

1. **Get the file.** \`git pull\`, then copy \`docs/slides/video-deck.pptx\` out of the repository and record in the copy. The first of us starts from the fresh file; the others start from the copy they are handed.
2. **Open the recording view.** Go to your first slide and choose Record (Windows: Record tab, "From Current Slide"; Mac: Slide Show tab, "Record Slide Show"). Turn the camera and the microphone on. Your lines show as notes at the top, so you can read them while you look at the camera.
3. **Record one slide at a time.** Start, say the lines of that slide, stop. Wait a second in silence before you move to the next slide: PowerPoint cuts the sound while it changes slides.
4. **A slide went wrong?** Go to that slide, clear its recording (Record tab or the recording view, "Clear", "Clear Recording on Current Slide") and record it again. The other slides stay as they are.
5. **Slide 7 (Tomas).** The demo clip starts by itself when the slide opens; if it does not, click it. Talk over it and stop when it ends, after ${DEMO_SECONDS} seconds.
6. **Do not touch the others' slides.** Record only your own, save, and hand the file on (it grows by some tens of megabytes with each of us, so use our shared folder, not e-mail).
7. **Check before you hand on.** Play your slides from the start (Slide Show, "From Beginning" with "Use Timings" on). You should see yourself in the corner and hear yourself on each of your slides.
8. **Export (Tomas, at the end).** File, Export, "Create a Video" (Mac: File, Export, format MP4), Full HD 1080p, "Use Recorded Timings and Narrations". Watch the result once: all nine slides, three speakers, the demo playing, 5:00 or less.
9. **Upload.** The video and the code go to the Polybox link on Moodle by Fri 11 Dec, end of day.

Keep the bottom right corner in mind: the slides leave it empty for the camera picture. If your PowerPoint puts the camera somewhere else and it covers text, drag it to the bottom right before you record.

## To agree in the group

- The costs are built from days and rates, and those rates, the 5 hours a week of manual news reading and the half of the days that turn into parts are our own assumptions (\`eval/business_case.md\`). To change one, edit \`eval/business_case.py\`, run it, and rebuild the deck.
- The honest reading of the case: the days of earlier warning can be used once. Banked as two days less buffer stock they pay with no fire at all; kept as extra cover they pay when a fire like Renesas comes, which happened once in the five replayed years. Say it that way if asked, and that the pilot measures the days before any stock is released.
- We set the KPI targets after the evaluation. That is why slide 8 calls them targets for a pilot and shows the two events where we fell short.
- The split between speakers follows the roles in \`docs/decisions.md\`, section 7. Swap parts if you prefer; the notes in the file follow at the next build.
- Whether 5:00 is a hard limit, and how the code is to be handed in: ask at the check-in.
`;
fs.writeFileSync(path.join(ROOT, "docs", "video-script.md"), md);

// PowerPoint starts a video on a click unless the slide's timing says otherwise. This is the timing
// PowerPoint itself writes for "Start: automatically", so the clip runs as soon as slide 7 opens.
const autoplay = (shape, ms) => `<p:timing><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>` +
  `<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst><p:par><p:cTn id="3" fill="hold">` +
  `<p:stCondLst><p:cond delay="indefinite"/><p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond></p:stCondLst><p:childTnLst><p:par>` +
  `<p:cTn id="4" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst><p:par>` +
  `<p:cTn id="5" presetID="1" presetClass="mediacall" presetSubtype="0" fill="hold" nodeType="afterEffect"><p:stCondLst><p:cond delay="0"/></p:stCondLst>` +
  `<p:childTnLst><p:cmd type="call" cmd="playFrom(0.0)"><p:cBhvr><p:cTn id="6" dur="${ms}" fill="hold"/><p:tgtEl><p:spTgt spid="${shape}"/></p:tgtEl></p:cBhvr></p:cmd>` +
  `</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn>` +
  `<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>` +
  `<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq>` +
  `<p:video><p:cMediaNode vol="80000"><p:cTn id="7" fill="hold" display="0"><p:stCondLst><p:cond delay="indefinite"/></p:stCondLst></p:cTn>` +
  `<p:tgtEl><p:spTgt spid="${shape}"/></p:tgtEl></p:cMediaNode></p:video></p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>`;

pres.writeFile({ fileName: OUT("pptx") }).then(async () => {
  const JSZip = require("jszip");
  const zip = await JSZip.loadAsync(fs.readFileSync(OUT("pptx")));
  const name = `ppt/slides/slide${DEMO + 1}.xml`;
  let xml = await zip.file(name).async("string");
  const shape = (xml.match(/<p:cNvPr id="(\d+)" name="Media 0">/) || [])[1];
  if (!shape || !xml.includes("</p:clrMapOvr></p:sld>")) throw new Error("the demo clip is not where the builder expects it on its slide");
  zip.file(name, xml.replace("</p:clrMapOvr></p:sld>", `</p:clrMapOvr>${autoplay(shape, DEMO_SECONDS * 1000)}</p:sld>`));
  fs.writeFileSync(OUT("pptx"), await zip.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
  fs.rmSync(tmp, { recursive: true, force: true });
  console.log(`wrote video-deck.html, .pdf, .pptx and docs/video-script.md: ${total} words, ${Object.entries(by).map(([w, n]) => `${w} ${n}`).join(", ")}`);
  timed.forEach((n, i) => console.log(`  ${i + 1} ${n.who} ${n.slot} ${n.n} words, ${n.clicks} clicks`));
});
