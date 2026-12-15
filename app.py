import json
import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from kaufplan import QUESTIONS, costs, facts, remaining_principal, scenario, schedule

load_dotenv()
cfg = json.loads(Path(os.getenv("KAUFPLAN_DATA", "config/germany.json")).read_text())
st.set_page_config(page_title="Kaufplan | German home purchase")
st.title("Kaufplan")
st.write(
    "Compare the price on the listing with the cash and monthly payment the purchase would require."
)
st.caption(
    "Planning estimates, not financial, tax or legal advice. Data reviewed "
    + cfg["last_updated"]
    + "."
)
with st.form("scenario"):
    a, b = st.columns(2)
    price = a.number_input(
        "Purchase price (EUR)", min_value=2501, value=350000, step=5000
    )
    state = b.selectbox("Property location", list(cfg["transfer_tax_percent"]))
    equity = a.number_input(
        "Equity available after reserves (EUR)", min_value=0, value=70000, step=1000
    )
    budget = b.number_input(
        "Affordable monthly loan payment (EUR)", min_value=0, value=1600, step=50
    )
    rate = a.number_input("Nominal interest assumption (%)", 0.0, 28.0, 3.5)
    years = b.number_input("Full repayment term (years)", 1, 50, 25)
    fixed_years = a.number_input("Initial fixed-rate period (years)", 1, 50, 10)
    with st.expander("Closing-cost assumptions"):
        fees = [
            st.number_input(
                label, 0.0, 20.0, float(cfg["fee_assumptions_percent"][key])
            )
            for key, label in [
                ("notary", "Notary (%)"),
                ("registry", "Land registry (%)"),
                ("buyer_broker", "Your broker share, incl. VAT (%)"),
            ]
        ]
    if st.form_submit_button("Calculate purchase", type="primary"):
        if fixed_years > years:
            st.error("The fixed-rate period cannot exceed the full repayment term.")
            st.stop()
        st.session_state["inputs"] = (
            price,
            state,
            equity,
            budget,
            rate,
            years,
            fixed_years,
            fees,
        )
if "inputs" in st.session_state:
    price, state, equity, budget, rate, years, fixed_years, fees = st.session_state[
        "inputs"
    ]
    items, total, loan = costs(price, state, cfg, *fees, equity)
    st.subheader("Total acquisition cost")
    st.metric("Purchase plus closing costs", f"EUR {total:,.2f}")
    st.table([{"Component": k, "EUR": str(v)} for k, v in items.items()])
    st.write(
        f"Financing gap: EUR {loan:,.2f}. Payments use a {years}-year repayment term. The balance after {fixed_years} years is the principal left when the fixed rate ends. Later rates are not projected."
    )
    rows = []
    for r in [rate, rate + 1, rate + 2]:
        pay, cap = scenario(loan, budget, r, years)
        rows.append(
            {
                "Rate %": r,
                "Monthly EUR": float(pay),
                f"Balance after {fixed_years} years (EUR)": float(
                    remaining_principal(loan, r, years, fixed_years)
                ),
                "Principal supported by budget (EUR)": float(cap),
            }
        )
    st.table(rows)
    with st.expander("New-build MaBV illustration"):
        lease = st.checkbox("Hereditary building right (Erbbaurecht)")
        st.caption(
            "Illustrative grouping, not a payment instruction. Uses contract price, not acquisition cost. Verify §3(1), the contract, actual work and independent sign-off."
        )
        st.table(
            [
                {"Grouped milestone": k, "EUR": str(n)}
                for k, n in schedule(price, cfg, lease)
            ]
        )
with st.expander("KfW programmes and meeting checklist"):
    for num, name, check, url in cfg["programmes"]:
        st.link_button(f"KfW {num}: {name}", url)
        st.caption(check)
    for q in QUESTIONS:
        st.checkbox(q)
    st.download_button(
        "Download questions", "\n".join("- [ ] " + q for q in QUESTIONS), "questions.md"
    )
with st.expander("Review a local exposé PDF"):
    upload = st.file_uploader("PDF (never uploaded to a model)", type="pdf")
    if upload and st.button("Extract advertised facts"):
        try:
            for label, value in facts(upload.getvalue()).items():
                st.text(
                    f"{label}: {value or 'Missing or not recognized; ask the seller.'}"
                )
        except ValueError as exc:
            st.error(str(exc))
