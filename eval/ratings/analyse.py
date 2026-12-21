"""Unblind the two Claude raters, compare with each other and with the Sonnet and Haiku judges."""
import csv, json, sys
from statistics import mean
sp = sys.argv[1]
C = ("grounded", "matches_exposure", "within_policy")
key = json.load(open(f"{sp}/key.json"))
def load(f):
    rows = {r["code"].strip(): r for r in csv.DictReader(open(f))}
    assert set(rows) == set(key), (f, sorted(set(key) - set(rows)))
    return {k: {c: int(rows[k][c]) for c in C} | {"comment": rows[k]["comment"]} for k in rows}
A, B = load(f"{sp}/rater_a.csv"), load(f"{sp}/rater_b.csv")
S = {k: key[k]["sonnet"] for k in key}; H = {k: key[k]["haiku"] for k in key}
def agree(x, y, codes):
    return {c: (mean(1.0 if x[k][c] == y[k][c] else 0.0 for k in codes), mean(1.0 if abs(x[k][c] - y[k][c]) <= 1 else 0.0 for k in codes)) for c in C}
allc = sorted(key); withc = [k for k in allc if key[k]["rung"] == "with_retrieval"]; woc = [k for k in allc if key[k]["rung"] == "without_retrieval"]
res = {"means": {}, "agreement": {}}
for name, R in (("rater A", A), ("rater B", B), ("Sonnet judge", S), ("Haiku judge", H)):
    res["means"][name] = {rung: {c: round(mean(R[k][c] for k in codes), 2) for c in C} for rung, codes in (("without", woc), ("with", withc))}
for (na, x), (nb, y) in ((("rater A", A), ("rater B", B)), (("Sonnet", S), ("rater A", A)), (("Sonnet", S), ("rater B", B)),
                          (("Haiku", H), ("rater A", A)), (("Haiku", H), ("rater B", B)), (("Sonnet", S), ("Haiku", H))):
    res["agreement"][f"{na} vs {nb}"] = {c: [round(v, 2) for v in agree(x, y, allc)[c]] for c in C}
json.dump(res, open(f"{sp}/analysis.json", "w"), indent=1)
print(json.dumps(res, indent=1))
# rating files in the template format
for tag, R in (("a", A), ("b", B)):
    with open(f"{sp}/ratings_claude_{tag}.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["alert_id", "rung", "rater", *C, "comment"])
        for k in sorted(key, key=lambda k: (key[k]["alert_id"], key[k]["rung"] != "with_retrieval")):
            w.writerow([key[k]["alert_id"], key[k]["rung"], f"claude-opus-5-5-{tag}", *[R[k][c] for c in C], R[k]["comment"]])
