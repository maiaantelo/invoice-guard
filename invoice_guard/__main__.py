"""Run every scenario and print the review the AP clerk would see.

    python -m invoice_guard
"""

from .core import review
from .scenarios import CARRIER_FREIGHT, CASE_WEIGHTS, INVOICES, ORDERS


def render(name: str, result: dict) -> str:
    lines = [f"### {name}: invoice {result['invoice']} -> **{result['decision']}**", f"PO: {result['po'] or 'none'}"]
    for issue in result["issues"]:
        lines.append(f"- [{issue.severity}] {issue.rule}: {issue.detail}")
    if result["cost"]:
        c = result["cost"]
        lines.append(f"- Cost: FOB ${c['fob']:,.2f} + freight ${c['freight']:,.2f} + other ${c['other']:,.2f} = landed ${c['landed']:,.2f}")
        lines += [f"  - {n}" for n in c["notes"]]
    return "\n".join(lines)


def main() -> None:
    history = []  # invoices received earlier, in arrival order
    for name, inv in INVOICES.items():
        print(render(name, review(inv, ORDERS, history, CARRIER_FREIGHT, CASE_WEIGHTS)), end="\n\n")
        history.append(inv)


if __name__ == "__main__":
    main()
