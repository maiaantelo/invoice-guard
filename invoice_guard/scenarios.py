"""Synthetic scenarios. Every vendor, item and number here is invented."""

from datetime import date

from .core import Invoice, InvoiceLine, POLine, PurchaseOrder

ORDERS = [
    PurchaseOrder("POR1000260", "Prairie Flour Co.", "Plant A", "DELIVERED", "NET30",
                  [POLine("PF-50", "Bread flour 50 lb", 200, 200, 18.40, "BAG")]),
    PurchaseOrder("POR1000287", "Lakeside Cheese", "Plant B", "PICKUP", "NET30",
                  [POLine("LC-CHED", "Cheddar shred", 1000, 1000, 6.45, "LB")], alternate_refs=["PO25957"]),
    PurchaseOrder("POR1000301", "Valley Tomato", "Plant A", "DELIVERED", "NET15",
                  [POLine("VT-PASTE", "Tomato paste tote", 10, 8, 14.775, "TOTE")]),
    PurchaseOrder("POR1000315", "Northern Packaging", "Plant A", "DELIVERED", "NET30",
                  [POLine("NP-TRAY", "Meal tray", 5000, 5000, 0.21, "EA")], has_freight_charge=True),
]

CASE_WEIGHTS = {"CASE22": 22.0}  # a 22 lb case of shredded cheese

INVOICES = {
    "clean": Invoice("INV-7781", "Prairie Flour Co.", "Plant A", date(2026, 11, 2), "POR1000260", "NET30",
                     [InvoiceLine("PF-50", 200, 18.40, "BAG")]),
    "typo_and_uom": Invoice("LC-5521", "Lakeside Cheese", "Plant B", date(2026, 11, 4), "PO25957", "NET30",
                            [InvoiceLine("LC-CHED", 1000 / 22, 6.45 * 22, "CASE22")]),
    "short_ship_rounding": Invoice("VT-0093", "Valley Tomato", "Plant A", date(2026, 11, 6), "POR10000301", "NET14",
                                   [InvoiceLine("VT-PASTE", 8, 14.78, "TOTE")]),
    "overbilled": Invoice("VT-0094", "Valley Tomato", "Plant A", date(2026, 11, 7), "1000301", "NET15",
                          [InvoiceLine("VT-PASTE", 10, 14.78, "TOTE")]),
    "price_increase": Invoice("NP-3310", "Northern Packaging", "Plant A", date(2026, 11, 8), "POR1000315", "NET30",
                              [InvoiceLine("NP-TRAY", 5000, 0.24, "EA"), InvoiceLine("FRT", 1, 185.00, "EA", "FREIGHT")]),
    "cross_company_duplicate": Invoice("PF-INT-12", "Prairie Flour Co.", "Plant B", date(2026, 11, 9), "POR1000260", "NET30",
                                       [InvoiceLine("PF-50", 200, 18.40, "BAG")]),
    "unknown_po": Invoice("XX-1", "Prairie Flour Co.", "Plant A", date(2026, 11, 10), "POR9999999", "NET30",
                          [InvoiceLine("PF-50", 10, 18.40, "BAG")]),
}

CARRIER_FREIGHT = {"POR1000287": 412.50}  # weekly carrier manifest, keyed by PO
