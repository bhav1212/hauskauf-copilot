import io
import json
from decimal import Decimal
from pathlib import Path

import pytest
from reportlab.pdfgen.canvas import Canvas

from kaufplan import costs, facts, remaining_principal, scenario, schedule

CFG = json.loads((Path(__file__).parents[1] / "config/germany.json").read_text())


def test_state_tax_costs_and_equity_gap():
    parts, total, gap = costs(350000, "Bremen", CFG, 1.5, 0.5, 0, 70000)
    assert parts["Transfer tax estimate"] == 19250 and total == 376250 and gap == 306250
    assert costs(350000, "Bayern", CFG, 0, 0, 0, 500000)[2] == 0


def test_annuity_inverse_and_zero_rate():
    assert scenario(120000, 1000, 0, 10) == (1000, 120000)
    pay, _ = scenario(240000, 1000, 4, 25)
    _, cap = scenario(0, pay, 4, 25)
    assert abs(cap - 240000) < 1
    with pytest.raises(ValueError):
        scenario(1, 1, -1, 20)


@pytest.mark.parametrize("lease,initial", [(False, 30), (True, 20)])
def test_grouped_mabv_uses_remaining_base_and_closes_to_cent(lease, initial):
    rows = schedule("333333.33", CFG, lease)
    assert len(rows) == 7 and sum(v for _, v in rows) == Decimal("333333.33")
    assert abs(rows[0][1] - Decimal("333333.33") * initial / 100) < Decimal(".01")
    assert abs(
        rows[1][1] - (Decimal("333333.33") - rows[0][1]) * Decimal(".40")
    ) < Decimal(".01")


def test_local_pdf_facts_do_not_invent_missing_values():
    buf = io.BytesIO()
    doc = Canvas(buf)
    doc.drawString(
        40, 700, "Kaufpreis: 310.000 EUR   Wohnfläche: 90 m²   Energieklasse: A+"
    )
    doc.save()
    result = facts(buf.getvalue())
    assert (
        result["Price EUR"] == "310.000"
        and result["Living area m²"] == "90"
        and result["Energy class"] == "A+"
    )
    assert result["Plot area m²"] is None and result["Year built"] is None


def test_fixed_period_balance():
    assert remaining_principal(300000, 0, 25, 10) == Decimal("180000.00")
    assert remaining_principal(300000, 4, 25, 25) == 0
    assert remaining_principal(0, 4, 25, 10) == 0
    # Independently amortize a two-year loan one month at a time.
    rate = Decimal("0.01")
    balance = Decimal(12000)
    payment = balance * rate / (1 - (1 + rate) ** -24)
    for _ in range(12):
        balance = balance * (1 + rate) - payment
    assert remaining_principal(12000, 12, 2, 1) == balance.quantize(Decimal(".01"))


@pytest.mark.parametrize("period", [0, 2.5, 26, True])
def test_invalid_fixed_period(period):
    with pytest.raises(ValueError):
        remaining_principal(300000, 3, 25, period)
