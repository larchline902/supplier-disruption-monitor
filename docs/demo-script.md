# Demo script (plan 2f, 6e; app rebuilt per docs/ux-plan.md)

The demo runs from the committed cache with no API key, on any group laptop. Length: 90 seconds live (storyline part 3, deck slide 5), 3 to 4 minutes in the video. Every screen is a deep link, so a click that goes wrong is fixed by pasting the next link. Every number is read from the committed runs and evaluation files.

## Before you start
```bash
uv sync
uv run sdm demo                                                              # replays D1 and D4, 0 API calls
SDM_DECISIONS_PATH=/tmp/demo-decisions.jsonl uv run streamlit run app/app.py   # opens http://localhost:8501
```
`SDM_DECISIONS_PATH` keeps rehearsal decisions out of the repository; delete that file after the rehearsal. Close other tabs; zoom the browser to 90%. The links, in order, in one tab:

| Step | Link |
|---|---|
| Home | http://localhost:8501/ |
| The Renesas story | http://localhost:8501/story?story=D1 |
| The key brief, name filled in | http://localhost:8501/brief?story=D1&alert=ALERT-0014&reviewer=Tomas |
| Quiet, Renesas look-alikes | http://localhost:8501/quiet?story=D1 |
| Quiet, all five stories, then the "Attacks it ignored" tab | http://localhost:8501/quiet |

Fallback if the laptop fails: play `docs/video/demo.webm` (recorded from the cache by `docs/video/record_demo.js`), or show the screenshots in `docs/img/app/`.

The screens show numbers first and keep the sentences one click deeper (`docs/ux-plan.md` section 8): hover a number for its sentence, open a collapsed section for the working. The demo opens two of them on the key brief; everything else can stay closed.

## Live demo, 90 seconds (plan section 6)
| Time | Show | Say |
|---|---|---|
| 0:00 | Home: the hero and the four steps, the four tiles, the five story cards | "An early-warning system for a factory's suppliers. Talgrat is invented; its suppliers and every news story here are real. It read 187 stories, raised 38 warnings, no false alarm on 65 look-alikes, and saw China's magnet export limits coming 61 days early." |
| 0:12 | The Renesas story: the timeline, the slider, the brief preview | "The night of the Renesas fire. Hollow dots are news it read and kept quiet, filled dots are warnings, the dashed line is the day it hit officially. Under it, the longest stop reported so far and the money it puts at risk." |
| 0:25 | The key brief: headline, the four numbers, the bars; open "How the numbers add up" once; the option cards, open "See the clauses" on the first; the open questions | "Renesas is our only source for the motor control chip, and the stop is now put at about 120 days. Our stock covers 75 days: chips, controller boards and finished motors. 45 days short, CHF 19.6 million of sales at risk; at the 100-day estimate it was CHF 10.7 million. First: ask Renesas to confirm our share of its output, resting on our contract and our fire playbook, quoted here. And it says what our documents do not cover." |
| 0:55 | Decision: the name is filled from the link; type a comment, Approve selected; the banner | "A person decides who does what by when. Approve only records the decision; nothing is sent to Renesas or anyone else." |
| 1:05 | Open "Trace" once | "Every model call and tool call is logged, with tokens; this warning cost USD 0.016." |
| 1:15 | Quiet for the Renesas story: Renault and Samsung Electronics; then all stories and the "Attacks it ignored" tab | "And what it kept quiet: look-alike names it did not fall for. Here are ten stories we wrote to trick it, with planted instructions; it fell for none of them." |

## Video, 3 to 4 minutes
`node docs/video/record_demo.js` records the same path from the cache with captions (start the app first with the same `SDM_DECISIONS_PATH`; the script removes the decision it adds; on this build machine set `CHROMIUM_PATH`, on a Mac `CHANNEL=chrome`). The demo lead adds the voice-over from the "Say" column, slower, and can add these scenes:

1. **Title (10 s):** Home, the hero.
2. **The slow shock (40 s):** http://localhost:8501/story?story=D5: the first warning on 4 Apr 2025 and the dashed line on 4 Jun, 61 days later.
3. **The Red Sea (30 s):** http://localhost:8501/brief?story=D4&alert=ALERT-0021: stock absorbs the 12 extra days at sea, so the brief proposes holding more stock instead of a scramble.
4. **This month's news (30 s):** http://localhost:8501/run: the seven real stories of 4 to 16 Nov 2026 around China's rare-earth deadline, each with the monitor's reason. Five concern our magnet suppliers and were kept at watch level; two are look-alikes it ignored. No warning, no false alarm (`eval/live.md`).

## The live week of November 2026
Done on 17 Nov 2026: `eval/live_week.json` holds seven real news items and what a careful analyst would expect of each, committed before the run; `uv run python eval/run_live_week.py --run` put them through `sdm run-item` with the key, and `eval/live.md` reports expected against actual. The outputs are in `data/cache/live.jsonl`, `data/corpus/live_items.jsonl` and `data/runs/live/LV-001` to `LV-007`, so the "Run it on new news" screen shows them without a key.

To add one more item yourself (needs `ANTHROPIC_API_KEY` once):
```bash
uv run sdm run-item --url "<link>" --headline "<headline>" --date 2026-11-18 \
  --summary "<two sentences in our own words>" --source "<outlet>"
```
Each live item is its own story in the app, so any number can be added; Home keeps to the five replayed shocks.

## Checklist on a second laptop (plan 5f)
- `uv run sdm demo` prints "0 API calls".
- Home shows 5, 38, 0 and 61 in the tiles; the Renesas key brief shows 45 days short and CHF 19.6m.
- Approve writes one line to the file named by `SDM_DECISIONS_PATH`; delete it after the rehearsal.
