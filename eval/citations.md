# Citation check

Automatic check of the mitigation notes in `data/runs/dev/alerts.jsonl` (plan 4b). A citation is valid when its source number is in range and its clause ID exists in `data/docs/`. A quote matches when it appears in one of the clauses the option cites, after normalising whitespace, case and quote marks.

| Measure | Value |
|---|---|
| Notes checked | 24 |
| Options | 79 |
| Citations | 112 |
| Citations resolving to a clause | 112 (100%) |
| Source numbers out of range | 0 |
| Quotes matching a cited clause | 79 of 79 (100%) |
| Options without a citation | 0 |
| Options citing only superseded clauses | 0 |
| Notes with every citation and quote valid | 24 of 24 (100%) |

## Failures

| Alert | Item | Option | Problem | Quote |
|---|---|---|---|---|

## Human sample (plan 4b, retrieval lead)

Read these notes in the inbox and mark each citation right or wrong: ALERT-0001 (D1-001), ALERT-0002 (D1-002), ALERT-0003 (D1-003), ALERT-0005 (D1-005), ALERT-0006 (D1-006), ALERT-0007 (D1-007), ALERT-0008 (D1-008), ALERT-0009 (D1-009), ALERT-0011 (D1-011), ALERT-0012 (D1-012), ALERT-0013 (D1-013), ALERT-0014 (D1-014), ALERT-0016 (D1-016), ALERT-0017 (D1-017), ALERT-0018 (D1-021), ALERT-0019 (D1-022), ALERT-0020 (D4-002), ALERT-0022 (D4-004), ALERT-0023 (D4-007), ALERT-0024 (D4-009).
