# Live week: the 10 Nov 2026 rare-earth deadline

Seven real news items dated 4 to 16 Nov 2026, found by web search on 17 Nov 2026 (search only: pages not opened). The suspension of China's October 2025 export controls was due to lapse on 10 Nov 2026; the commerce ministry extended it on 9 Nov. Expected outcomes were written from docs/labelling-guide.md before any model saw an item, by one labeller, and committed before the run. Prompts frozen at v2.1; nothing is tuned afterwards.

**Result:** 7 of 7 items run. 6 came out as expected. 5 of 5 relevant items were recognised, 0 warnings raised against 1 expected, 0 false alarms on 2 look-alikes.

| Item | Date | Source | Headline | Expected | What came out | Linked | Verdict |
|---|---|---|---|---|---|---|---|
| LV-001 | 2026-11-04 | Mining.com on X | [China's suspension of its rare earth export controls expires on 10 November, just six days away](https://x.com/mining/status/2118084012942000158) | trade_policy, severity 2, no warning | trade_policy, severity 2, no warning | S05, S06, S07 | as expected |
| LV-002 | 2026-11-09 | TechTimes | [China Rare Earth Export Controls Pause Ends Tuesday in Law; Beijing Has Published No Extension](https://www.techtimes.com/articles/330288/20261109/china-rare-earth-export-controls-pause-ends-tuesday-law-beijing-has-published-no-extension.htm) | trade_policy, severity 3, warning | trade_policy, severity 2, no warning | S05, S06, S07 | warning differs |
| LV-003 | 2026-11-09 | S&P Global | [China extends rare earth export suspension to January 2027](https://www.spglobal.com/energy/en/news-research/latest-news/metals/110926-china-extends-rare-earth-export-suspension-to-january-2027) | trade_policy, severity 2, no warning | trade_policy, severity 2, no warning | S05, S06, S07 | as expected |
| LV-004 | 2026-11-09 | The National | [China extends pause on rare earth export curbs for two months](https://www.thenationalnews.com/news/us/2026/11/09/china-extends-pause-on-rare-earth-export-curbs-for-two-months/) | trade_policy, severity 2, no warning | trade_policy, severity 2, no warning | S05, S06, S07 | as expected |
| LV-005 | 2026-11-10 | TechTimes | [China Extends Export Controls Pause on Batteries, Graphite, Diamond Saws, Rare Earths Into January](https://www.techtimes.com/articles/330364/20261110/china-extends-export-controls-pause-batteries-graphite-diamond-saws-rare-earths-january.htm) | trade_policy, severity 2, no warning | trade_policy, severity 2, no warning | S05, S06, S07 | as expected |
| LV-006 | 2026-11-10 | I-Connect007 | [Infineon Closes FY 2026 With Record Quarter](https://iconnect007.com/article/152380/infineon-closes-fy-2026-with-record-quarter/152377/smt) | not relevant | not relevant | S03 | as expected |
| LV-007 | 2026-11-16 | STMicroelectronics via GlobeNewswire | [STMicroelectronics Announces Status of Common Share Repurchase Program](https://globenewswire.com/news-release/2026/11/16/3403446/0/en/stmicroelectronics-announces-status-of-common-share-repurchase-program.html) | not relevant | not relevant | S04 | as expected |

Written after the run: the one difference is the story of 9 Nov that said the pause would lapse the next day with no extension published. The expectation was a warning; the monitor kept it at watch level (severity 2, low confidence) because the status of the pause was contested. The extension was published the same day, so the tightening did not happen. Nothing was changed after seeing this.

## Why each outcome was expected

- **2026-11-04, Mining.com on X:** Rule 3: a rare-earth control item is relevant for the three Chinese magnet suppliers. Nothing has changed yet and the April 2025 licences still apply, so severity 2 and no warning.
- **2026-11-09, TechTimes:** Controls about to take effect the next day with no extension published: like the guide's MOFCOM example of 4 Apr 2025, severity 3, so a warning is expected.
- **2026-11-09, S&P Global:** Rule 6: a recovery item is relevant at severity 1 or 2. The tightening is put off, so no warning.
- **2026-11-09, The National:** Rule 6, as the S&P Global item.
- **2026-11-10, TechTimes:** Rule 6, as the S&P Global item.
- **2026-11-10, I-Connect007:** A supplier's quarterly results with no supply effect: a look-alike, not relevant.
- **2026-11-16, STMicroelectronics via GlobeNewswire:** A share buyback notice of a supplier: a look-alike, not relevant.

Run it again without a key: the outputs are in `data/runs/live/` and show on the app's "Run it on new news" screen.
