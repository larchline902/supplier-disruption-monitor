# Stranger test

## Purpose
A smoke test, not a user study. It checks one thing: does a reader who knows nothing about the project understand the app from two screenshots, without a manual? The goal is the one set for the app (`docs/ux-plan.md`): anyone opens it and understands within a minute what it is, what the invented company is, what the app does and why the result is useful.

Two readers are too few to measure anything. A pass means the screens carry the main message; a fail names what to fix.

## Procedure
1. Take the screenshots with `node scripts/capture_app.js` against the running app (no key, committed data). Use exactly these two files:
   - `docs/img/app/home-1440.png`
   - `docs/img/app/brief-renesas-1440.png`
2. Start two fresh model agents, A and B. Each starts with no context: no repository, no project documents, no earlier conversation, and no hint of what the right answers are. Neither sees the other's answers.
3. Show each subject only `home-1440.png` and ask, word for word:

   > What is this web page for? What company is it about, what does it make, is it real?

4. Then show each subject only `brief-renesas-1440.png` and ask, word for word:

   > What happened, how bad is it in days and money, what does the page propose and on what basis, who decides?

5. Record each answer in full under "Run 1" below, unedited. Then compare it with the answer key and write the verdict.
6. Do not explain, correct or prompt between the two questions. Do not ask follow-up questions. If an answer is unclear, it counts as missing.

## Answer key (never shown to the subjects)
Both subjects must mention every point. Wording may differ; the meaning must be there.

Screenshot 1, Home:
- A monitor or early-warning system that reads news to catch supply problems (for a factory's suppliers).
- The company is Swiss.
- It makes e-bike motors (or e-bike drive parts).
- The company is fictional (invented, made up); the suppliers and news are real.

Screenshot 2, the Renesas brief:
- A fire at a chip supplier's factory (Renesas, Naka, Japan) that is our only source of a chip.
- About 45 days short (stock lasts about 75 days against a stop of about 120 days).
- About CHF 19.6m of sales at risk.
- It proposes asking the supplier to confirm our share (allocation) of its output, under the contract (a quoted clause).
- A person decides or approves; the system does not send or order anything.

Pass: both subjects mention every point of both screenshots. Anything else is a fail, with the missing points listed as the fix list.

## Run 1 (28 Oct 2026)
Screenshots as committed in `a54f8f4`, copied to neutral file names (`image-1.png`, `image-2.png`) so the file names gave nothing away. Two fresh model agents, no repository context, each told to read only the one image named and nothing else; the second question was sent after the first answer, with the second image only. Answers below are verbatim, except that their tables and bullet lists are flattened into sentences.

### Subject A
Home answer:

> I opened only the one screenshot you named.
>
> **What the page is for:** It's a "Supplier disruption monitor," which it describes as an early-warning system for a factory's suppliers. The monitor read real news stories from 2020 to 2026 (187 of them) and flagged the ones that threaten a part the company buys. For each one it estimates how long the stock lasts, how much revenue is at risk and what the team should do. It writes up draft actions, such as "Ask Renesas to confirm our share of its output", each backed by quotes from the company's playbook and supplier contracts. A person has to approve, edit or reject every draft, and the page says the system never orders or sends anything itself.
>
> The headline numbers are 5 real supply shocks, 38 warnings raised, 0 false alarms on 65 look-alike stories, and 61 days of warning before China's magnet export limits. The five stories are: the 2021 fire at Renesas's Naka chip factory; the 2021 Texas winter storm that cut power to chip plants; the Suez Canal blockage; the Red Sea shipping attacks; China's limits on magnet exports.
>
> **Company and product:** The company is "Talgrat Drive Systems," a Swiss firm that makes e-bike motors (mid-drive, cargo hub, and servo motor and drive) from parts bought in Japan, the US, China and Europe.
>
> **Is it real?** No. The page says plainly that Talgrat is made up, while its suppliers and the news stories are real. The footer adds that the AI's answers were recorded on 27 Oct 2026 and the app replays them. So it's a demo built on a fictional company and real events.

Brief answer:

> I opened only the second screenshot you named.
>
> **What happened:** A fire hit Renesas's Naka chip factory in Japan. Renesas is Talgrat's only source for the motor control chip, and reordering takes 26 weeks. The page cites a Reuters story (via Malay Mail) from 30 Mar 2021. It reports that Japan asked Taiwanese chipmakers to help with chip output, that Renesas now counts 23 damaged machines, and that full recovery should take 100 to 120 days. The page marks it "critical: a stop longer than our stock."
>
> **How bad, in days and money:** The stop is put at 120 days, which is longer than the stock covers for any of the three affected products: mid-drive motor (TD-M90) 75 days covered, 45 days short, CHF 11.8m; cargo hub motor (TD-H45) 80 days covered, 40 days short, CHF 3.3m; servo motor and drive (TD-S400) 75 days covered, 45 days short, CHF 4.4m. If nothing is done, up to CHF 19.6m in sales is at risk. That is 40 to 45 days short at about CHF 0.44m of sales a day. In total, CHF 162m a year of sales depends on this chip. Earlier recovery estimates were shorter: 30 or 60 days meant no risk, 90 days meant CHF 6.2m and 100 days meant CHF 10.7m.
>
> **What it proposes, and on what basis:** It suggests three actions, each backed by quotes from Talgrat's playbook for a fire at a supplier and its contract with Renesas: 1. Ask Renesas to confirm Talgrat's share of the chip output under the contract's allocation clause. This rests on playbook clause 8 and contract clause 1, which says the chip is made only at Naka. 2. Get Renesas to confirm the damage in writing: which lines are hit, whether clean rooms or tools are affected, and whether finished chips survived. It also says to record that the 100 to 120 day figure comes only from a news story. This rests on playbook clauses 3 and 1. 3. Don't count on moving production to another site as a workaround. The contract forbids that without Talgrat's written consent and a new release. This rests on contract clause 1. The page also lists gaps in the documents: no qualified second supplier is named, so it can't propose one; the allocation clause's ID and terms are missing, so it can't quote them yet; there is no safety stock policy.
>
> **Who decides:** A person does. The page says "It drafts, a person approves: nothing is sent or ordered by this system." Each action is assigned to Purchasing with a due date of 1 Apr 2021. A named person can approve, edit and approve, or reject them. The page notes this warning cost USD 0.016 in AI calls.

### Subject B
Home answer:

> The page is a "Supplier disruption monitor". It's an early-warning tool for a factory's suppliers. According to the page, it read 187 real news stories from 2020 to 2026 and picked out the ones that threaten a part the company buys. For each one it works out how long the stock lasts and how much money is at risk, then drafts what the team should do. A person has to approve every draft; the system never orders or sends anything. The page shows summary numbers: 5 real supply shocks, 38 warnings raised, 0 false alarms on 65 look-alike stories, and 61 days of warning on the China magnet export limits. Next come five story cards: the Renesas Naka factory fire, the Texas winter storm, the Suez Canal blockage, Red Sea shipping attacks and China's magnet export limits. Then one story is shown in full, the Renesas fire, with a coverage timeline per product, sales at risk (CHF 19.6m), suggested actions backed by quotes from the playbook and the contract, a list of what the documents don't say, and a Decision form to approve or reject.
>
> The company is Talgrat Drive Systems, a Swiss company that makes e-bike motors from parts bought in Japan, the US, China and Europe. It is not real. The page itself says Talgrat is made up, and the footer repeats that it is invented, though its suppliers and the news stories are real. The suppliers named include Renesas, NXP and Infineon. The footer also says the AI's answers were recorded on 27 Oct 2026, so the app replays them and needs no account.

Brief answer:

> In March 2021 a fire hit Renesas's Naka factory in Japan. Renesas is Talgrat's only source for the motor control chip, and reordering takes 26 weeks. The page cites a Reuters story (via Malay Mail, 30 Mar 2021): Japan's industry minister said Japan had asked Taiwanese companies for alternative chip output. Renesas had raised its count of damaged machines to 23 and said full recovery would take 100 to 120 days. The page labels this "critical: a stop longer than our stock".
>
> It's bad by 40 to 45 days. Stock covers 75 to 80 days, but the stop is put at about 120 days. Mid-drive motor (TD-M90): 75 days covered, 45 days short, CHF 11.8m at risk. Cargo hub motor (TD-H45): 80 days covered, 40 days short, CHF 3.3m at risk. Servo motor and drive (TD-S400): 75 days covered, 45 days short, CHF 4.4m at risk. That adds up to CHF 19.6m of sales at risk if nothing is done, against CHF 0.44m of daily sales. Sales that depend on this chip are CHF 162m a year. Earlier estimates were smaller: the 30-day and 60-day estimates put nothing at risk, the 90-day one was 15 days short (CHF 6.2m) and the 100-day one was 25 days short (CHF 10.7m).
>
> The page proposes three actions: 1. Purchasing asks Renesas to confirm Talgrat's share of its output under the contract's allocation clause. 2. Purchasing asks Renesas to confirm the damage in writing: which lines, whether clean rooms or tools are affected, and whether finished chip stock survived. The team also records the source and time of the 100-to-120-day estimate, since a news item is the only source for it. 3. The team does not assume chip production can move to another site as a workaround.
>
> Each action quotes its basis. Actions 1 to 3 cite the "playbook for a fire or accident at a supplier" (clauses 8, 3 and 1) and the "contract with Renesas, clause 1". The contract says the wafers are made only at Naka, and production can't move to another site without the buyer's written consent and a new release. The page also lists what the documents don't say. No qualified second source is named. The allocation clause ID and its terms are missing. There is no safety-stock policy, and there are no stock figures beyond the stated days of cover. It says there are 3 more such gaps.
>
> A person decides, not the system. The page says "It drafts, a person approves: nothing is sent or ordered by this system." The Decision form has a checkbox for each action, each with Purchasing as owner and due 01/04/2021. A person enters a name and an optional comment, then clicks Approve selected, Edit and approve, or Reject. The page notes this warning cost USD 0.016 in model calls.

### Verdict
Points missed, by subject: none. Both subjects named, on Home, a monitor reading news to catch supply problems for a factory's suppliers; a Swiss company; e-bike motors; made up, with real suppliers and news. On the brief, both named the fire at Renesas, our only source of the chip; 40 to 45 days short against a stop of about 120 days; CHF 19.6m of sales at risk; asking Renesas to confirm our share of its output under the contract, with the quoted clauses; a person approves and nothing is sent.

Decision test (plan section 6): both subjects state the action (ask Renesas to confirm our share of its output), the deadline (1 Apr 2021, owner Purchasing) and the amount at stake at 120 days (CHF 19.6m) and at 100 days (CHF 10.7m).

Pass or fail: **pass**, both subjects, both screenshots.

Fixes: none needed. One observation: Home already shows the Renesas brief inline (plan Home item 4), so the Home answers also described it; the brief answers came from the second screenshot alone.

## Run 2, the text diet (28 Oct 2026)
The same procedure, questions and answer key on the v3 screens (`docs/ux-plan.md` section 8), screenshots as committed in `49a9652`, copied to neutral names (`image-1.png`, `image-2.png`). Two new fresh model agents, no repository context; the second question was sent after the first answer, with the second image only. Answers verbatim, except that tables and lists are flattened into sentences.

### Visible words per screen
Counted by `scripts/capture_app.js` at 1440 wide: the innerText of the main container on load, footer excluded, expanders collapsed, icon names not counted; Quiet only above its first group. "Before" is `main` at `77bad6c` (the v2 app) through the same counter on a second server; "after" is this branch. The counts at 1024 wide are the same.

| Screen | Before | After | Budget |
|---|---|---|---|
| Home | 1,579 | 352 | 400 |
| Story: Renesas fire | 1,270 | 203 | 450 |
| Story: Texas storm | 1,060 | 198 | 450 |
| Story: Suez Canal | 1,293 | 173 | 450 |
| Story: Red Sea | 1,165 | 196 | 450 |
| Story: magnet exports | 1,144 | 182 | 450 |
| Brief: Renesas key brief | 1,014 | 343 | 500 |
| Brief: Texas | 822 | 316 | 500 |
| Brief: Suez | 1,069 | 377 | 500 |
| Brief: Red Sea | 941 | 377 | 500 |
| Brief: magnets | 922 | 353 | 500 |
| Quiet, above the first group | 139 | 66 | 80 |
| Quiet, attacks tab, above the first group | 1,085 | 76 | 80 |

### Subject A
Home answer:

> **What the page is for:** It is the home page of a "Supplier disruption monitor", an early-warning system for a factory's suppliers. The page says the AI read 187 real news stories from 2020 to 2026. It flagged the stories that threaten a part the company buys, worked out how much money is at stake, and drafted what to do. A person approves every draft, and nothing is sent or ordered automatically. The page claims this replaces six people who read the news by hand today.
>
> **The company and what it makes:** The company is "Talgrat Drive Systems", described as a Swiss maker of e-bike motors.
>
> **Is it real?** No, the company is not real. The page says so twice: "Talgrat Drive Systems is a made-up Swiss maker of e-bike motors", and the footer says "Talgrat is invented; its suppliers and these news stories are real." The footer also says the AI's answers were recorded on 27 Oct 2026, so the app replays them and needs no account. In short, it is a demo: the company is invented, but its suppliers and the news events are real.
>
> **Other content on the page:** Headline numbers: 5 real supply shocks, 38 warnings raised out of 187 stories, 0 false alarms on 65 look-alike stories, and 61 days of warning before China limited magnet exports. The five stories: fire at the Renesas Naka factory in Japan, Mar to Apr 2021, CHF 19.6m at risk; winter storm hitting the NXP and Infineon chip factories in Austin, Texas, Feb to May 2021, 2 days of warning; ship blocking the Suez Canal, Mar 2021, same-day warning; attacks on ships closing the Red Sea route, Dec 2023 to Jan 2024, same-day warning; China limiting exports of magnet materials, Apr to Jun 2025, 61 days of warning. Sample draft brief (Renesas fire): marked "critical", with 75 days of stock, a 120-day stop, 45 days short and CHF 19.6m of sales at risk. The suggested first step is "Ask Renesas for our share". Navigation: the tabs are Home, Stories, Quiet and "Run it on new news". There are also collapsed "About" and "How well it works" sections.

Brief answer:

> It is the full brief for one story, titled "Fire at Renesas, our only source for the motor control chip." It is dated 30 Mar 2021 and tagged "critical: a stop longer than our stock".
>
> **What happened:** A fire hit Renesas's Naka factory, the only supplier of the motor control chip the company buys. That chip has a 26-week reorder time. The linked news source is a Reuters story via Malay Mail: "Japan asks Taiwan manufacturers to cooperate in chip production". A collapsed "What happened" section holds more detail, but it is not expanded in the screenshot.
>
> **How bad it is:** Days: stock lasts 75 days, but the supplier stop lasts 120 days, so the company runs 45 days short. Money: CHF 19.6m of sales at risk. Products hit: a "Stock against stop" chart covers three motors (mid-drive motor 75 days of stock, cargo hub motor 80 days, servo motor and drive 75 days, each against a 120-day stop). The stop runs from 19 Mar 2021 to about 17 Jul 2021, and the shortfall is shaded red. A collapsed "How the numbers add up" section shows the working, but it is not expanded.
>
> **What it proposes, and on what basis:** Each action names the documents it rests on, with a "See the clauses" button to show the text. 1. Ask Renesas for our share. Purchasing asks the supplier to confirm the company's chip allocation under the contract's allocation clause. It rests on clause 8 of the company's playbook for a fire or accident at a supplier, and clause 1 of the Renesas contract. 2. Confirm the event: damage. Purchasing asks the supplier to confirm the damage in writing: which lines are hit, and whether clean rooms or tools are affected. It rests on clauses 3 and 1 of the same playbook. 3. Scope: part and factory. The team should not assume the chip can be moved to another site as a workaround. It rests on clause 1 of the Renesas contract. The page also lists open questions. No qualified second source for the chip is named in the sources, so it says it cannot propose another supplier. Five more points are listed under "and 5 more the documents do not say".
>
> **Who decides:** A person decides. The page says: "It drafts, a person approves: nothing is sent or ordered by this system." The decision form has all three actions ticked, with the owner set to Purchasing and a due date of 01/04/2021. The approver's name and an optional comment are still blank. The buttons are "Approve selected", "Edit and approve" and "Reject". Below the form, the page says this warning cost USD 0.016 in model calls.

### Subject B
Home answer:

> **What the page is for:** It's the home page of a web app called "Supplier disruption monitor". Its headline is "An early-warning system for a factory's suppliers." It reads news stories, flags the ones that threaten a part the factory buys, works out how much money is at stake, and drafts what to do. A person approves every draft, and the page says "nothing is sent or ordered." The page also says six people do this today by reading the news by hand. The four steps it shows: Reads the news (real stories, 2020 to 2026), Finds what it hits (our suppliers, parts, routes), Stock against stop (how long stock lasts, sales at stake), A person approves. Headline numbers: 5 real supply shocks; 38 warnings raised out of 187 news stories read; 0 false alarms on 65 look-alike stories; 61 days of warning when China limited magnet exports. The five stories: a fire at Renesas's Naka factory in Japan, the only maker of the motor control chip (CHF 19.6m at risk); a Texas winter storm cutting power to NXP and Infineon chip factories (2 days to warn); a ship blocking the Suez Canal (same-day warning); attacks on ships closing the Red Sea route (same-day warning); China limiting exports of magnet materials (61 days of warning). Sample draft brief: "Fire at Renesas, our only source for the motor control chip." It is labelled critical and dated 30 Mar 2021. Stock lasts 75 days, the stop lasts 120 days, leaving 45 days short and CHF 19.6m in sales at risk. The first step is to ask Renesas for our share.
>
> **Company and what it makes:** The company is Talgrat Drive Systems, which the page describes as a Swiss maker of e-bike motors.
>
> **Is it real?** No, the company is not real. The page says so twice: "Talgrat Drive Systems is a made-up Swiss maker of e-bike motors" near the top, and "Talgrat is invented; its suppliers and these news stories are real" in the footer. The suppliers (Renesas, NXP, Infineon) and the five events are real. The footer also says the AI's answers were recorded on 27 Oct 2026, so the app replays them and needs no account.

Brief answer:

> The page is the full brief "Fire at Renesas, our only source for the motor control chip." It is dated 30 Mar 2021 and labelled "critical: a stop longer than our stock".
>
> **What happened:** There was a fire at the Renesas Naka factory. Renesas is Talgrat's only supplier of the motor control chip, and reordering takes 26 weeks. The linked news story is "Japan asks Taiwan manufacturers to cooperate in chip production" (Reuters via Malay Mail). The fire details sit in the collapsed "What happened" section, so I can't see them.
>
> **How bad it is:** Days: stock lasts 75 days, but the stop is expected to last 120 days, so Talgrat is 45 days short. Money: CHF 19.6m in sales at risk. The working behind that figure is in the collapsed "How the numbers add up" section, so I can't check it. The chart shows three products, each running from 19 Mar 2021 to a stop ending 17 Jul 2021: mid-drive motor 75 days of stock, cargo hub motor 80 days, servo motor and drive 75 days. One mismatch: the headline "75 days / 45 days short" matches the worst products. The hub motor would be 40 days short, not 45.
>
> **What it proposes, and on what basis:** Every action is phrased "Propose that…", and each one cites its source. 1. Ask Renesas for our share. Purchasing asks Renesas to confirm Talgrat's chip allocation under the contract's allocation clause. Basis: the playbook for a fire or accident at a supplier, clause 8, and the Renesas contract, clause 1. 2. Confirm the damage. Purchasing asks Renesas to confirm the damage in writing: which lines are hit, and whether clean rooms or tools are affected. Basis: the same playbook, clauses 3 and 1. 3. Scope: part and factory. The team should not assume the chip can be moved to another site as a workaround. Basis: the Renesas contract, clause 1. It deliberately does not propose an alternative supplier. Under "Open questions" it says no qualified second source is named in its documents. Five more unanswered points are listed but collapsed.
>
> **Who decides:** A person decides. The page says: "It drafts, a person approves: nothing is sent or ordered by this system." All three actions are ticked, ready for approval. The form has Owner pre-filled as "Purchasing", Due 01/04/2021 (most likely 1 April 2021), Name blank, Comment optional. The buttons are "Approve selected", "Edit and approve" and "Reject". The page notes the warning cost USD 0.016 in model calls.

### Verdict
Points missed, by subject: none. On Home, both named a monitor that reads news to catch supply problems for a factory's suppliers; Swiss; e-bike motors; made up, with real suppliers and news. On the brief, both named the fire at Renesas, our only source for the chip; 45 days short against a 120-day stop with 75 days of stock; CHF 19.6m of sales at risk; asking Renesas to confirm our allocation under the contract's allocation clause, resting on named clauses; a person approves and nothing is sent.

Decision test (plan section 6): both state the action (ask Renesas to confirm our share), the deadline (1 Apr 2021, owner Purchasing) and the amount at 120 days (CHF 19.6m). The amount at 100 days (CHF 10.7m) is now one click deep, in "How the numbers add up", as section 8 moves "other estimates in this story" there; neither subject opened it, since they saw a screenshot. Run 1 read it from the page.

Pass or fail: **pass**, both subjects, both screenshots, on screens with 78 percent (Home) and 66 percent (brief) fewer visible words than Run 1.

Observations, not fixes: both subjects noted the collapsed sections by name, so the click-deeper structure reads as intended. Subject B noticed the hub motor is 40 days short while the tile says 45; the tiles show the worst-hit product (its hover names it), and the bars show each product.
