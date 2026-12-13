import csv
import io
import re
from decimal import ROUND_FLOOR, ROUND_HALF_UP, Decimal

from amtsbrief.documents import extract


def d(v):
    value = Decimal(str(v))
    if not value.is_finite():
        raise ValueError("Use finite numbers.")
    return value


def eur(v):
    return d(v).quantize(Decimal(".01"), rounding=ROUND_HALF_UP)


def costs(price, state, cfg, notary, registry, broker, equity):
    price, equity = d(price), d(equity)
    if price <= 2500 or equity < 0 or state not in cfg["transfer_tax_percent"]:
        raise ValueError(
            "Use an ordinary purchase above EUR 2,500, a valid state and nonnegative equity."
        )
    fees = [d(r) for r in (notary, registry, broker)]
    if any(not 0 <= r <= 20 for r in fees):
        raise ValueError("Fee assumptions must be between zero and twenty percent.")
    tax = (price * d(cfg["transfer_tax_percent"][state]) / 100).quantize(
        Decimal(1), rounding=ROUND_FLOOR
    )
    detail = {
        "Purchase price": eur(price),
        "Transfer tax estimate": tax,
        **dict(
            zip(
                ["Notary estimate", "Registry estimate", "Buyer broker fee"],
                [eur(price * r / 100) for r in fees],
            )
        ),
    }
    total = sum(detail.values())
    return detail, total, max(Decimal(0), total - equity)


def purchase_csv(price, state, cfg, notary, registry, broker, equity):
    items, total, gap = costs(price, state, cfg, notary, registry, broker, equity)
    rates = {
        "Transfer tax estimate": cfg["transfer_tax_percent"][state],
        "Notary estimate": notary,
        "Registry estimate": registry,
        "Buyer broker fee": broker,
    }
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(["Data reviewed", "Bundesland", "Component", "EUR", "Rate percent"])
    items.update({"Total": total, "Equity": eur(equity), "Financing gap": gap})
    for label, amount in items.items():
        writer.writerow(
            [cfg["last_updated"], state, label, f"{amount:.2f}", rates.get(label, "")]
        )
    return stream.getvalue()


def annuity_factor(annual_percent, years):
    r = d(annual_percent) / 1200
    if not 0 <= r <= d(30) / 1200 or not isinstance(years, int) or not 1 <= years <= 50:
        raise ValueError("Use 0–30% nominal interest and a whole term of 1–50 years.")
    n = years * 12
    return d(n) if r == 0 else (1 - (1 + r) ** (-n)) / r


def scenario(loan, budget, rate, years):
    if min(d(loan), d(budget)) < 0:
        raise ValueError("Loan and budget cannot be negative.")
    factor = annuity_factor(rate, years)
    return eur(d(loan) / factor), eur(d(budget) * factor)


def schedule(contract, cfg, leasehold=False):
    contract = eur(contract)
    if contract <= 0:
        raise ValueError("Contract price must be positive.")
    info = cfg["mabv"]
    first = eur(
        contract
        * d(info["initial_leasehold" if leasehold else "initial_ownership"])
        / 100
    )
    groups = info["remaining_groups"]
    if sum(d(rate) for _, rate in groups) != 100 or len(groups) > 6:
        raise ValueError("Invalid grouped MaBV data.")
    rest = contract - first
    rows = [("After start of earthworks (subject to all legal prerequisites)", first)]
    for label, rate in groups[:-1]:
        rows.append((label, eur(rest * d(rate) / 100)))
    rows.append((groups[-1][0], contract - sum(n for _, n in rows)))
    return rows


def facts(data):
    text = " ".join(extract(data).split())
    patterns = {
        "Price EUR": r"(?:Kaufpreis|Angebotspreis)\s*:?\s*(?:EUR\s*|€\s*)?(\d[\d.]*(?:,\d{2})?)\s*(?:EUR|€)",
        "Living area m²": r"Wohnfläche\s*:?\s*(?:ca\.\s*)?(\d+(?:,\d+)?)\s*m[²2]",
        "Plot area m²": r"Grundstücksfläche\s*:?\s*(?:ca\.\s*)?(\d[\d.]*(?:,\d+)?)\s*m[²2]",
        "Year built": r"Baujahr\s*:?\s*((?:18|19|20)\d{2})\b",
        "Energy class": r"(?:Energieeffizienzklasse|Energieklasse)\s*:?\s*(A\+|[A-H])(?=\s|$|[.,;])",
    }
    return {
        k: m[1] if (m := re.search(p, text, re.I)) else None
        for k, p in patterns.items()
    }


QUESTIONS = [
    "Which amount must come from equity, including fees and reserves?",
    "What happens at the end of the fixed-interest period? What are the prepayment and special repayment terms?",
    "Which KfW conditions and application deadlines apply before signing?",
    "What evidence confirms each construction milestone and who independently verifies it?",
    "Which energy certificate, land-register extract and planning permissions are still missing?",
]
