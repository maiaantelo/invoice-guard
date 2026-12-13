"""Accounts-payable invoice validation: match an invoice to its purchase order
and receipt, check every line, detect duplicates and work out landed cost.

The agent recommends APPROVE or HOLD with reasons. It never posts or pays:
a person makes the final call.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date

# ---------------------------------------------------------------- data model


@dataclass
class POLine:
    vendor_item_no: str
    description: str
    qty_ordered: float
    qty_received: float
    unit_cost: float
    uom: str


@dataclass
class PurchaseOrder:
    number: str
    vendor: str
    company: str
    shipment_method: str  # DELIVERED | PICKUP
    payment_terms: str
    lines: list[POLine]
    alternate_refs: list[str] = field(default_factory=list)
    has_freight_charge: bool = False


@dataclass
class InvoiceLine:
    vendor_item_no: str
    qty: float
    unit_price: float
    uom: str
    kind: str = "ITEM"  # ITEM | FREIGHT | PALLET


@dataclass
class Invoice:
    number: str
    vendor: str
    bill_to: str
    invoice_date: date
    po_reference: str
    terms: str
    lines: list[InvoiceLine]

    @property
    def total(self) -> float:
        return round(sum(l.qty * l.unit_price for l in self.lines), 2)


@dataclass
class Issue:
    severity: str  # HOLD | WARN | INFO
    rule: str
    detail: str


# ---------------------------------------------------------------- PO matching

def _digits(ref: str) -> str:
    return re.sub(r"\D", "", ref).lstrip("0")


def _edit_distance(a: str, b: str) -> int:
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def match_po(reference: str, orders: list[PurchaseOrder]) -> tuple[PurchaseOrder | None, str]:
    """Find the PO an invoice points to, tolerating missing prefixes, a one-digit typo
    and alternate numbers used by a sister company. Returns (po, how_matched)."""
    ref = reference.strip().upper()
    for po in orders:
        if ref == po.number.upper():
            return po, "exact"
    for po in orders:
        if _digits(ref) and _digits(ref) == _digits(po.number):
            return po, "number without prefix"
    for po in orders:
        if any(ref == a.upper() or _digits(ref) == _digits(a) for a in po.alternate_refs):
            return po, "alternate reference"
    close = [po for po in orders if _edit_distance(_digits(ref), _digits(po.number)) == 1]
    if len(close) == 1:
        return close[0], "one-character typo"
    return None, "not found"


# ---------------------------------------------------------------- units

TO_LB = {"LB": 1.0, "KG": 2.20462, "OZ": 1 / 16}


def convert_price(price: float, from_uom: str, to_uom: str, case_weight_lb: dict[str, float] | None = None) -> float | None:
    """Convert a unit price between weight units, or between weight and a case of known weight."""
    f, t = from_uom.upper(), to_uom.upper()
    if f == t:
        return price
    weights = dict(TO_LB)
    weights.update({k.upper(): v for k, v in (case_weight_lb or {}).items()})
    if f in weights and t in weights:
        return price * weights[t] / weights[f]
    return None


# ---------------------------------------------------------------- validation

PRICE_TOLERANCE = 0.01  # dollars per unit: covers $14.775 billed as $14.78


def validate(invoice: Invoice, po: PurchaseOrder, case_weights: dict[str, float] | None = None) -> list[Issue]:
    """Check each invoice line against the PO and what was actually received."""
    issues: list[Issue] = []
    if invoice.vendor != po.vendor:
        issues.append(Issue("HOLD", "vendor", f"Invoice vendor {invoice.vendor} differs from PO vendor {po.vendor}"))
    if invoice.bill_to != po.company:
        issues.append(Issue("WARN", "bill_to", f"Billed to {invoice.bill_to} but the PO belongs to {po.company}"))
    if invoice.terms != po.payment_terms:
        issues.append(Issue("INFO", "terms", f"Invoice terms {invoice.terms} override PO terms {po.payment_terms}; use the invoice due date"))

    by_item = {l.vendor_item_no: l for l in po.lines}
    for line in invoice.lines:
        if line.kind != "ITEM":
            if line.kind == "FREIGHT" and not po.has_freight_charge and po.shipment_method == "DELIVERED":
                issues.append(Issue("WARN", "charges", f"Freight billed ({line.qty * line.unit_price:.2f}) but the PO has no freight charge"))
            continue
        pol = by_item.get(line.vendor_item_no)
        if pol is None:
            issues.append(Issue("HOLD", "item", f"Item {line.vendor_item_no} is not on PO {po.number} (matched on vendor item no., not description)"))
            continue
        price = convert_price(line.unit_price, line.uom, pol.uom, case_weights)
        qty = line.qty if line.uom == pol.uom else (line.qty * line.unit_price / price if price else None)
        if price is None or qty is None:
            issues.append(Issue("HOLD", "uom", f"{line.vendor_item_no}: cannot convert {line.uom} to {pol.uom}"))
            continue
        if abs(price - pol.unit_cost) > PRICE_TOLERANCE:
            issues.append(Issue("HOLD", "price", f"{line.vendor_item_no}: billed {price:.4f}/{pol.uom}, PO cost {pol.unit_cost:.4f}/{pol.uom}"))
        if abs(qty - pol.qty_received) > 0.01:
            word = "more" if qty > pol.qty_received else "less"
            issues.append(Issue("HOLD", "quantity", f"{line.vendor_item_no}: billed {qty:g} {pol.uom}, received {pol.qty_received:g} ({word} than received)"))
        elif pol.qty_received < pol.qty_ordered:
            issues.append(Issue("INFO", "quantity", f"{line.vendor_item_no}: short shipment ({pol.qty_received:g} of {pol.qty_ordered:g}) billed correctly"))
    return issues


# ---------------------------------------------------------------- duplicates

def find_duplicates(invoice: Invoice, history: list[Invoice]) -> list[Issue]:
    """Flag invoices already seen, and the same goods billed to a sister company."""
    issues = []
    for old in history:
        if old is invoice:
            continue
        if old.vendor == invoice.vendor and old.number == invoice.number:
            issues.append(Issue("HOLD", "duplicate", f"Invoice {invoice.number} was already received on {old.invoice_date}"))
        elif old.total == invoice.total and old.po_reference == invoice.po_reference and old.bill_to != invoice.bill_to:
            issues.append(Issue("HOLD", "duplicate", f"Same PO and amount already billed to {old.bill_to} as {old.number}: possible double payment across companies"))
        elif old.vendor == invoice.vendor and old.total == invoice.total and old.invoice_date == invoice.invoice_date:
            issues.append(Issue("WARN", "duplicate", f"Same vendor, amount and date as {old.number}; confirm both are real"))
    return issues


# ---------------------------------------------------------------- landed cost

def landed_cost(invoice: Invoice, po: PurchaseOrder, carrier_freight: float | None = None) -> dict:
    """Split cost into FOB product, freight and other charges, and report landed cost."""
    product = sum(l.qty * l.unit_price for l in invoice.lines if l.kind == "ITEM")
    freight = sum(l.qty * l.unit_price for l in invoice.lines if l.kind == "FREIGHT")
    other = sum(l.qty * l.unit_price for l in invoice.lines if l.kind == "PALLET")
    notes = []
    if po.shipment_method == "PICKUP":
        if carrier_freight is None:
            notes.append("Pickup PO but no carrier freight bill found yet: landed cost is incomplete")
        else:
            freight += carrier_freight
            notes.append("Carrier freight bill added to landed cost")
    elif po.shipment_method == "DELIVERED" and not po.has_freight_charge and freight == 0:
        notes.append("Delivered with no freight charge: item price treated as landed")
    return {"fob": round(product, 2), "freight": round(freight, 2), "other": round(other, 2), "landed": round(product + freight + other, 2), "notes": notes}


# ---------------------------------------------------------------- orchestration

def review(invoice: Invoice, orders: list[PurchaseOrder], history: list[Invoice], carrier_freight: dict[str, float] | None = None, case_weights: dict[str, float] | None = None) -> dict:
    """Run every check and return a recommendation for the AP clerk."""
    po, how = match_po(invoice.po_reference, orders)
    issues: list[Issue] = []
    cost = None
    if po is None:
        issues.append(Issue("HOLD", "po", f"No purchase order matches '{invoice.po_reference}'"))
    else:
        if how != "exact":
            issues.append(Issue("INFO", "po", f"Matched {invoice.po_reference} to {po.number} ({how})"))
        issues += validate(invoice, po, case_weights)
        cost = landed_cost(invoice, po, (carrier_freight or {}).get(po.number))
    issues += find_duplicates(invoice, history)
    decision = "HOLD" if any(i.severity == "HOLD" for i in issues) else "APPROVE"
    return {"invoice": invoice.number, "po": po.number if po else None, "decision": decision, "issues": issues, "cost": cost}
