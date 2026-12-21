# Note ratings (plan 4c)

On 28 Oct 2026, by Fyodor's decision, the human ratings of plan 4c were done by two independent Claude (Opus 5.5) raters instead of two students. No person rated the notes; this is stated wherever the ratings are used.

## Method
- The 20 dev alerts of `eval/ratings_template.csv`, each with its note drafted with hybrid retrieval and without retrieval: 40 notes.
- Each rater saw exactly what the LLM judges see (`eval/judge.py`): the reference clauses, the exposure facts and the note. Notes were shuffled under codes N01 to N40, so the raters could not tell which rung a note came from, and they saw neither the judge scores nor each other's ratings. The packet was rebuilt from the cache with no model calls (`eval/ratings/build_packet.py`).
- Rubric: the three criteria of `eval/rubric.md`, 1 to 5. Ratings: `eval/ratings/ratings_claude_a.csv`, `ratings_claude_b.csv`; analysis: `eval/ratings/analyse.py`, `eval/results/ratings.json`.

## Mean score, without and with retrieval

| Rater | grounded | matches_exposure | within_policy |
|---|---|---|---|
| rater A | 1.90 to 4.70 | 3.05 to 4.55 | 4.30 to 5.00 |
| rater B | 1.95 to 4.45 | 3.10 to 4.45 | 4.35 to 5.00 |
| Sonnet judge | 2.60 to 3.60 | 3.25 to 4.25 | 4.55 to 4.95 |
| Haiku judge | 3.45 to 3.80 | 3.25 to 3.95 | 4.30 to 4.55 |

## Agreement, exact and within one point, 40 notes

| Pair | grounded | matches_exposure | within_policy |
|---|---|---|---|
| rater A vs rater B | 75%, 100% | 78%, 100% | 97%, 100% |
| Sonnet vs rater A | 25%, 85% | 45%, 100% | 80%, 100% |
| Sonnet vs rater B | 30%, 90% | 33%, 95% | 82%, 100% |
| Haiku vs rater A | 17%, 60% | 33%, 97% | 55%, 93% |
| Haiku vs rater B | 17%, 65% | 28%, 90% | 53%, 93% |
| Sonnet vs Haiku | 45%, 88% | 75%, 100% | 60%, 93% |

## What it shows
- The two raters agree within one point on every note and exactly on 75% to 97% of scores.
- Retrieval is what makes the notes grounded: both raters move from about 1.9 without retrieval to 4.7 and 4.5 with it; exposure fit and policy also rise.
- The Sonnet judge is a usable proxy: within one point of the raters on 85% to 100% of scores, though stricter on grounding with retrieval (3.6).
- The Haiku judge is not reliable on grounding: within one point of the raters on only 60% to 65% of grounded scores, and it barely separates the rungs (3.45 to 3.80).
- Limitation: notes, judges and raters are all Anthropic models, and the raters are model raters, not people.
