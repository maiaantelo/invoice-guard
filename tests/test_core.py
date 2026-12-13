from datetime import date

from invoice_guard.core import Invoice, InvoiceLine, convert_price, landed_cost, match_po, review
from invoice_guard.scenarios import CARRIER_FREIGHT, CASE_WEIGHTS, INVOICES, ORDERS


def run(name, history=()):
    return review(INVOICES[name], ORDERS, list(history), CARRIER_FREIGHT, CASE_WEIGHTS)


def rules(result):
    return {(i.severity, i.rule) for i in result["issues"]}


def test_po_matching_variants():
    assert match_po("POR1000260", ORDERS)[1] == "exact"
    assert match_po("1000260", ORDERS)[1] == "number without prefix"
    assert match_po("PO25957", ORDERS)[0].number == "POR1000287"
    assert match_po("POR10000260", ORDERS)[1] == "one-character typo"
    assert match_po("POR9999999", ORDERS)[0] is None


def test_uom_conversion():
    assert abs(convert_price(6.45, "LB", "CASE22", CASE_WEIGHTS) - 141.90) < 0.01
    assert abs(convert_price(1.0, "KG", "LB") - 1 / 2.20462) < 1e-6
    assert convert_price(1.0, "EA", "LB") is None


def test_clean_invoice_is_approved():
    assert run("clean")["decision"] == "APPROVE"


def test_consistent_uom_and_alternate_po_is_not_flagged():
    r = run("typo_and_uom")
    assert r["decision"] == "APPROVE" and r["cost"]["freight"] == 412.50


def test_short_shipment_and_rounding_are_accepted():
    r = run("short_ship_rounding")
    assert r["decision"] == "APPROVE"
    assert ("INFO", "terms") in rules(r)  # invoice terms override the PO


def test_billing_more_than_received_is_held():
    assert ("HOLD", "quantity") in rules(run("overbilled"))


def test_price_increase_is_held():
    assert ("HOLD", "price") in rules(run("price_increase"))


def test_cross_company_duplicate_is_held():
    r = run("cross_company_duplicate", history=[INVOICES["clean"]])
    assert ("HOLD", "duplicate") in rules(r)


def test_resubmitted_invoice_number_is_held():
    again = Invoice("INV-7781", "Prairie Flour Co.", "Plant A", date(2026, 12, 1), "POR1000260", "NET30", [InvoiceLine("PF-50", 200, 18.40, "BAG")])
    assert ("HOLD", "duplicate") in rules(review(again, ORDERS, [INVOICES["clean"]]))


def test_pickup_without_freight_bill_is_incomplete():
    po = match_po("POR1000287", ORDERS)[0]
    cost = landed_cost(INVOICES["typo_and_uom"], po, None)
    assert "incomplete" in cost["notes"][0]
