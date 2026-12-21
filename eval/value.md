# Business value per disruption (plan 6b)

Warning days times revenue per day at risk, against the cost of the alerts. The frozen system (prompt v2, whole pipeline): D1 and D4 from the dev run, D2, D3 and D5 from the one final test run. Method and code: `eval/value.py`. Alert counts here include the two worked-example items (D1-002, D4-002) that the scored results leave out, so D1 shows 19 and D4 5 where `eval/results/dev_v2.md` shows 18 and 4.

Assumptions:

- Without the monitor the team reads supplier news in a weekly review, so it acts on average 3.5 days after the official impact date.
- An analyst spends 10 minutes per alert (read, check, approve or reject) at CHF 90 per hour, loaded.
- USD 1 = CHF 0.85.
- Each day of notice can be turned into a day of supply (allocation request, spot buy, re-planning) up to the gap; the value is therefore an upper bound, shown at revenue and at gross margin.

| Disruption | First alert | Official impact | Warning days | Days gained | Products short (longest gap) | Revenue per day at risk (CHF) | Value of days gained, revenue / margin (CHF) | Alerts | Cost, API + analyst (CHF) |
|---|---|---|---|---|---|---|---|---|---|
| D1 | 2021-03-19 | 2021-03-19 | 0 | 3.5 | P1, P2, P5 (45 days) | 0.4m | 1.6m / 0.5m | 19 | 0.34 + 285 |
| D4 | 2023-12-16 | 2023-12-15 | -1 | 2.5 | none, cover holds | 0 | 0 / 0 | 5 | 0.10 + 75 |
| D2 | 2021-03-23 | 2021-03-24 | 1 | 4.5 | none, cover holds | 0 | 0 / 0 | 2 | 0.05 + 30 |
| D3 | 2021-02-17 | 2021-02-17 | 0 | 3.5 | none, cover holds | 0 | 0 / 0 | 8 | 0.17 + 120 |
| D5 | 2025-04-04 | 2025-06-04 | 61 | 64.5 | none, cover holds | 0 | 0 / 0 | 4 | 0.08 + 60 |

Across the five disruptions: value of the days gained CHF 1.6m at revenue, CHF 0.5m at gross margin, against CHF 571 of API spend and analyst time for every item and alert of those disruptions.

Reading the table: where cover absorbs the event (a reroute adds 12 days, every part has more cover), the value of early notice is not avoided lost sales but a calm, documented decision, and the table shows 0. The value sits in the site and commodity events whose outage exceeds cover. The numbers are an upper bound on a fictional company; they show the order of magnitude, not a forecast.

## Scenario: a longer outage

The alerts above value each event with the outage the exposure agent read from the news at the time (30 to 60 days for the rare-earth controls, which stays inside cover). If the outage had run longer, the same exposure rules (`src/sdm/exposure.py`, with qualified alternatives capping the outage after their qualification time) give:

| Disruption | Outage (days) | Days gained | Products short (longest gap) | Revenue per day at risk (CHF) | Value of days gained, revenue / margin (CHF) | Revenue at risk without action (CHF) |
|---|---|---|---|---|---|---|
| D1 | 90 | 3.5 | P1, P2, P5 (15 days) | 0.4m | 1.6m / 0.5m | 6.2m |
| D1 | 120 | 3.5 | P1, P2, P5 (45 days) | 0.4m | 1.6m / 0.5m | 19.6m |
| D3 | 90 | 3.5 | P3, P4 (24 days) | 0.2m | 0.7m / 0.2m | 4.4m |
| D3 | 120 | 3.5 | P3, P4 (35 days) | 0.2m | 0.7m / 0.2m | 5.6m |
| D5 | 90 | 64.5 | P2, P5 (15 days) | 0.2m | 2.7m / 0.9m | 2.7m |
| D5 | 120 | 64.5 | P2, P5 (45 days) | 0.2m | 7.3m / 2.4m | 7.3m |

With the rare-earth controls, 64.5 days gained cover the whole gap of a 120-day stop: the monitor's warning is worth the full revenue at risk, if the team uses it to qualify the second magnet sources and build stock. For the sudden events the gain is little more than the manual reading lag: 3.5 to 4.5 days.
