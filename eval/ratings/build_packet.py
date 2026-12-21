"""Blinded rating packet: the exact judge inputs for the 20 rated dev alerts, both rungs, from the cache."""
import csv, hashlib, json, os, sys
from pathlib import Path
ROOT = Path.cwd()
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "src"))
os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")
from eval.judge import judge, judge_input
from eval.run_ablation import RUN_DIR, hits_from_sources
from sdm.agent import Assessment
from sdm.cache import ModelCache, use_cache
from sdm.corpus import load_corpus, split_items
from sdm.mitigation import _exposure_text, draft_note, note_dict
from sdm.retrieval import format_sources
from sdm.triage import Triage, TriageLinks
out = Path(sys.argv[1])
rated = {}
for r in csv.DictReader(open(ROOT / "eval" / "ratings_template.csv")):
    rated.setdefault(r["alert_id"], set()).add(r["rung"])
items = {i.id: i for i in split_items(load_corpus(), "dev")}
results = [json.loads(l)["result"] for l in (RUN_DIR / "results.jsonl").read_text().splitlines()]
alerts = {json.loads(l)["alert_id"]: json.loads(l) for l in (RUN_DIR / "alerts.jsonl").read_text().splitlines()}
cache = ModelCache.for_split("dev", "replay")
rows = []
with use_cache(cache):
    for res in results:
        if not res["alert"] or res["alert_id"] not in rated:
            continue
        alert = alerts[res["alert_id"]]; item = items[res["item_id"]]
        t, links = Triage.model_validate(res["triage"]), TriageLinks.model_validate(res["links"])
        a = Assessment.model_validate(res["assessment"]) if res["assessment"] else None
        refs, exposure = format_sources(hits_from_sources(alert["sources"])), _exposure_text(a)
        bare = note_dict(draft_note(item, t, links, a, []), [])
        for rung, note in (("with_retrieval", alert["note"]), ("without_retrieval", bare)):
            text = judge_input(refs, exposure, json.loads(json.dumps(note))).replace("\n\nScore the note.", "")
            s, h = judge("sonnet", refs, exposure, json.loads(json.dumps(note))), judge("haiku", refs, exposure, json.loads(json.dumps(note)))
            rows.append({"alert_id": res["alert_id"], "rung": rung, "text": text,
                         "sonnet": s.model_dump() if s else None, "haiku": h.model_dump() if h else None})
rows.sort(key=lambda r: hashlib.sha1((r["alert_id"] + r["rung"]).encode()).hexdigest())
key = {}
with open(out / "packet.md", "w") as f:
    f.write("# Notes to rate\n\nEach block has the reference clauses the note could use, the exposure facts, and the note. Rate each note on the rubric.\n\n")
    for n, r in enumerate(rows, 1):
        code = f"N{n:02d}"; key[code] = {k: r[k] for k in ("alert_id", "rung", "sonnet", "haiku")}
        f.write(f"## {code}\n\n{r['text']}\n\n")
json.dump(key, open(out / "key.json", "w"), indent=1)
print(len(rows), "notes;", "API calls", cache.api_calls, "hits", cache.hits)
