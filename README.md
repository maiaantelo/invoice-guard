# Invoice Guard: AI-assisted accounts payable for food manufacturing

> **Case study plus a clean-room demo.** I built this during my internship as AI & Automation Analyst Intern at Morski Brands and Penn Food Corporation. The work was part of an initiative delivered with TitleTownTech and the Microsoft AI Co-Innovation Lab. The production system and its data belong to the company and are not in this repository. Everything here was **rewritten from scratch with invented vendors, items and numbers** to show the approach.

## The problem

A growing contract food manufacturer runs Microsoft Dynamics 365 Business Central with a very small finance team. Vendor invoices arrive as emailed PDFs and are keyed and matched by hand. That leads to four expensive failure modes:

1. **Missed payables.** A vendor puts the account on credit hold and ingredients stop arriving.
2. **Duplicate payments.** The same purchase is invoiced to two sister companies, and both invoices get paid.
3. **Wrong amounts.** Quantity, price, unit-of-measure and PO-number mismatches are caught by eye, or not at all.
4. **Unknown landed cost.** The ERP holds a standard cost, but nothing says whether a price includes freight. Margins are therefore guesswork.

## The approach

An agent pipeline reads each invoice and gives the AP clerk an **APPROVE or HOLD recommendation with reasons**. **It never posts or pays anything; a person decides.**

```
email PDF ──► document extraction ──► reviewed fields ──► match PO in Business Central
                                                              │
     ┌──────────────────────────┬──────────────────────────────┼──────────────────────┐
     ▼                          ▼                              ▼                      ▼
 line checks vs RECEIPT     duplicate detection          freight / landed cost    business-rule search
 (qty, price, UoM, item)    (same no., cross-company)    (FOB vs delivered)       (RAG over approved rules)
     └──────────────────────────┴──────────────┬───────────────┴──────────────────────┘
                                               ▼
                         recommendation + exceptions for the AP clerk
```

The production prototype used Azure AI Document Intelligence for extraction, the Microsoft Agent Framework for orchestration, the Business Central API for POs and receipts, and Azure AI Search over the approved business rules. This repository reimplements the **deterministic validation core** in plain Python. That is the part that has to be exactly right, so it should not be left to an LLM.

## Rules the demo implements

| Rule | Behaviour |
|---|---|
| PO matching | Matches exact numbers, numbers missing their prefix (`1000301` → `POR1000301`), one-character typos, and a sister company's alternate PO numbers |
| Quantity | Compared with **quantity received**, not quantity ordered. A short shipment billed correctly is fine. |
| Price | Expected cost is the PO unit cost. A one-cent rounding tolerance means $14.775 billed as $14.78 is accepted. |
| Unit of measure | Converts equivalent units (lb ↔ kg ↔ a case of known weight) before comparing, so consistent conversions are not flagged |
| Item | Matched on the **vendor item number**, never on the description |
| Terms | The invoice's terms and due date override the PO's |
| Duplicates | Holds a resubmitted invoice number, or the same PO and amount billed to a different company |
| Landed cost | Reports FOB, freight and other charges separately. Adds the carrier's bill for pickup orders, and says when that bill is missing. |

## Run it

```bash
python -m invoice_guard         # reviews 7 synthetic invoices
pip install pytest && pytest -q # 10 tests
```

Sample output (full version in [docs/sample-output.md](docs/sample-output.md)):

```
### overbilled: invoice VT-0094 -> **HOLD**
- [INFO] po: Matched 1000301 to POR1000301 (number without prefix)
- [HOLD] quantity: VT-PASTE: billed 10 TOTE, received 8 (more than received)

### cross_company_duplicate: invoice PF-INT-12 -> **HOLD**
- [WARN] bill_to: Billed to Plant B but the PO belongs to Plant A
- [HOLD] duplicate: Same PO and amount already billed to Plant A as INV-7781
```

## What I learned

- **Keep money math deterministic.** LLMs are good at reading messy PDFs and explaining exceptions. They should not decide whether $14.775 equals $14.78.
- **Human in the loop by design.** The agent has read access to the ERP and drafts recommendations. Nothing is posted without a person.
- **Security of agent tools.** The prototype keeps ERP read tools apart from write tools and keeps credentials in environment variables. Emailed documents are untrusted input, so extracted values are checked against the source PDF before they are used.

Other work from the same internship, not published here because it is company code: Business Central extensions in AL (warehouse tag labels, production scheduling, inventory and coverage reports), coordinated through Azure DevOps, and a standard-operating-procedure wiki for the ERP rollout.

Author: [Maia Antelo](https://github.com/maiaantelo). MIT License (this demo only).
