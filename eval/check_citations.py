"""Automatic citation check (plan 4b) on the notes in an alerts.jsonl.

    uv run python eval/check_citations.py data/runs/dev/alerts.jsonl

For every option of every note: each cited clause ID must resolve to a clause in data/docs/,
every [n] must be a valid source number, and the option's quote must appear in one of the
clauses it cites (after normalising whitespace, case and quote marks). Writes eval/citations.md.
The human sample of 20 (plan 4b) is listed at the end for the retrieval lead.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sdm.retrieval import DOCS_DIR, chunk_documents, load_documents  # noqa: E402

HERE = Path(__file__).resolve().parent


def normalise(text: str) -> str:
    text = text.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", text).strip().lower().strip(" .\"'")


def clause_texts(directory: Path = DOCS_DIR) -> dict[str, str]:
    """Citation ID to full clause text (windows of one clause joined)."""
    texts: dict[str, list[str]] = {}
    for chunk in chunk_documents(load_documents(directory), max_words=10_000):
        texts.setdefault(chunk.citation_id, []).append(chunk.text)
    return {cid: " ".join(parts) for cid, parts in texts.items()}


def check_option(option: dict, sources: list[dict], clauses: dict[str, str]) -> dict:
    cited = option.get("clause_ids", [])
    resolved = [c for c in cited if c in clauses]
    quote = normalise(option.get("quote", ""))
    quote_ok = bool(quote) and any(quote in normalise(clauses[c]) for c in resolved)
    superseded = [s["clause_id"] for s in sources if s["clause_id"] in cited and s.get("superseded")]
    return {
        "cited": len(cited), "resolved": len(resolved), "unresolved": [c for c in cited if c not in clauses],
        "invalid_numbers": option.get("invalid_sources", []), "quote_ok": quote_ok,
        "only_superseded": bool(cited) and len(superseded) == len(cited),
        "no_citation": not cited,
    }


def check_alerts(alerts: list[dict], clauses: dict[str, str]) -> dict:
    rows = []
    for alert in alerts:
        note = alert.get("note")
        if not note or note.get("error"):
            continue
        for n, option in enumerate(note.get("options", []), 1):
            rows.append({"alert_id": alert["alert_id"], "item_id": alert["item_id"], "option": n,
                         "kind": option.get("kind"), "quote": option.get("quote", ""),
                         **check_option(option, alert.get("sources", []), clauses)})
    cited = sum(r["cited"] for r in rows)
    notes = {r["alert_id"] for r in rows}
    return {
        "notes": len(notes), "options": len(rows), "citations": cited,
        "citations_resolved": sum(r["resolved"] for r in rows),
        "invalid_numbers": sum(len(r["invalid_numbers"]) for r in rows),
        "quotes_ok": sum(r["quote_ok"] for r in rows),
        "options_without_citation": sum(r["no_citation"] for r in rows),
        "options_only_superseded": sum(r["only_superseded"] for r in rows),
        "notes_all_valid": sum(all(r["resolved"] == r["cited"] and not r["invalid_numbers"] and r["quote_ok"]
                                   and not r["no_citation"] for r in rows if r["alert_id"] == a) for a in notes),
        "rows": rows,
    }


def _pct(a: int, b: int) -> str:
    return f"{a / b:.0%}" if b else "n/a"


def write_report(result: dict, source: str, path: Path = HERE / "citations.md") -> None:
    r = result
    lines = ["# Citation check", "",
             f"Automatic check of the mitigation notes in `{source}` (plan 4b). A citation is valid when its "
             "source number is in range and its clause ID exists in `data/docs/`. A quote matches when it appears "
             "in one of the clauses the option cites, after normalising whitespace, case and quote marks.", "",
             "| Measure | Value |", "|---|---|",
             f"| Notes checked | {r['notes']} |", f"| Options | {r['options']} |",
             f"| Citations | {r['citations']} |",
             f"| Citations resolving to a clause | {r['citations_resolved']} ({_pct(r['citations_resolved'], r['citations'])}) |",
             f"| Source numbers out of range | {r['invalid_numbers']} |",
             f"| Quotes matching a cited clause | {r['quotes_ok']} of {r['options']} ({_pct(r['quotes_ok'], r['options'])}) |",
             f"| Options without a citation | {r['options_without_citation']} |",
             f"| Options citing only superseded clauses | {r['options_only_superseded']} |",
             f"| Notes with every citation and quote valid | {r['notes_all_valid']} of {r['notes']} ({_pct(r['notes_all_valid'], r['notes'])}) |",
             "", "## Failures", "", "| Alert | Item | Option | Problem | Quote |", "|---|---|---|---|---|"]
    for row in r["rows"]:
        problems = []
        if row["unresolved"]:
            problems.append("unknown " + ", ".join(row["unresolved"]))
        if row["invalid_numbers"]:
            problems.append("bad [n] " + ", ".join(map(str, row["invalid_numbers"])))
        if not row["quote_ok"]:
            problems.append("quote not found")
        if row["no_citation"]:
            problems.append("no citation")
        if row["only_superseded"]:
            problems.append("only superseded clauses")
        if problems:
            quote = row["quote"].replace("|", "/")[:90]
            lines.append(f"| {row['alert_id']} | {row['item_id']} | {row['option']} | {'; '.join(problems)} | {quote} |")
    alerts = sorted({(row["alert_id"], row["item_id"]) for row in r["rows"]})
    # 20 notes spread over all alerts, so both disruptions are in the sample
    sample = alerts if len(alerts) <= 20 else [alerts[round(i * (len(alerts) - 1) / 19)] for i in range(20)]
    lines += ["", "## Human sample (plan 4b, retrieval lead)", "",
              "Read these notes in the inbox and mark each citation right or wrong: "
              + ", ".join(f"{a} ({i})" for a, i in sample) + "."]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str]) -> int:
    path = Path(argv[0]) if argv else Path("data/runs/dev/alerts.jsonl")
    alerts = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    result = check_alerts(alerts, clause_texts())
    write_report(result, str(path))
    print(f"{result['notes']} notes, {result['citations']} citations, {result['citations_resolved']} resolved, "
          f"{result['quotes_ok']} of {result['options']} quotes match")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
