---
doc_id: PB-OT
type: playbook
part_family: all
effective_date: 2020-07-01
title: Mitigation playbook for other events at a supplier
---
Invented for the course project. Applies when triage reports an event of type other, such as a quality escape, a recall or pandemic measures, or any relevant event no other playbook covers. The monitor drafts the note; the supply chain team and quality decide and act.

## C-PB-OT-1 Choose the right playbook
First check whether a specific playbook fits: PB-SI site incident, PB-NH natural hazard, PB-LS sea lane, PB-LA air or road lane, PB-TP trade policy, PB-LB labour, PB-FN financial, PB-CY cyberattack or IT outage. Use this playbook only when none fits.

## C-PB-OT-2 Confirm the event
Confirm the event from the supplier, an authority, a recall notice or two independent reports. Record the source, its time and the supplier, site and part IDs. If no site or part we buy is named, keep the case at watch.

## C-PB-OT-3 Low confidence
If the effect on supply is unclear, flag low confidence and say what is missing. Do not invent an outage. Review after seven days.

## C-PB-OT-4 Quality escape: block stock
When a supplier reports a defect in shipped parts, or incoming inspection finds one, quality blocks the affected lots in stock and in transit. Blocked lots count as unavailable until released.

## C-PB-OT-5 Quality escape: measure
Run the exposure report with the supplier or site hit and an outage equal to the days until good lots arrive. Blocked stock lowers real cover below the inventory days in parts.csv; state the days of good stock left. A defect in PT16 connectors from S19 touches all five products.

## C-PB-OT-6 Recall
If defective parts may be in shipped products, the head of quality decides on a recall with legal. The monitor lists the products containing the part. It never drafts notices to customers or authorities.

## C-PB-OT-7 Pandemic measures
For lockdowns, ordered plant closures or border checks, list the sites and lanes in the region. One measure can hit several suppliers: a closure in China hits SS07, SS08, SS09 and SS13. Run the report with all of them and the stated duration plus two weeks to restart.

## C-PB-OT-8 Measure the exposure
Take cover days, gap days and revenue at risk per product, unrounded. With no gap, record the case as watch. If a sole-source part is stopped, escalate the same working day.

## C-PB-OT-9 Options: supply side
Propose asking for allocation under the contract's allocation clause, quoting its ID. If the part has an alternative, compare its qualification weeks with the gap days. If the supplier can ship from another site or stock, propose more inventory days with the holding cost.

## C-PB-OT-10 Options: demand side
If a gap remains, propose which product to protect first, ranked by margin and customer commitments, and list orders that may slip.

## C-PB-OT-11 Approval
The head of supply chain, or a named deputy, approves, edits or rejects the note. Blocked lots, releases and recalls also need the head of quality. Only people act; nobody contacts a supplier on the draft alone.

## C-PB-OT-12 Update and close
Update the case when the supplier reports a cause, a fix or new lots. Close it when supply is back to plan and blocked stock is released or scrapped. If such events recur, propose a dedicated playbook.
