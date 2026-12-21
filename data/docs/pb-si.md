---
doc_id: PB-SI
type: playbook
part_family: all
effective_date: 2020-07-01
title: Mitigation playbook for a site incident at a supplier
---
Invented for the course project. Applies when triage reports a site_incident (fire, explosion, accident) at a supplier site in data/company/supplier_sites.csv. The monitor drafts the note; the supply chain team decides and acts. Nobody contacts a supplier or places an order on the basis of the draft alone.

## C-PB-SI-1 Confirm the event: source
Confirm the incident from a primary source: the supplier's own notice, an authority, or two independent news reports. Record the source and the time it was published.

## C-PB-SI-2 Confirm the event: site and parts
Name the affected site ID, the parts made there and whether each part is sole source. Use the exposure report, not memory.

## C-PB-SI-3 Confirm the event: damage
Record what the supplier says about the damage: which buildings or lines are hit, whether clean rooms or tools are affected, and whether finished stock survived. A fire in a wafer fab clean room usually stops output for months, even when the building stands.

## C-PB-SI-4 Confirm the event: restart
Note what the supplier says about restart: a date, a range, or nothing. If nothing is said, plan with the longest outage in the exposure report and say so.

## C-PB-SI-5 Measure the exposure
Take cover days, gap days and revenue at risk per product from the exposure report. Do not round them in the note.

## C-PB-SI-6 No gap: watch
If no product has a gap, record the case as watch and set a review date seven days later.

## C-PB-SI-7 Gap or sole source: escalate
If any product has a gap, or the part is sole source with no restart date, escalate to the head of supply chain the same working day.

## C-PB-SI-8 Option: allocation
Propose that purchasing asks the supplier to confirm our allocation under the contract's allocation clause. Quote the clause ID in the draft.

## C-PB-SI-9 Option: alternative source
If the part has a qualified alternative, compare its qualification time in weeks with the gap days. Propose qualification only if the gap is longer than the qualification time.

## C-PB-SI-10 Option: other site or stock
If the supplier can ship from another of its sites or from stock, propose a temporary increase of inventory days for the part, with the cost of holding it.

## C-PB-SI-11 Option: demand side
If a gap remains, propose which product to protect first, ranked by margin and customer commitments, and list the orders that may slip.

## C-PB-SI-12 Approval
The head of supply chain, or a deputy named in the case, approves, edits or rejects the note. The approval, the chosen option and the reason are stored with the case. Only people act on the decision.

## C-PB-SI-13 Update and close
Update the case when the supplier reports restart, partial capacity or full recovery. Close the case when shipments are back to plan.

## C-PB-SI-14 Lessons learned
Within 30 days of closing, record what the monitor flagged, when, and what the team would change next time.
