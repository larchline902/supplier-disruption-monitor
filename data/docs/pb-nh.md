---
doc_id: PB-NH
type: playbook
part_family: all
effective_date: 2020-07-01
title: Mitigation playbook for a natural hazard at a supplier region
---
Invented for the course project. Applies when triage reports a natural_hazard (storm, flood, earthquake, power grid failure) near a supplier site. The monitor drafts the note; the supply chain team decides and acts.

## C-PB-NH-1 Confirm the event: impact, not forecast
A warning or forecast is a watch case. Confirm that the hazard reached the site from the supplier's notice, a utility or an authority. Record the source and its publication time.

## C-PB-NH-2 Confirm the event: all sites in the region
One hazard often hits several sites. Match the region and city in supplier_sites.csv and list every site hit, for example both Austin sites SS02 and SS03, or the Bavarian sites SS14, SS17 and SS22.

## C-PB-NH-3 Power and utilities
For a storm or grid failure, record when power, water and gas were cut and when the utility expects to restore them. A fab cannot start its restart until power is stable.

## C-PB-NH-4 Fab restart time
After an uncontrolled power loss, a wafer fab must clean, check and requalify its tools, and wafers in process are often scrapped. Unless the supplier says otherwise, plan six weeks from power restoration to first shipments, and full output some weeks later.

## C-PB-NH-5 Earthquake and flood
After an earthquake, purchasing asks the supplier whether buildings and tools passed inspection and whether aftershocks are expected. After a flood, it asks about water damage to stock and about road access. Check whether the inbound lane is also hit.

## C-PB-NH-6 Measure the exposure
Run the exposure report with every site hit and the planned outage. Take cover days, gap days and revenue at risk per product, unrounded. For the Austin sites at 120 days, the report gives a gap of 24 days for P3 and 35 days for P4.

## C-PB-NH-7 Escalate
If any product has a gap, escalate to the head of supply chain the same working day. Otherwise record a watch case with a review date when power is due back.

## C-PB-NH-8 Option: force majeure and allocation
Check whether the supplier sent the force majeure notice within the period in its contract. Propose that purchasing asks for our allocated quantity under the allocation clause, quoting the clause ID.

## C-PB-NH-9 Option: alternative source
Compare the alternative's qualification time with the gap. PT02 can move to S04 at Crolles (SS06) in 12 weeks; PT04 has no alternative. Check that the alternative site is outside the hazard area.

## C-PB-NH-10 Option: stock and demand side
Propose a temporary increase of inventory days once the supplier ships again. If a gap remains, propose which product to protect first, ranked by margin and customer commitments.

## C-PB-NH-11 Approval
The head of supply chain, or a deputy named in the case, approves, edits or rejects the note and records the reason. Only people act on the decision.

## C-PB-NH-12 Update and close
Update the case at power restoration, at restart and at full output. Close it when shipments are back to plan, and record lessons within 30 days.
