# Questions we should all be able to answer

For the check-ins, and for 16 Dec if we are picked to present. Each answer is two or three sentences with the number behind it and the file to open. Say it in your own words; the numbers have to stay.

## The business case

**Is it profitable?**
It breaks even at about a day and a half of earlier warning, and we measured 2.5 to 4.5 days on every sudden event. Talgrat can use those days once. Banked as two days less buffer stock, it is CHF 60k ahead after three years with no event at all; kept as extra cover, one stop like the Renesas fire leaves it CHF 110k ahead. If it changes nothing and nothing happens, it is CHF 153k down, and that is the most it can lose (`eval/business_case.md`).

**Why would hearing three days earlier let you hold less stock?**
Buffer stock is there to outlast the time it takes to recover, and that clock starts when you hear of the problem. Hear two days earlier and the same cover needs two days less stock. This is the time-to-recover and time-to-survive logic used at Ford (Simchi-Levi, 2014). One day of stock of every part Talgrat buys is CHF 178k, which costs CHF 36k a year to hold at 20%.

**What is the catch with the stock route?**
The days are spent. If a fire comes, the monitor's days make up for the stock released, so cover is about what it is today instead of better. Against a problem that never reaches the news, cover is two days thinner. That is why the pilot measures the days on live news before any stock is released.

**Would Renesas not simply call its customers?**
In the 2000 Philips fire both Nokia and Ericsson were called three days later and told it would take a week. Nokia had already seen it in its own numbers, checked daily instead of weekly and kept producing; Ericsson's managers were briefed in early April and the company lost at least USD 400m of sales (Wall Street Journal, 29 Jan 2001). And nobody calls about an export ban or a blocked canal: on the rare-earth controls the monitor was 61 days ahead of the first plant stops.

**Why count only half of the days?**
In a shortage every customer asks the supplier at once and spare parts are scarce, so not every day of notice becomes a day of supply. Half is our assumption; at a quarter the fire route is CHF 22k short after three years, at all days it is CHF 372k ahead. The table "What changes the answer" in the business case shows both.

**One fire in five years is thin evidence.**
Yes, and that is why the stock route does not need a fire. For the fire route, break-even is one such stop every 5.2 years; our replay had one in five years, and McKinsey's experts expect a disruption of a month or longer every 3.7 years, which is an upper bound for a company with a month of stock.

**Are the costs realistic?**
They are built from days and rates, not round numbers: an internal day at CHF 800, an integrator day at CHF 1,400, a news feed at CHF 15k a year, a tenth of a person to own the inbox. With the feed at CHF 30k a year the fire route is still CHF 65k ahead. The model itself costs under one US cent per story, measured.

**Why not buy a risk-monitoring platform?**
Those list from about CHF 14k to 68k a year and up, and they send alerts on a mapped supply base. They do not work out the days of stock and the sales at risk from Talgrat's own data, or quote Talgrat's contracts in a draft for a person to approve.

**Who pays, who uses it, who decides?**
The head of supply chain sponsors it and owns the four KPI targets. The six buyers who read supplier news today use it, and the buyer responsible for a part approves each brief. The CFO decides after the three-month pilot; before that gate the money at risk is the build and the pilot, CHF 47k.

## The evaluation

**Is it overfitted to your five disruptions?**
Three of the five were held back and run once: F1 0.94, no false alarm. After the freeze we ran 65 fresh stories from autumn 2025 with labels committed before the run: F1 0.94 again, no false alarm on 27 near-misses including the Nexperia crisis. Rewording all 187 stories left 95% of the decisions unchanged (`eval/robustness.md`).

**It missed two of its targets.**
The Texas storm: the first news naming our suppliers appeared two days after the shutdown, and the monitor warned that day; it cannot be faster than the news. The Red Sea: the story of the day Maersk paused is a worked example in the prompt, so it is left out of the score and the first scored warning is a day later.

**Where is it weak?**
Linking ports to our sea routes. On the fresh stories it raised two of the four strike warnings we expected, because the route patterns know Suez and the Red Sea and not Rotterdam, Shanghai or Ningbo. We saw this before the run and left it, because fixing it then would have been tuning to the test.

**Your labels were checked by a model.**
Yes, and we say so. Each item was labelled, labelled again blind by a second pass, and settled by a third where the two differed; agreement on relevance is 96%. A person can still check any of them, and a changed label is rescored from the recorded outputs with no model call.

**Did it run on anything current?**
Seven real stories from 4 to 16 Nov 2026 around China's rare-earth deadline, with what we expected written down first. It recognised all five that concern our magnet suppliers, ignored two look-alikes and raised no false alarm. It kept the story of 9 Nov at watch level where we expected a warning; the extension came the same day (`eval/live.md`).

## The technology

**This is an agentic AI course. Where is the agent?**
We started from a fixed workflow and made a step agentic only where it has to choose: one agent with four read-only tools works out which parts are hit and what is at stake, inside a budget of eight requests. We also built a follow-up agent that searches earlier news when the first read is unsure, measured it, and left it off because it changed nothing (`eval/agentic.md`).

**Why does the model never write a supplier ID?**
It names companies and places; plain code maps the names to our suppliers, factories and routes. So it cannot invent an ID, and look-alikes such as Samsung Electronics for Samsung SDI are handled by rules we can test.

**How is the money figure worked out?**
By code, not by the model: stock on hand along the bill of materials against the length of the stop gives the days short, times the daily sales of the products that run out. For the Renesas fire that is 45 days short and CHF 19.6m of sales at risk (`docs/data.md`).

**What if the news tells the model to do something?**
News is treated as untrusted text. We planted ten stories with instructions hidden in them and none changed the outcome. The tools only read, the system cannot order or contact anyone, and a person approves every brief.

**What does it cost to run?**
USD 0.0036 to 0.0065 per story, all models included: the small model reads and checks, the larger one writes the brief. The whole project used about USD 8 of model calls.

**What would you do next?**
Teach the route linking the port names, have a person check a sample of labels, and run the three-month pilot next to the weekly review with the four targets as the rule for stopping.
