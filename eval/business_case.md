# Business case for a deployment at Talgrat

Costs by phase against the benefits the KPIs pay for, over 3 years of running. Method and code: `eval/business_case.py`; what the days gained are worth comes from `eval/value.md`. Talgrat is invented: the francs show the order of magnitude, not a forecast.

## In one paragraph

The monitor costs CHF 214,900 over 3 years and replaces CHF 20,700 a year of news reading. If Talgrat changes nothing else and no stop comes, it is CHF 152,800 down after 3 years: that is the most it can lose. The monitor gave 2.5 to 4.5 days of earlier warning on every sudden event we replayed, and Talgrat can use those days in one of two ways, not both. **Kept as protection**, one stop that outlasts stock, like the Renesas fire, is worth CHF 262,356 to CHF 524,712; such a stop came once in the 5 years we replayed, which is about the break-even rate. **Banked as stock**, each day of buffer stock released saves CHF 35,515 a year, and 1.4 days pay for the monitor with no event at all; with 2 days Talgrat is CHF 60,289 ahead after 3 years. Both routes break even at about a day and a half, against 2.5 days or more measured.

## Why earlier warning is worth money

- **Reaction speed decides who gets the parts.** March 2000, a fire at a Philips chip plant that supplied both Nokia and Ericsson. Nokia was on the case within days and checked daily instead of weekly; its production stayed on target. Ericsson's senior managers were briefed in early April; the company put the lost sales at USD 400m or more and left handset manufacturing the next year. (Wall Street Journal, 29 Jan 2001, 'Trial by Fire')
- **Detection time is part of recovery time.** In the time-to-recover and time-to-survive model used at Ford, a company is safe while its stock outlasts the time to recover. Hearing earlier shortens the time to recover day for day, so the same cover needs less stock. (Simchi-Levi, Schmidt and Wei, Harvard Business Review, 2014)
- **Long disruptions are regular.** Experts in four industries expect a disruption of a month or longer every 3.7 years. (McKinsey Global Institute, 2020)

## Assumptions

- Costs are built up from days and rates in the cost table: an internal day at CHF 800, an integrator day at CHF 1,400. They are our estimates for a company of Talgrat's size, not quotes.
- Today the team of six spends 5 hours a week in total on supplier news (Google Alerts, trade press), 46 weeks a year at CHF 90 an hour; the monitor replaces that reading. To confirm with a practitioner.
- Without the monitor the team acts on average 3.5 days after the official impact date (weekly review), as in eval/value.md.
- Base case: 50% of the days gained become days of supply (allocation, spot buys, re-planning), because in a shortage every customer asks the supplier at once and spare parts are scarce. The upper case uses all of them.
- The scenarios place one event that outlasts stock in year 2 of 3. A survey by the McKinsey Global Institute (2020) puts disruptions of a month or longer at one every 3.7 years; in our replay one of five disruptions between 2021 and 2025 outlasted Talgrat's stock.
- Benefits are counted at gross margin, not revenue. Lower safety stock is not counted.

## Costs

| Item | How we get there | CHF |
|---|---|---|
| MVP build (this project) | one engineer for six weeks: 30 days at CHF 800 | 24,000 |
| Pilot, 3 months in shadow mode next to the weekly review | an analyst compares it with the weekly review one day a week: 13 days at CHF 800; engineering support: 10 days at CHF 800; news feed licence for a quarter; hosting and model API for a quarter | 23,400 |
| Productization (ERP master data link, sign-on, logging) | an integrator: 30 days at CHF 1,400; internal IT and security review: 20 days at CHF 800 | 58,000 |
| **One-off total** | | **105,400** |
| Licensed news feed, per year | one licence | 15,000 |
| Owner of the inbox and the playbooks, per year | 0.1 FTE at CHF 150,000 | 15,000 |
| Hosting and model API, per year | hosting CHF 3,000; 1,000 items a day at the measured USD 0.0065 is CHF 2,000 | 5,000 |
| Review of warnings, per year | 100 a year, 10 minutes each, CHF 90 an hour | 1,500 |
| **Running total, per year** | | **36,500** |
| **Total over 3 years of running** | | **214,900** |

## Benefits, mapped to the KPIs

| KPI | What it pays for | CHF |
|---|---|---|
| Time to alert and warning time | One day of supply gained on the sole-source chip (Renesas fire: three products short) | 149,918 of gross margin a day (443,836 of revenue) |
| Time to alert, measured | 3.5 days gained on the Renesas fire against the weekly review | up to 524,712; base case 262,356 |
| Time to alert, banked | One day less buffer stock on every purchased part, CHF 177,575 of stock at 20% a year | 35,515 a year for each day |
| Warning time, measured | 64.5 days gained on the rare-earth controls; worth nothing while stock holds, the whole gap if the stop runs 120 days | up to 2,422,356 |
| Hours of news reading replaced | The team's manual watch | 20,700 a year |
| False alarms and cost per item | They keep the running cost low: no wasted reviews, a model spend under one US cent an item | in the running costs |

Not counted: expediting and penalty costs avoided, the top line kept with customers who stay supplied, and a written trail of who decided what on each warning.

## Route 1: keep the days as protection

The savings as one line, the way a CFO reads it: 3.5 days gained x CHF 149,918 of gross margin a day x 50% of the days turned into parts = CHF 262,356 for one event.

**Break-even in days:** the monitor pays for its 3-year cost of CHF 214,900 if it gains 1.4 days of supply once, on one event that outlasts stock. In the replay it gained 3.5.

The value comes only from stops that outlast stock, so how often they come decides this route.

| How often a stop outlasts stock | Expected cash after 3 years, half the days used | All days used |
|---|---|---|
| Once every 5 years (our replay: 1 of 5 disruptions in 5 years) | 5k | 162k |
| Once every 3.7 years (McKinsey Global Institute 2020, any disruption of a month or longer) | 60k | 273k |
| Break-even | once every 5.2 years | once every 10.3 years |

Read as insurance: at the replay's rate the chance of such a stop is 20% a year, 49% within 3 years and 67% within 5. The expected payout is CHF 52,471 to 104,942 a year against an all-in cost of CHF 50,933 a year, so on the fire alone this route about breaks even on half the days and is clearly positive on all of them. The survey rate is an upper bound for Talgrat, whose stock covers a month. The rare-earth case is on top: a 120-day stop would add up to CHF 2.4m of gross margin.

## Route 2: bank the days as less buffer stock

Buffer stock is there to outlast the time it takes to recover, and that time starts when the company hears of the problem. The monitor heard 2.5 to 4.5 days before the weekly review on every sudden event we replayed, so the same cover needs that much less stock. From the parts list and the bill of materials, one day of stock of every purchased part is CHF 177,575; at a carrying cost of 20% a year, each day released saves CHF 35,515 a year.

**Break-even in days of stock:** 1.4 days released pay for the monitor over 3 years with no event at all. Releasing 2 days, fewer than the smallest gain we measured, saves CHF 71,030 a year, frees CHF 355,149 of working capital once (not counted in the totals), and leaves Talgrat CHF 60,289 ahead after 3 years.

The price of this route: the days are spent. If a fire comes, the realised 1.75 days roughly make up for the 2 days of stock released, so cover is about what it is today instead of better, and against a problem that never reaches the news cover is 2 days thinner. The pilot measures the days gained on live news before any stock is released.

## Cumulative cash, CHF

| Scenario | Year 0 | Year 1 | Year 2 | Year 3 | Lowest point | Pays back |
|---|---|---|---|---|---|---|
| Nothing else changes, no stop outlasts stock | -105k | -121k | -137k | -153k | -153k | not in 3 years |
| Route 1: one Renesas-type stop in year 2, half of the days used | -105k | -121k | 125k | 110k | -121k | year 2 |
| Route 1: one Renesas-type stop in year 2, all days used | -105k | -121k | 388k | 372k | -121k | year 2 |
| Route 2: 2 days of stock released, no stop | -105k | -50k | 5k | 60k | -105k | year 2 |
| Route 2: 2 days released and one stop in year 2, half of the days used | -105k | -50k | -32k | 23k | -105k | year 3 |

Year 0 is the build, the pilot and the productization. The lowest point is what the CFO has to be ready to fund before anything comes back; before the gate after the pilot it is the build and the pilot only, CHF 47,400.

## What else Talgrat could do

| Option | Cost, CHF | What it gives |
|---|---|---|
| Change nothing | 0 | The weekly review stays; the team hears 3.5 days later on average |
| Hold more stock instead | 62,151 a year, and CHF 310,755 tied up | The same 1.75 days of cover on every part, with certainty |
| Buy a risk-monitoring platform | 14,280 to 68,000 a year and up | Alerts on a mapped supply base; the briefs against Talgrat's own stock and contracts are not included |
| The monitor | 36,500 a year, 15,800 net of the reading it replaces | Warnings, the stock and money check, and a cited draft for a person to approve |

Platform prices are list prices found on vendor comparison sites in November 2026, converted at USD 1 = CHF 0.85; a quote would be needed.

## What changes the answer

Cash after 3 years when one assumption changes and the rest stay at the base case. Route 1 with one stop in year 2; route 2 with no stop.

| Route | Assumption | Worse | Base | Better |
|---|---|---|---|---|
| 1, protection | Days gained on the event | 2.5: 35k | 3.5: 110k | 4.5: 185k |
| 1, protection | Share of the days turned into parts | 25%: -22k | 50%: 110k | 100%: 372k |
| 1, protection | Hours of news reading replaced a week | 0: 47k | 5: 110k | 10: 172k |
| 1, protection | News feed licence a year | CHF 30k: 65k | CHF 15k: 110k | CHF 5k: 140k |
| 2, stock | Carrying cost of stock a year | 10%: -46k | 20%: 60k | 30%: 167k |
| 2, stock | Days of buffer stock released | 1: -46k | 2: 60k | 3: 167k |

## Who is involved

| Role | Who | What they do |
|---|---|---|
| Sponsor | Head of supply chain | owns the budget line and the four KPI targets |
| Users | The six people in purchasing who read supplier news today | read the briefs instead of the news |
| Approver | The buyer responsible for the part | approves, edits or rejects each brief; nothing is sent without it |
| IT | ERP and identity team | the master data link, sign-on and logging in productization |
| Decision at the gate | CFO | compares the pilot's KPI results with other funding requests after three months |
| Not involved | Suppliers and carriers | the system contacts no one and places no orders |

The decision is staged: the pilot is funded first, and the productization only if the four KPI targets are met after three months.
