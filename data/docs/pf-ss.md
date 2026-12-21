---
doc_id: PF-SS
type: policy
part_family: all
effective_date: 2020-07-01
title: Safety stock policy
---
Invented for the course project. Normal inventory cover per part, raising it in a disruption, cost and approval.

## C-PF-SS-1 Normal targets
The normal target for each part is the inventory_days value in parts.csv, measured in days of planned usage.

## C-PF-SS-2 MCUs
PT01 45 days, sole source. PT02 35 days, alternative S04 at SS06 with 12 weeks to qualify. PT04 40 days, sole source.

## C-PF-SS-3 Power semiconductors
PT03 40 days, alternative S04 at SS05 with 8 weeks to qualify. PT17 40 days, alternative S03 at SS04 with 8 weeks to qualify.

## C-PF-SS-4 Magnets
PT05 60 days, alternative S09 at SS11 with 10 weeks to qualify. PT06 50 days, sole source. PT07 55 days, alternative S08 at SS10 with 16 weeks to qualify. All three ship by sea on lane L1.

## C-PF-SS-5 Cells
PT08 40 days, alternative S11 at SS13 with 20 weeks to qualify. PT08 ships by sea on lane L2. Cells are not held above 90 days because they age in storage.

## C-PF-SS-6 PCB assemblies
PT09, PT10 and PT19 10 days and PT11 15 days, all sole source. Cover is short because the assemblies are built nearby. The MCUs inside them carry the main buffer.

## C-PF-SS-7 Wire, bearings, gears and housings
PT12 30 days, sole source. PT13 30 days, alternative S16 at SS18 with 4 weeks to qualify. PT14 30 days and PT15 25 days, both sole source.

## C-PF-SS-8 Connectors and encoders
PT16 45 days and PT18 30 days, both sole source. PT16 is in all five products.

## C-PF-SS-9 Finished goods
Finished-goods days in products.csv count towards cover, as in the exposure report: P1 20, P2 25, P3 15, P4 30, P5 20.

## C-PF-SS-10 When to raise cover
Propose a raise when an exposure report shows gap days above zero for any product, or when a confirmed event hits a sole-source part. Raise only while the supplier can still deliver.

## C-PF-SS-11 How much to raise
For a sole-source part, propose cover equal to the expected outage plus 10 days. For a part with an alternative, propose its qualification time in days plus 10 days. Example: PT07 needs 16 weeks, so 122 days instead of 55.

## C-PF-SS-12 Sea lane events
When lane L1 or L2 must route via the Cape, add the 12 extra transit days to every part on that lane until the normal route is back.

## C-PF-SS-13 Holding cost
Holding cost is 20 percent of stock value per year. Extra stock value is extra days times daily usage times unit cost. The proposal states the extra value and the cost per week.

## C-PF-SS-14 Cost examples
PT16: 30 extra days is about 91,700 parts, CHF 55,000 of stock, about CHF 210 per week. PT07: 67 extra days for P5 is about 8,260 sets, CHF 454,000 of stock, about CHF 1,750 per week.

## C-PF-SS-15 Approval
The monitor drafts the proposal with the exposure report. The head of supply chain approves each raise. Above CHF 250,000 of extra stock the CFO also approves. Purchasing places any order; the monitor never does.

## C-PF-SS-16 Return to normal
Lower the target once the supplier confirms normal output in writing or allocation has ended. Run the stock down through normal use, not by cancelling orders.

## C-PF-SS-17 Review
Planning reviews all targets every six months and after each closed disruption. A changed target is recorded with the reason and the approver.
