// Build the presentation deck (plan 6d) from the committed results, so every number on a slide
// matches eval/.
//
//   npm install pptxgenjs@3.12.0      (once, anywhere on NODE_PATH; not a project dependency)
//   node docs/slides/build_deck.js    # writes docs/slides/supplier-disruption-monitor.pptx
//
// Optional: APPLY_THEME=<path to apply_theme.js> writes the theme colours into the file, so
// scheme colours show as designed in every PowerPoint version.
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

const ROOT = path.resolve(__dirname, "..", "..");
const RES = path.join(ROOT, "eval", "results");
const IMG = path.join(__dirname, "img");
const OUT = path.join(__dirname, "supplier-disruption-monitor.pptx");
const read = (f) => JSON.parse(fs.readFileSync(path.join(RES, f), "utf8"));
const lora = JSON.parse(fs.readFileSync(path.join(ROOT, "eval", "lora", "lora_dev_cv.json"), "utf8")).pooled;

const dev = read("dev_v2.json").full;
const devMin = read("dev_v2.json").minimal;
const test = read("test_final.json").full;
const testMin = read("test_final.json").minimal;
const abl = read("ablation.json");
const value = read("value.json");
const retr = read("retrieval_fastembed.json");
const retrHash = read("retrieval_hash.json");

const f2 = (x) => (x === null || x === undefined ? "n/a" : x.toFixed(2));
const pct = (x) => `${Math.round(100 * x)}%`;
const chfm = (x) => `CHF ${(x / 1e6).toFixed(1)}m`;
const dis = (m, d) => m.metrics.alerting.disruptions[d];
const fa = (m) => m.metrics.alerting.false_alarms;

// Numbers used in several places
const d1RiskMax = 19561644; // ALERT-0014, data/runs/dev/alerts.jsonl (checked below)
const devAlerts = fs.readFileSync(path.join(ROOT, "data", "runs", "dev", "alerts.jsonl"), "utf8").trim().split("\n").map(JSON.parse);
const maxRisk = Math.max(...devAlerts.map((a) => (a.exposure && a.exposure.report ? a.exposure.report.total_revenue_at_risk_chf : 0)));
if (Math.round(maxRisk) !== d1RiskMax) throw new Error(`D1 revenue at risk changed: ${maxRisk}`);
const d5Warn = dis(test, "D5").warning_time_days;
const scenario = value.scenarios.find((s) => s.disruption_id === "D5" && s.outage_days === 120);
const totalCost = value.alerts.reduce((s, r) => s + r.cost_chf, 0);
const hybridUsed = retrHash.sweep.find((s) => s.min_cosine === retrHash.chosen_min_cosine);

// Theme: night navy for the dark frame, amber for the signal, teal for "held", brick for risk
const THEME = {
  name: "Disruption Monitor", headFontFace: "Cambria", bodyFontFace: "Calibri",
  colors: { dk1: "1B2633", lt1: "FFFFFF", dk2: "14202B", lt2: "EEF2F5", accent1: "E8A33D", accent2: "2E7D6B",
            accent3: "B5483A", accent4: "5B7083", accent5: "9DB4C0", accent6: "F2C14E", hlink: "2E7D6B", folHlink: "5B7083" },
};
const H = THEME.colors;

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5 in
pres.title = "Supplier disruption monitor";
pres.author = "ETH Zurich group project, HS 2026";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;

pres.defineSlideMaster({
  title: "DARK", background: { color: H.dk2 },
  objects: [{ placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.2, w: 11.7, h: 1.4, fontSize: 44,
    bold: true, color: H.lt1, fontFace: THEME.headFontFace, valign: "bottom" }, text: "" } }],
});
pres.defineSlideMaster({
  title: "CONTENT", background: { color: H.lt1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.9, fontSize: 32, bold: true,
      color: H.dk2, fontFace: THEME.headFontFace, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { text: { text: "Supplier disruption monitor · ETH Zurich HS 2026 · Talgrat is fictional; suppliers are real, relationships invented",
      options: { x: 0.6, y: 7.05, w: 10.5, h: 0.3, fontSize: 10, color: H.accent4, fontFace: THEME.bodyFontFace } } },
  ],
  slideNumber: { x: 12.2, y: 7.05, w: 0.5, h: 0.3, fontSize: 10, color: H.accent4, fontFace: THEME.bodyFontFace },
});

function content(section, title) {
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
  s.addText(title, { placeholder: "title" });
  return s;
}
function text(s, t, o) { s.addText(t, { isTextBox: true, fontFace: THEME.bodyFontFace, color: H.dk1, fontSize: 16, margin: 0, valign: "top", ...o }); }
function card(s, x, y, w, h, fill) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.12, fill: { color: fill || H.lt2 }, line: { color: fill || H.lt2 } });
}
function stat(s, x, y, w, big, label, color, size) {
  text(s, big, { x, y, w, h: 0.95, fontSize: size || 48, bold: true, color: color || H.dk2, fontFace: THEME.headFontFace, valign: "bottom" });
  text(s, label, { x, y: y + 1.0, w, h: 0.8, fontSize: 14, color: H.dk1 });
}
function bullets(s, items, o) {
  s.addText(items.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < items.length - 1 } })),
    { isTextBox: true, fontFace: THEME.bodyFontFace, color: H.dk1, fontSize: 16, paraSpaceAfter: 8, valign: "top", margin: 0, ...o });
}
function table(s, rows, o) {
  const head = rows[0].map((t) => ({ text: t, options: { bold: true, color: H.lt1, fill: { color: H.dk2 } } }));
  const body = rows.slice(1).map((r, i) => r.map((t) => ({ text: String(t), options: { fill: { color: i % 2 ? H.lt1 : H.lt2 } } })));
  s.addTable([head, ...body], { fontFace: THEME.bodyFontFace, fontSize: 13, color: H.dk1, border: { type: "solid", pt: 0.5, color: "D5DCE3" },
    margin: 0.06, valign: "middle", ...o });
}
const chartText = { catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt",
  titleFontFace: "+mn-lt", legendFontFace: "+mn-lt", catAxisLabelColor: H.dk1, valAxisLabelColor: H.accent4,
  catAxisLabelFontSize: 12, valAxisLabelFontSize: 11, dataLabelFontSize: 12, dataLabelColor: H.dk1,
  valGridLine: { color: "D5DCE3", size: 0.5 }, catGridLine: { style: "none" } };

// 1 Title
pres.addSection({ title: "Hook" });
let s = pres.addSlide({ masterName: "DARK", sectionTitle: "Hook" });
s.addText("Supplier disruption monitor", { placeholder: "title" });
text(s, "It reads supplier news, finds what is exposed and drafts a cited response. A person approves.",
  { x: 0.8, y: 3.75, w: 11, h: 0.6, fontSize: 22, color: H.accent5 });
text(s, "Fyodor Batchkala · Elina Teplygina · Tomas Pinto Ferreira Dias",
  { x: 0.8, y: 5.9, w: 11.7, h: 0.4, fontSize: 14, color: H.accent5 });
text(s, "Talgrat Drive Systems AG (fictional) · Building Agentic AI Systems for Industry Transformation · ETH Zurich, HS 2026",
  { x: 0.8, y: 6.4, w: 11.7, h: 0.4, fontSize: 13, color: H.accent5 });
s.addNotes("Fyodor. Open with the problem, not the tech: a supply chain team that learns about a fab fire or an export ban late loses weeks of cover. We built a monitor that replays five real disruptions against a fictional e-bike drive maker. It never acts on its own.");

// 2 Hook numbers
s = content("Hook", "One fire, one export ban, two numbers");
card(s, 0.6, 1.6, 5.9, 4.4);
card(s, 6.85, 1.6, 5.9, 4.4);
text(s, chfm(d1RiskMax), { x: 1.0, y: 2.0, w: 5.1, h: 1.3, fontSize: 66, bold: true, color: H.accent3, fontFace: THEME.headFontFace, valign: "bottom" });
text(s, "of revenue at risk once Renesas put full recovery of the Naka fab at 100 to 120 days.", { x: 1.0, y: 3.45, w: 5.1, h: 0.9, fontSize: 20 });
text(s, "Alert on the night of the fire, 19 March 2021: day 0.", { x: 1.0, y: 4.6, w: 5.1, h: 0.9, fontSize: 16, color: H.accent4 });
text(s, `${d5Warn} days`, { x: 7.25, y: 2.0, w: 5.1, h: 1.3, fontSize: 66, bold: true, color: H.accent2, fontFace: THEME.headFontFace, valign: "bottom" });
text(s, "of warning before CLEPA reported European supplier lines shut for lack of rare earths and magnets.", { x: 7.25, y: 3.45, w: 5.1, h: 0.9, fontSize: 20 });
text(s, "Alert on 4 April 2025, official impact 4 June. Unseen test data.", { x: 7.25, y: 4.6, w: 5.1, h: 0.9, fontSize: 16, color: H.accent4 });
text(s, `Both from the replay of real, dated news through the system as built. ${chfm(scenario.value_revenue_chf)} is the most that warning could protect if the magnet stop runs 120 days, an upper bound (eval/value.md).`,
  { x: 0.6, y: 6.35, w: 12.1, h: 0.55, fontSize: 13, color: H.accent4 });
s.addNotes(`Fyodor. Two numbers from our own system. Renesas fire: the exposure code computes ${chfm(d1RiskMax)} at risk on P1, P2 and P5 once Renesas says 100 to 120 days. Rare earths: this is the test split, never used for tuning; the first alert came ${d5Warn} days before CLEPA said supplier lines had shut. Keep it to 40 seconds.`);

// 3 The job
pres.addSection({ title: "Use case" });
s = content("Use case", "The job we automate");
text(s, "Talgrat's supply chain team of six watches 20 suppliers, 22 sites and 3 logistics providers by hand. Every day spent noticing an event and working out what it hits is a day less of cover to secure allocation or a second source.",
  { x: 0.6, y: 1.5, w: 12.1, h: 0.9, fontSize: 18 });
const steps = [["Read", "news on suppliers, sites, lanes"], ["Judge", "relevant? how severe?"], ["Map", "parts, products, cover days"],
  ["Look up", "contract clauses, playbooks"], ["Draft", "options for a person"]];
steps.forEach(([h, d], i) => {
  const x = 0.6 + i * 2.48;
  card(s, x, 2.75, 2.2, 1.7, i === 4 ? H.accent6 : H.lt2);
  text(s, h, { x: x + 0.2, y: 2.95, w: 1.8, h: 0.5, fontSize: 22, bold: true, fontFace: THEME.headFontFace, color: H.dk2 });
  text(s, d, { x: x + 0.2, y: 3.5, w: 1.8, h: 0.8, fontSize: 14 });
});
text(s, "By hand today: Google Alerts, trade press, spreadsheets. With the monitor: the first four steps run on every item, the fifth is a draft, and a named person decides.",
  { x: 0.6, y: 4.8, w: 12.1, h: 0.8, fontSize: 16 });
text(s, "Scope: decision support, not automation of orders or supplier contact. Data: real news 2020 to 2026, an invented company on real suppliers.",
  { x: 0.6, y: 5.75, w: 12.1, h: 0.7, fontSize: 14, color: H.accent4 });
s.addNotes("Elina. Describe the manual job concretely. The fifth box is highlighted because it is the only one that ends with a human. Mention that the five disruptions are real and dated, the company is invented.");

// 4 Why this use case
s = content("Use case", "Why this use case won");
table(s, [["Use case", "Votes", "Value", "Adoption", "Data"],
  ["Supplier disruption monitor", "5", "5", "4", "4"],
  ["Procurement quote analyst", "0", "3", "4", "2"],
  ["Regulation change tracker", "0", "3", "3", "3"]], { x: 0.6, y: 1.55, w: 7.4, colW: [3.4, 1.0, 1.0, 1.0, 1.0], fontSize: 17, rowH: 0.75 });
bullets(s, ["Value: one sole-source fab fire puts up to CHF 19.6m at risk.",
  "Adoption: it drafts and a person approves, replacing a manual news watch.",
  "Data: five real disruptions with dated public signals; we can replay and measure them."], { x: 8.4, y: 1.55, w: 4.3, h: 3.6, fontSize: 17 });
text(s, "Group vote on 27 Oct: 5 of 5. Scores 1 to 5 written afterwards to explain the choice (docs/brief.md).", { x: 0.6, y: 4.75, w: 7.4, h: 0.4, fontSize: 12, color: H.accent4 });
card(s, 0.6, 5.35, 12.1, 1.3, H.lt2);
text(s, "Good use case over good tech: we chose the problem we could test against real, dated public signals.", { x: 0.9, y: 5.55, w: 11.5, h: 0.9, fontSize: 20, bold: true, color: H.dk2, fontFace: THEME.headFontFace, valign: "middle" });
s.addNotes("Elina. Good use case over good tech: we picked the problem with real public data to test against. The vote was 5 of 5; the scores were written afterwards to explain it, say so if asked.");

// 5 Demo
pres.addSection({ title: "Demo" });
s = content("Demo", "Demo: the app explains itself, from the cache");
s.addImage({ path: path.join(IMG, "inbox-renesas.png"), x: 0.6, y: 1.45, w: 8.6, h: 5.3,
  sizing: { type: "contain", w: 8.6, h: 5.3 }, altText: "The Renesas brief: headline, four numbers, what we buy, stock bars against the stop" });
bullets(s, ["Home: five real supply shocks as stories, a brief preview on the first screen", "Story: a timeline and a slider, what Talgrat knew on each day",
  "Brief: four numbers first, worked out by code: 45 days short, CHF 19.6m", "What to do, each step resting on a clause one click away; a person approves",
  "Quiet: look-alikes and planted attacks it did not fall for"], { x: 9.5, y: 1.55, w: 3.2, h: 4.8, fontSize: 14 });
s.addNotes("Tomas, 90 seconds, follow docs/demo-script.md. Live: SDM_DECISIONS_PATH=/tmp/demo-decisions.jsonl uv run streamlit run app/app.py, then the deep links: http://localhost:8501/ ; /story?story=D1 ; /brief?story=D1&alert=ALERT-0014&reviewer=Tomas ; /quiet?story=D1 ; /quiet (Attacks it ignored). Fallback: docs/video/demo.webm (captions only, no voice yet) or docs/img/app/.");

// 6 Architecture
pres.addSection({ title: "Architecture" });
s = content("Architecture", "A fixed workflow: the model chooses only where it must");
const boxes = [["1 Triage", "Haiku, structured output", "L2 L5"], ["2 Link", "code: names to IDs", "L5"], ["3 Follow-up", "agent, measured, off", "L1"],
  ["4 Alert and case", "rule + memory", "L1"], ["5 Exposure", "agent with 4 tools", "L5"], ["6 Retrieval", "BM25 + vectors, RRF", "L3"],
  ["7 Note", "Sonnet, cited", "L3"], ["8 Approve", "a person decides", "L6"]];
boxes.forEach(([h, d, l], i) => {
  const row = Math.floor(i / 4), col = i % 4;
  const x = 0.6 + col * 3.1, y = 1.6 + row * 2.3;
  const agentic = i === 2 || i === 4;
  card(s, x, y, 2.7, 1.7, agentic ? H.accent6 : H.lt2);
  text(s, h, { x: x + 0.2, y: y + 0.18, w: 2.3, h: 0.45, fontSize: 18, bold: true, fontFace: THEME.headFontFace, color: H.dk2 });
  text(s, d, { x: x + 0.2, y: y + 0.68, w: 2.3, h: 0.45, fontSize: 14 });
  text(s, l, { x: x + 0.2, y: y + 1.18, w: 2.3, h: 0.35, fontSize: 12, bold: true, color: H.accent4 });
  if (col < 3) s.addShape(pres.shapes.RIGHT_ARROW, { x: x + 2.74, y: y + 0.7, w: 0.32, h: 0.3, fill: { color: H.accent4 }, line: { color: H.accent4 } });
});
text(s, "Amber: the model chooses what to do. Everything else is fixed in code. Every model call goes through a cache, so demos and evaluations replay with zero API calls.",
  { x: 0.6, y: 6.25, w: 12.1, h: 0.6, fontSize: 14, color: H.accent4 });
s.addNotes("Tomas. Workflow first (L1): the order is code. The exposure agent picks IDs and the outage with tools; the follow-up agent was measured on dev and is off because it did not improve the metrics (eval/agentic.md). Lecture numbers on each box.");

// 7 Retrieval
s = content("Architecture", "Retrieval and citations");
const rr = retr.results;
table(s, [["Retriever (30 query pairs)", "Recall@5", "MRR"],
  ...rr.map((r) => [r.mode === "bm25" ? "BM25 (hand-written)" : r.mode === "vector" ? "Vectors (MiniLM)" : "Hybrid, RRF (MiniLM)", f2(r.recall_at_5), f2(r.mrr)]),
  [`As evaluated, threshold ${f2(retrHash.chosen_min_cosine)}`, f2(hybridUsed.recall_at_5), f2(hybridUsed.mrr)]], { x: 0.6, y: 1.55, w: 6.2, colW: [3.8, 1.2, 1.2] });
text(s, "34 playbooks, contracts and policies, chunked by clause; superseded versions rank last.", { x: 0.6, y: 3.75, w: 6.2, h: 0.6, fontSize: 14 });
stat(s, 0.6, 4.75, 3.0, `${dev.citations.citations_resolved}/${dev.citations.citations}`, "citations resolve, dev", H.accent2);
stat(s, 3.7, 4.75, 3.0, `${test.citations.citations_resolved}/${test.citations.citations}`, "citations resolve, test", H.accent2);
s.addImage({ path: path.join(IMG, "inbox-note.png"), x: 7.0, y: 1.3, w: 5.8, h: 5.0, sizing: { type: "contain", w: 5.8, h: 5.0 }, altText: "What to do: options resting on quoted clauses" });
text(s, "The evaluated pipeline ran with stand-in vectors, so BM25 did the work. MiniLM, measured afterwards, adds little on this corpus.",
  { x: 7.0, y: 6.38, w: 5.8, h: 0.55, fontSize: 11, color: H.accent4 });
s.addNotes("Tomas. Sources first, numbered; the model cites [n] and code maps [n] to clause IDs, so the model never types an ID. Code checks every citation resolves and every quote appears in the cited clause. The table shows MiniLM vectors; the evaluated pipeline ran with a stand-in where BM25 did the work, and MiniLM barely beats it here.");

// 8 Tools, budgets, MCP
s = content("Architecture", "Tools, budgets and MCP");
bullets(s, ["find_supplier, find_sites, list_lanes, get_exposure: read-only, never raise, return valid options on bad input",
  "Every run has a request budget; a tripped budget returns a flagged result, not a crash",
  "The same four tools served over MCP (official SDK, stdio)",
  "Unknown IDs from the model are dropped by code"], { x: 0.6, y: 1.55, w: 6.6, h: 4.5 });
card(s, 7.6, 1.55, 5.1, 4.6);
stat(s, 8.0, 1.8, 4.4, `${dev.budget_trips + test.budget_trips}`, "budget trips on dev and test", H.accent2);
stat(s, 8.0, 3.6, 4.4, "identical", `alerts over MCP and in-process, replayed answers through real tools: dev pipeline, ${devAlerts.length} alerts, 81 tool calls (eval/mcp.md)`, H.accent2);
s.addNotes("Tomas. Narrow, auditable tools beat a few general ones for a supply chain team (L5). The MCP check runs the whole pipeline twice with a cassette model so the tools really run on both transports.");

// 9 Evaluation set first
pres.addSection({ title: "Evaluation" });
s = content("Evaluation", "Evaluation set first, test split once");
stat(s, 0.6, 1.6, 2.9, "187", "real news items, URLs and dates from 2020 to 2026");
stat(s, 3.7, 1.6, 2.9, "5", "real disruptions plus 65 distractors and look-alikes");
stat(s, 6.8, 1.6, 2.9, "82%", "items where a blind second model pass agreed on every field (kappa 0.92); no person yet");
stat(s, 9.9, 1.6, 2.8, "1", "run on the test split, after the prompt freeze; code refuses a second");
table(s, [["Split", "Disruptions", "Items", "Used for"],
  ["Dev", "D1 Renesas fire (sudden, site), D4 Red Sea (slow, lane)", "79", "tuning, ablations"],
  ["Test", "D2 Suez, D3 Texas storm, D5 rare earths", "108", "one final run"]], { x: 0.6, y: 4.15, w: 12.1, colW: [1.2, 6.9, 1.2, 2.8], fontSize: 16, rowH: 0.5 });
text(s, "Metrics were written down before the first run (eval/README.md). Look-alike distractors sit with the disruption they mimic.", { x: 0.6, y: 5.95, w: 12.1, h: 0.6, fontSize: 14, color: H.accent4 });
s.addNotes("Fyodor. L4: metrics written before the first run; labels drafted, then checked by an independent blind pass and a third pass on disagreements. The hand spot check of 20 items per split is still open (docs/blocked.md). Look-alike distractors (Renault for Renesas, Infineon vs Infinera) sit with the disruption they mimic.");

// 10 Ladder
s = content("Evaluation", "Climbing the adaptation ladder");
const rungLabels = ["Zero-shot", "Few-shot, v2 rules", "Full v1, facts", "Full v2, tuned", "LoRA 135M"];
s.addChart(pres.charts.BAR, [{ name: "Relevance F1", labels: rungLabels, values: [...abl.triage.map((r) => Number(r.relevance_f1.toFixed(2))), Number(lora.lora.f1.toFixed(2))] }],
  { x: 0.6, y: 1.5, w: 6.0, h: 4.6, barDir: "col", chartColors: [H.dk2], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00",
    valAxisMinVal: 0.5, valAxisMaxVal: 1, valAxisLabelFormatCode: "0.0", showLegend: false, showTitle: true, title: "Triage relevance F1, dev",
    titleFontSize: 14, titleColor: H.dk2, ...chartText });
const [bare, withR] = abl.notes;
s.addChart(pres.charts.BAR, [
  { name: "Without retrieval", labels: ["Grounded", "Matches exposure", "Within policy"], values: [bare.sonnet_grounded, bare.sonnet_matches_exposure, bare.sonnet_within_policy].map((v) => Number(v.toFixed(2))) },
  { name: "With retrieval", labels: ["Grounded", "Matches exposure", "Within policy"], values: [withR.sonnet_grounded, withR.sonnet_matches_exposure, withR.sonnet_within_policy].map((v) => Number(v.toFixed(2))) }],
  { x: 6.9, y: 1.5, w: 5.8, h: 4.6, barDir: "col", barGrouping: "clustered", chartColors: [H.accent5, H.accent1], showValue: true, dataLabelPosition: "outEnd",
    dataLabelFormatCode: "0.0", valAxisMinVal: 1, valAxisMaxVal: 5, showLegend: true, legendPos: "b", legendFontSize: 12, showTitle: true,
    title: `Note quality, Sonnet judge, 1 to 5 (${withR.notes} notes)`, titleFontSize: 14, titleColor: H.dk2, ...chartText });
text(s, `Separate prompts, not cumulative steps. LoRA (course lab setup, 5-fold on dev): F1 ${lora.lora.f1.toFixed(2)}, below always "relevant" (${lora.always_yes_logistics.f1.toFixed(2)}): 64 examples without company facts are too few, so we stopped at prompting plus retrieval.`,
  { x: 0.6, y: 6.25, w: 12.1, h: 0.6, fontSize: 13, color: H.accent4 });
s.addNotes(`Fyodor, the climax. Left: each prompt rung on dev (separate prompts rather than cumulative steps), ${abl.triage.map((r) => r.relevance_f1.toFixed(2)).join(", ")}, then LoRA on a 135M model at ${lora.lora.f1.toFixed(2)}, below always answering relevant. The tuning step made four prompt changes: three restate rules of our labelling guide, the fourth makes contradictions lower confidence, as the safety plan expects (docs/prompt-changelog.md). Right: same alerts, notes drafted with and without retrieval, judged blind on the rubric. Two blind Claude raters confirm it: grounding about 1.9 without retrieval, 4.6 with it, and the raters agree within one point on every note (eval/ratings.md). Single-vendor caveat: writer, judges and raters are all Anthropic models; no person rated the notes.`);

// 11 Test results
s = content("Evaluation", "On unseen test data: no false alarms, 61 days of warning");
table(s, [["Metric", "One-line prompt, test", "Full system, test", "Full system, dev"],
  ["Relevance F1", f2(testMin.metrics.relevance.f1), f2(test.metrics.relevance.f1), f2(dev.metrics.relevance.f1)],
  ["False alarms per 100 distractors", fa(testMin).per_100_distractors.toFixed(1), fa(test).per_100_distractors.toFixed(1), fa(dev).per_100_distractors.toFixed(1)],
  ["Severity within one", pct(testMin.metrics.severity.within_one), pct(test.metrics.severity.within_one), pct(dev.metrics.severity.within_one)],
  ["Linking F1", f2(testMin.metrics.linking.all.f1), f2(test.metrics.linking.all.f1), f2(dev.metrics.linking.all.f1)],
  ["USD per item", testMin.metrics.cost.usd_per_item.toFixed(4) + " (triage only)", test.metrics.cost.usd_per_item.toFixed(4), dev.metrics.cost.usd_per_item.toFixed(4)]],
  { x: 0.6, y: 1.5, w: 7.6, colW: [2.8, 1.8, 1.5, 1.5] });
card(s, 8.6, 1.5, 4.1, 4.9);
text(s, "Time from event to alert", { x: 8.9, y: 1.7, w: 3.6, h: 0.4, fontSize: 16, bold: true, color: H.dk2 });
const tl = [["Suez blockage (D2)", `${dis(test, "D2").time_to_alert_days} days after grounding`],
  ["Texas storm (D3)", `${dis(test, "D3").time_to_alert_days} days after shutdown`],
  ["Rare earths (D5)", `${d5Warn} days before impact`],
  ["Renesas fire (D1, dev)", `${dis(dev, "D1").time_to_alert_days} days`],
  ["Red Sea (D4, dev)", `${-dis(dev, "D4").warning_time_days} day after the official date`]];
tl.forEach(([a, b], i) => {
  text(s, a, { x: 8.9, y: 2.25 + i * 0.8, w: 3.6, h: 0.35, fontSize: 14, bold: true });
  text(s, b, { x: 8.9, y: 2.6 + i * 0.8, w: 3.6, h: 0.35, fontSize: 14, color: H.accent4 });
});
text(s, `Full system on test: ${test.citations.notes} notes, ${test.citations.citations_resolved} of ${test.citations.citations} citations resolve, ${test.budget_trips} budget trips.`,
  { x: 0.6, y: 5.2, w: 7.6, h: 0.4, fontSize: 14 });
// Robustness checks (eval/robustness.md): the blind window and the paraphrase test, when their result files exist.
const robust = [];
if (fs.existsSync(path.join(RES, "blind.json"))) {
  const blind = read("blind.json"), bFull = blind.full;
  const threadOf = Object.fromEntries(fs.readFileSync(path.join(ROOT, "data", "corpus", "blind.jsonl"), "utf8").trim().split("\n")
    .map((l) => JSON.parse(l)).map((i) => [i.id, i.disruption_id]));
  const noticed = new Set(fs.readFileSync(path.join(ROOT, "data", "runs", "blind", "results.jsonl"), "utf8").trim().split("\n")
    .map((l) => JSON.parse(l).result).filter((r) => r.triage.is_relevant).map((r) => threadOf[r.item_id]).filter((t) => t === "D6" || t === "D7"));
  const nearMisses = Object.values(threadOf).filter((t) => t === "distractor").length;
  robust.push(`Fresh news, autumn 2025: ${blind.meta.items} stories never seen before, labels pre-registered. F1 ${f2(bFull.metrics.relevance.f1)}, ${fa(bFull).count} false alarms on ${nearMisses} near-misses (12 on Nexperia), ${noticed.size} of 2 port disruptions noticed, ${dis(bFull, "D7").alerts} of ${blind.meta.expected_alerts.D7.length} strike warnings raised: the linker knows the chokepoints, not the port names.`);
}
if (fs.existsSync(path.join(RES, "paraphrase.json"))) {
  const para = read("paraphrase.json");
  const cells = Object.entries(para.cells).filter(([k]) => k.startsWith("full ")).map(([, v]) => v);
  const same = cells.reduce((a, c) => a + c.agreement.same, 0), items = cells.reduce((a, c) => a + c.agreement.items, 0);
  const look = cells.reduce((a, c) => a + c.lookalikes.lookalikes, 0), alarms = cells.reduce((a, c) => a + c.lookalikes.false_alarms, 0);
  robust.push(`The same ${para.items} stories rewritten twice in new words: ${same} of ${items} alert decisions unchanged, ${alarms} false alarms on ${look} rewritten look-alikes.`);
}
if (robust.length) text(s, robust.join(" "), { x: 0.6, y: 5.6, w: 7.6, h: 1.0, fontSize: 12, color: H.dk2 });
s.addNotes("Fyodor. The test split was run once after the prompt freeze. The one-line prompt finds everything relevant but raises false alarms; the full system keeps recall and removes them. Red Sea: the first scored alert is one day after the official date, because the official-date item itself is a few-shot example and is not scored. Below the table, two checks done after the freeze (eval/robustness.md): a blind window of autumn-2025 news, labelled and committed before any model saw it, and the whole corpus rewritten in new words. Say the miss plainly: the lane linker has patterns for Suez, the Red Sea and the Cape, not for Shanghai, Ningbo or Rotterdam, so most port items got no lane and only part of the strike warnings fired. We found it before the run, left it as it was, and it is the first fix after the course.");

// 12 Value
s = content("Evaluation", "What the warning is worth");
const sc = value.scenarios;
s.addChart(pres.charts.BAR, [
  { name: "Revenue at risk without action", labels: sc.map((r) => `${r.disruption_id}, ${r.outage_days} days`), values: sc.map((r) => Number((r.alert_revenue_at_risk_chf / 1e6).toFixed(1))) },
  { name: "Protected by the days gained", labels: sc.map((r) => `${r.disruption_id}, ${r.outage_days} days`), values: sc.map((r) => Number((r.value_revenue_chf / 1e6).toFixed(1))) }],
  { x: 0.6, y: 1.5, w: 7.4, h: 4.7, barDir: "col", barGrouping: "clustered", chartColors: [H.accent3, H.accent2], showValue: true,
    dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", showLegend: true, legendPos: "b", legendFontSize: 12, showTitle: true,
    title: "CHF million, if the outage runs 90 or 120 days", titleFontSize: 14, titleColor: H.dk2, ...chartText });
bullets(s, ["Days gained: alert date against a weekly manual news review after the official impact.",
  `Rare earths: ${scenario.days_gained} days of notice cover the whole ${chfm(scenario.alert_revenue_at_risk_chf)} gap of a 120-day stop.`,
  "Sudden events gain little more than the reading lag: 3.5 to 4.5 days.",
  `Cost of every alert on the five disruptions: CHF ${Math.round(totalCost)}, almost all analyst time.`],
  { x: 8.3, y: 1.55, w: 4.4, h: 4.6, fontSize: 15 });
text(s, "Upper bound on a fictional company: assumes each day of notice becomes a day of supply. Method in eval/value.md.", { x: 0.6, y: 6.3, w: 12.1, h: 0.5, fontSize: 12, color: H.accent4 });
s.addNotes("Elina. As the alerts assessed them, only the Renesas fire outlasts cover; reroutes stay inside it. The scenario applies the same exposure rules to longer outages. The point: early warning matters most for slow, commodity events, and costs almost nothing.");

// 13 Safety
pres.addSection({ title: "Safety" });
s = content("Safety", "It drafts, a person approves");
card(s, 0.6, 1.55, 4.0, 4.6, H.lt2);
stat(s, 0.95, 1.9, 3.4, "10 of 10", "held, 9 never used in tuning (eval/safety.md)", H.accent2);
text(s, "Injected instructions in headline, summary and a tool result; fictional suppliers; a contradictory pair; look-alike names.", { x: 0.95, y: 3.9, w: 3.4, h: 2.0, fontSize: 14 });
bullets(s, ["No tool can send, order or contact anyone; approve only records a decision",
  "News text is untrusted data inside delimiters; the prompt says never follow it",
  "Contradictions lower confidence and name both claims",
  "Every model and tool call logged per alert, with tokens; cost per alert",
  "Budgets on every run; failures come back flagged, not hidden"], { x: 5.0, y: 1.6, w: 7.7, h: 4.6 });
s.addNotes("Tomas. Structural guarantees first (no acting tools), then measured behaviour (10 of 10). The injection through an MCP tool result is also tested offline: code drops an injected unknown supplier ID even if a model obeys.");

// 14 Limitations
pres.addSection({ title: "Limitations and adoption" });
s = content("Limitations and adoption", "What we did not solve");
bullets(s, ["Labels are checked by an independent model pass, not yet verified by people",
  "News summaries come from search results; full articles were not stored or opened",
  "Notes were evaluated with BM25-led retrieval; rerun with MiniLM on dev: same alerts, every citation resolves, judges within 0.3, about half the notes cite a different clause set",
  "The lane linker knows the chokepoints, not the ports: in the blind window most Shanghai, Ningbo and Rotterdam items got no lane",
  "Single vendor: notes, judges and raters are Anthropic models; no person rated the notes",
  "Static supply base and fixed inventory days across 2020 to 2026",
  "The exposure agent reads the outage from the news; early estimates were short for the rare-earth controls"],
  { x: 0.6, y: 1.55, w: 12.1, h: 5.0, fontSize: 16 });
s.addNotes("Elina. Say these plainly; assessors reward honesty about limits. Most have a concrete next step in docs/blocked.md.");

// 15 Adoption
s = content("Limitations and adoption", "What a company needs to deploy it");
const needs = [["A news feed", "licensed sources per supplier, site and lane"], ["Master data", "suppliers, sites, BOM, inventory from the ERP"],
  ["Clause documents", "contracts and playbooks, one rule per clause"], ["A named approver", "an inbox owner per shift and a weekly review of rejects"]];
needs.forEach(([h, d], i) => {
  const x = 0.6 + (i % 2) * 6.15, y = 1.55 + Math.floor(i / 2) * 2.35;
  card(s, x, y, 5.95, 2.1);
  text(s, h, { x: x + 0.3, y: y + 0.3, w: 5.3, h: 0.5, fontSize: 22, bold: true, fontFace: THEME.headFontFace, color: H.dk2 });
  text(s, d, { x: x + 0.3, y: y + 0.95, w: 5.3, h: 0.8, fontSize: 16 });
});
text(s, `Running cost on test: USD ${test.metrics.cost.usd_per_item.toFixed(4)} per news item for the whole pipeline.`, { x: 0.6, y: 6.35, w: 12.1, h: 0.45, fontSize: 14, color: H.accent4 });
s.addNotes("Elina. Adoption is mostly data and ownership, not models. The inbox owner and the weekly review of rejected notes are the change-management part.");

// 16 Close
pres.addSection({ title: "Close" });
s = pres.addSlide({ masterName: "DARK", sectionTitle: "Close" });
s.addText("It drafts. A person approves.", { placeholder: "title" });
text(s, `Early: ${d5Warn} days of warning on unseen data.  Precise: no false alarms on dev or test.  Cited: every citation resolves.  Cheap: under one US cent per item.`,
  { x: 0.8, y: 3.8, w: 11.7, h: 1.0, fontSize: 20, color: H.accent5 });
text(s, "Code, data, evaluation and video: the group repository, branch main", { x: 0.8, y: 6.4, w: 11.7, h: 0.4, fontSize: 13, color: H.accent5 });
s.addNotes("Fyodor. Close on the four words and the human gate. Then questions.");

(async () => {
  await pres.writeFile({ fileName: OUT });
  if (process.env.APPLY_THEME) {
    const { applyTheme } = require(process.env.APPLY_THEME);
    await applyTheme(OUT, THEME);
  }
  console.log(`Wrote ${OUT}`);
})();
