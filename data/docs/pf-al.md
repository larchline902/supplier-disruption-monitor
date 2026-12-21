---
doc_id: PF-AL
type: policy
part_family: all
effective_date: 2020-07-01
title: Allocation policy for short parts
---
Invented for the course project. Which product to protect first when a part is short, and how to ask for allocation.

## C-PF-AL-1 When this policy applies
Use this policy when confirmed supply of a part is below planned usage for the next eight weeks, or when a supplier announces allocation in writing.

## C-PF-AL-2 Ranking rule
Give the short part first to the product with the highest gross margin per unit of that part. Margin per unit of part is unit price times gross margin, divided by the quantity of the part per product along the bill of materials.

## C-PF-AL-3 Product margins
Gross margin per product unit from products.csv: P5 CHF 304, P1 CHF 204, P2 CHF 112, P3 CHF 110, P4 CHF 40.

## C-PF-AL-4 Customer commitments
A product with a written delivery commitment to a customer that carries a penalty moves up one rank for the committed quantity. Sales confirms the commitments in writing.

## C-PF-AL-5 Minimum supply
Every product with firm customer orders keeps at least 20 percent of its planned output, so key customers keep some supply.

## C-PF-AL-6 Connectors
PT16 is in all products: P1 uses 3, P2, P3 and P5 use 2 and P4 uses 1. Rank: P5, P1, P2, P3, P4.

## C-PF-AL-7 Motor control MCU
PT01 reaches P1 and P2 through PT10 and P5 through PT19, one per product. Rank: P5, P1, P2.

## C-PF-AL-8 Winding wire and bearings
PT12 per kg of wire: P1 uses 0.35 kg, P5 0.6 kg and P2 0.45 kg, so rank P1, P5, P2. PT13: P1 uses 4, P2 and P5 use 2, so rank P5, P2, P1.

## C-PF-AL-9 Single-product parts
Parts used in one product only, such as PT06 in P2, PT07 and PT18 in P5 or PT08 in P3, need no ranking. Use C-PF-AL-11 to C-PF-AL-13 for the supplier request.

## C-PF-AL-10 Check against revenue at risk
The allocation plan shows revenue at risk per product from the exposure report before and after the plan.

## C-PF-AL-11 Asking for allocation
Purchasing asks the supplier in writing for a stated weekly quantity. The request quotes the allocation clauses of that supplier's contract, for example C-S01-AL-1 to C-S01-AL-4 for PT01 or C-S19-AL-1 for PT16.

## C-PF-AL-12 Force majeure does not end allocation
If the supplier claims force majeure, the request quotes the clause that keeps allocation duties, such as C-S01-FM-4 or C-S20-FM-4, and the contractual basis, such as the 70 percent floor in C-S20-AL-1.

## C-PF-AL-13 Other site or stock
The request also asks for delivery from another site or stock under the contract, such as C-S19-AL-3 or C-S14-AL-3, and notes the answer deadline in working days.

## C-PF-AL-14 Alternative sources
Where a part has a qualified alternative, purchasing asks it at the same time to confirm its reserved capacity: S09 for PT05, S08 for PT07, S04 for PT02 and PT03, S03 for PT17, S11 for PT08, S16 for PT13.

## C-PF-AL-15 Written figures only
Only an allocated quantity received in writing under the contract is used for planning. Figures from news or calls are noted as unconfirmed.

## C-PF-AL-16 Approval
The monitor drafts the ranking, the plan and the supplier request. The head of supply chain approves the plan before any request goes out. Purchasing sends it; the monitor never contacts a supplier.

## C-PF-AL-17 Record and review
Record the plan, the approver and the supplier's answers with the event. Review the ranking each year and whenever products.csv margins change.
