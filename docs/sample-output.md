### clean: invoice INV-7781 -> **APPROVE**
PO: POR1000260
- Cost: FOB $3,680.00 + freight $0.00 + other $0.00 = landed $3,680.00
  - Delivered with no freight charge: item price treated as landed

### typo_and_uom: invoice LC-5521 -> **APPROVE**
PO: POR1000287
- [INFO] po: Matched PO25957 to POR1000287 (alternate reference)
- Cost: FOB $6,450.00 + freight $412.50 + other $0.00 = landed $6,862.50
  - Carrier freight bill added to landed cost

### short_ship_rounding: invoice VT-0093 -> **APPROVE**
PO: POR1000301
- [INFO] po: Matched POR10000301 to POR1000301 (one-character typo)
- [INFO] terms: Invoice terms NET14 override PO terms NET15; use the invoice due date
- [INFO] quantity: VT-PASTE: short shipment (8 of 10) billed correctly
- Cost: FOB $118.24 + freight $0.00 + other $0.00 = landed $118.24
  - Delivered with no freight charge: item price treated as landed

### overbilled: invoice VT-0094 -> **HOLD**
PO: POR1000301
- [INFO] po: Matched 1000301 to POR1000301 (number without prefix)
- [HOLD] quantity: VT-PASTE: billed 10 TOTE, received 8 (more than received)
- Cost: FOB $147.80 + freight $0.00 + other $0.00 = landed $147.80
  - Delivered with no freight charge: item price treated as landed

### price_increase: invoice NP-3310 -> **HOLD**
PO: POR1000315
- [HOLD] price: NP-TRAY: billed 0.2400/EA, PO cost 0.2100/EA
- Cost: FOB $1,200.00 + freight $185.00 + other $0.00 = landed $1,385.00

### cross_company_duplicate: invoice PF-INT-12 -> **HOLD**
PO: POR1000260
- [WARN] bill_to: Billed to Plant B but the PO belongs to Plant A
- [HOLD] duplicate: Same PO and amount already billed to Plant A as INV-7781: possible double payment across companies
- Cost: FOB $3,680.00 + freight $0.00 + other $0.00 = landed $3,680.00
  - Delivered with no freight charge: item price treated as landed

### unknown_po: invoice XX-1 -> **HOLD**
PO: none
- [HOLD] po: No purchase order matches 'POR9999999'

