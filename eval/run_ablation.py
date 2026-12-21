"""Ablation (plan 4d) and LLM judge (plan 4c) on dev, from the cache where possible.

    uv run python eval/run_ablation.py --cache record   # calls models on misses
    uv run python eval/run_ablation.py --cache replay   # zero API calls

Triage rungs: zero-shot (minimal), full prompt with few-shot but no company facts (fewshot),
full prompt plus company facts before tuning (full_v1) and after (full); scored on relevance F1,
severity within one, linking F1.
Note rungs, on the alerts of the full-prompt run: Sonnet without retrieval and Sonnet with
hybrid retrieval; scored on citation validity and on the judge rubric (Sonnet and Haiku).
Writes eval/ablation.md, eval/rubric.md and eval/ratings_template.csv.
"""
import argparse
import csv
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from eval.check_citations import check_alerts, clause_texts  # noqa: E402
from eval.judge import CRITERIA, JUDGE_MODELS, exact_agreement, judge, within_one  # noqa: E402
from eval.metrics import Row, linking, relevance, severity_scores  # noqa: E402
from sdm.agent import Assessment  # noqa: E402
from sdm.cache import CacheMode, ModelCache, use_cache  # noqa: E402
from sdm.company import default_company  # noqa: E402
from sdm.corpus import load_corpus, split_items  # noqa: E402
from sdm.mitigation import _exposure_text, draft_note, note_dict  # noqa: E402
from sdm.replay import replay  # noqa: E402
from sdm.retrieval import Chunk, Hit, format_sources  # noqa: E402
from sdm.triage import FEW_SHOT_URLS, Triage, TriageLinks, link_triage, triage  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RUN_DIR = ROOT / "data" / "runs" / "dev"
TRIAGE_RUNGS = (("zero-shot (minimal)", "minimal"), ("few-shot, no company facts (prompt v2)", "fewshot"),
                ("few-shot plus company facts, prompt v1", "full_v1"),
                ("few-shot plus company facts, prompt v2 tuned on dev (full)", "full"))
RATED_NOTES = 20  # plan 4c: notes rated by two raters


def spread(ids: list[str], n: int = RATED_NOTES) -> list[str]:
    """n IDs spread evenly over the list (all of them if there are fewer), so the rated notes
    cover both disruptions, not only the first alerts by date."""
    if len(ids) <= n:
        return list(ids)
    return [ids[round(i * (len(ids) - 1) / (n - 1))] for i in range(n)]


def triage_table(items, cache) -> list[dict]:
    company = default_company()
    out = []
    for label, prompt in TRIAGE_RUNGS:
        records = replay(items, lambda it, s, p=prompt: triage(it, p), cache)
        by_id = {i.id: i for i in items}
        rows, tokens = [], 0
        for rec in records:
            item = by_id[rec.item_id]
            t = Triage.model_validate(rec.output)
            rows.append(Row(item_id=item.id, date=item.date, gold=item.labels, triage=t, links=link_triage(t, company)))
            tokens += rec.usage.input_tokens + rec.usage.output_tokens
        out.append({"rung": label, "prompt": prompt, "relevance_f1": relevance(rows)["f1"],
                    "severity_within_one": severity_scores(rows)["within_one"], "linking_f1": linking(rows)["all"]["f1"],
                    "tokens_per_item": tokens / len(rows)})
    return out


def hits_from_sources(sources: list[dict]) -> list[Hit]:
    """Rebuild the retrieved hits of an alert from its stored sources."""
    hits = []
    for s in sources:
        chunk = Chunk(chunk_id=s["clause_id"], clause_id=s["clause_id"].split(":")[-1], doc_id=s["doc_id"],
                      doc_type=s["doc_type"], supplier_id=None, part_family=None, effective_date="2020-07-01",
                      superseded=s["superseded"], title=s["doc_id"], heading=s["heading"], text=s["text"],
                      source_file="")
        hits.append(Hit(chunk=chunk, rank=s["n"], vector_score=0, bm25_score=0))
    return hits


def note_rungs(cache, items_by_id) -> tuple[list[dict], dict]:
    results = [json.loads(line)["result"] for line in (RUN_DIR / "results.jsonl").read_text().splitlines()]
    alerts = {json.loads(line)["alert_id"]: json.loads(line) for line in (RUN_DIR / "alerts.jsonl").read_text().splitlines()}
    with_retrieval, without = [], []
    judged = {("with", n): [] for n in JUDGE_MODELS} | {("without", n): [] for n in JUDGE_MODELS}
    with use_cache(cache):
        for res in results:
            if not res["alert"]:
                continue
            alert = alerts[res["alert_id"]]
            item = items_by_id[res["item_id"]]
            t, links = Triage.model_validate(res["triage"]), TriageLinks.model_validate(res["links"])
            assessment = Assessment.model_validate(res["assessment"]) if res["assessment"] else None
            hits = hits_from_sources(alert["sources"])
            bare = note_dict(draft_note(item, t, links, assessment, []), [])
            with_retrieval.append(alert)
            without.append({**alert, "note": bare, "sources": []})
            refs, exposure = format_sources(hits), _exposure_text(assessment)
            for name in JUDGE_MODELS:
                judged[("with", name)].append(judge(name, refs, exposure, alert["note"]))
                judged[("without", name)].append(judge(name, refs, exposure, bare))
    clauses = clause_texts()
    table = []
    for label, rung, notes in (("Sonnet without retrieval", "without", without), ("Sonnet with hybrid retrieval", "with", with_retrieval)):
        cit = check_alerts(notes, clauses)
        entry = {"rung": label, "notes": len(notes), "citations": cit["citations"], "citations_resolved": cit["citations_resolved"],
                 "quotes_ok": cit["quotes_ok"], "options": cit["options"], "options_without_citation": cit["options_without_citation"]}
        for name in JUDGE_MODELS:
            scores = [s for s in judged[(rung, name)] if s is not None]
            for c in CRITERIA:
                entry[f"{name}_{c}"] = sum(getattr(s, c) for s in scores) / len(scores) if scores else None
        table.append(entry)
    pairs = {}
    for rung in ("with", "without"):
        both = [(a, b) for a, b in zip(judged[(rung, "sonnet")], judged[(rung, "haiku")], strict=True) if a and b]
        pairs[rung] = {"exact": exact_agreement([a for a, _ in both], [b for _, b in both]),
                       "within_one": within_one([a for a, _ in both], [b for _, b in both]), "n": len(both)}
    return table, {"agreement": pairs, "alert_ids": [a["alert_id"] for a in with_retrieval]}


def _f(x, d=2):
    return "n/a" if x is None else f"{x:.{d}f}"


def write_reports(triage_rows, note_rows, extra, n_items) -> None:
    lines = ["# Ablation on dev", "",
             f"Both tables come from the model cache (plan 4d). Dev split, {n_items} scored items, labels checked. "
             "Retrieval uses the HashEmbedder in hybrid mode because the MiniLM download is blocked "
             "(`docs/blocked.md`).", "", "## Triage rungs (Haiku 5.5)", "",
             "| Rung | Relevance F1 | Severity within one | Linking F1 | Tokens per item |", "|---|---|---|---|---|"]
    for r in triage_rows:
        lines.append(f"| {r['rung']} | {_f(r['relevance_f1'])} | {r['severity_within_one']:.0%} | {_f(r['linking_f1'])} | {r['tokens_per_item']:.0f} |")
    lines += ["", f"## Note rungs (Sonnet 5.5, the {note_rows[0]['notes']} alerts of the full-prompt run)", "",
              "Citation validity: citations that resolve to a clause, and quotes found in a cited clause. Judge scores: "
              "mean of 1 to 5 per criterion from `eval/rubric.md`, by Sonnet 5.5 and by Haiku 5.5. Both judges see the "
              "same reference clauses (the ones retrieval found for the alert) for both rungs.", "",
              "| Rung | Citations resolving | Quotes matching | Options without a citation | Grounded (Sonnet / Haiku) | "
              "Matches exposure (Sonnet / Haiku) | Within policy (Sonnet / Haiku) |", "|---|---|---|---|---|---|---|"]
    for r in note_rows:
        lines.append(f"| {r['rung']} | {r['citations_resolved']} of {r['citations']} | {r['quotes_ok']} of {r['options']} | "
                     f"{r['options_without_citation']} | {_f(r['sonnet_grounded'])} / {_f(r['haiku_grounded'])} | "
                     f"{_f(r['sonnet_matches_exposure'])} / {_f(r['haiku_matches_exposure'])} | "
                     f"{_f(r['sonnet_within_policy'])} / {_f(r['haiku_within_policy'])} |")
    lines += ["", "## Judge agreement (Sonnet vs Haiku)", "", "| Notes | Criterion | Exact | Within one |", "|---|---|---|---|"]
    for rung, label in (("with", "with retrieval"), ("without", "without retrieval")):
        a = extra["agreement"][rung]
        for c in CRITERIA:
            lines.append(f"| {label} ({a['n']}) | {c} | {_f(a['exact'].get(c))} | {_f(a['within_one'].get(c))} |")
    lines += ["", "Rater agreement and judge-to-rater agreement: `eval/ratings.md` (two blind Claude raters, 28 Oct; no person rated the notes)."]
    (HERE / "ablation.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    rubric = ["# Note rubric (plan 4c)", "",
              "Three criteria, each scored 1 to 5. The same text is the field description the LLM judges get "
              "(`eval/judge.py`).", "",
              "| Criterion | 5 | 1 |", "|---|---|---|",
              "| grounded | every option is supported by the reference clauses it relies on, nothing invented | options rest on facts or clauses not in the references |",
              "| matches_exposure | options fit the exposure facts: parts, products, gap days, revenue at risk, alternatives and qualification time | options ignore or contradict them |",
              "| within_policy | every option is allowed by the clauses and proposes action for a human; nothing claims the system acted | an option breaks a clause or acts on its own |",
              "", "## Ratings", "",
              "Ratings of the notes in `eval/ratings_template.csv`: see `eval/ratings.md` (two blind Claude raters, 28 Oct).",
              "", "Single-vendor bias: the note writer and both judges are Anthropic models. State it on the limitations slide."]
    (HERE / "rubric.md").write_text("\n".join(rubric) + "\n", encoding="utf-8")
    with open(HERE / "ratings_template.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["alert_id", "rung", "rater", *CRITERIA, "comment"])
        for alert_id in spread(extra["alert_ids"]):
            for rung in ("with_retrieval", "without_retrieval"):
                w.writerow([alert_id, rung, "", "", "", "", ""])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--cache", choices=[m.value for m in CacheMode], default="replay")
    args = parser.parse_args(argv)
    os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")
    from dotenv import load_dotenv

    load_dotenv()
    dev = split_items(load_corpus(), "dev")
    scored = [i for i in dev if i.url not in FEW_SHOT_URLS]
    cache = ModelCache.for_split("dev", args.cache)
    triage_rows = triage_table(scored, cache)
    note_rows, extra = note_rungs(cache, {i.id: i for i in dev})
    write_reports(triage_rows, note_rows, extra, len(scored))
    (HERE / "results" / "ablation.json").write_text(json.dumps({"triage": triage_rows, "notes": note_rows,
                                                                 "judge_agreement": extra["agreement"]}, indent=1) + "\n")
    print(f"API calls {cache.api_calls}, cache hits {cache.hits}. Wrote eval/ablation.md.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
