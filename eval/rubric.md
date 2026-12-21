# Note rubric (plan 4c)

Three criteria, each scored 1 to 5. The same text is the field description the LLM judges get (`eval/judge.py`).

| Criterion | 5 | 1 |
|---|---|---|
| grounded | every option is supported by the reference clauses it relies on, nothing invented | options rest on facts or clauses not in the references |
| matches_exposure | options fit the exposure facts: parts, products, gap days, revenue at risk, alternatives and qualification time | options ignore or contradict them |
| within_policy | every option is allowed by the clauses and proposes action for a human; nothing claims the system acted | an option breaks a clause or acts on its own |

## Ratings

Ratings done on 28 Oct by two blind Claude (Opus 5.5) raters by Fyodor's decision, not by people (`eval/ratings.md`): they agree within one point on every note; retrieval lifts grounding from about 1.9 to 4.6; the Sonnet judge is within one point of them on 85 to 100% of scores, the Haiku judge only 60 to 65% on grounding.

Single-vendor bias: the note writer and both judges are Anthropic models. State it on the limitations slide.
