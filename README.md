# Kaufplan (`hauskauf-copilot`)

![Status: alpha](https://img.shields.io/badge/status-alpha-205782)

A local German home-buying workbook for acquisition costs, financing scenarios and questions to take to the bank.

![A real sample purchase scenario showing costs separated from the property price](docs/demo.png)

**Estimates only. Not financial, legal or tax advice, a credit decision or a payment instruction.**

## The problem

The advertised price excludes closing costs. A low initial monthly payment can also hide a long repayment period. Kaufplan makes the assumptions visible and keeps questions about a specific property separate from estimates.

## Features

All 16 state transfer-tax rates; editable notary, registry and buyer broker estimates; equity gap; full-amortization monthly payments and budget capacity at three rates. Explore a grouped MaBV new-build illustration, an official KfW programme overview and a meeting checklist. Optional local exposé PDF extraction flags missing price, size, plot size, construction year and energy class without changing calculator inputs.

## Quickstart

```sh
git clone https://github.com/bhav1212/hauskauf-copilot.git
cd hauskauf-copilot
uv run --locked streamlit run app.py
```

With [uv](https://docs.astral.sh/uv/) installed, open <http://127.0.0.1:8501>, click **Calculate purchase** and change the Bundesland or rate to compare. For a EUR 300,000 financing gap at zero interest, a 25-year repayment term gives a monthly payment of EUR 1,000. A 10-year fixed period leaves EUR 180,000 outstanding. The estimate uses unrounded payments and does not forecast refinancing rates.

## Configuration and assumptions

**Local by default.** Documents are processed in memory; no LLM, account, model upload or telemetry is needed. Text PDFs work immediately; scanned PDFs require Tesseract with German language data. Original PDFs are not saved. Never put actual documents in this repository.

[`config/germany.json`](config/germany.json) holds rates, programme links, fee assumptions, MaBV groups, sources and a `last_updated` date. It assumes an ordinary full property purchase above EUR 2,500 with the price as the taxable base and no special exemption. Actual notary/registry fees follow statutory schedules; percentages are only estimates. The broker percentage is **your** contract share. Financing assumes a constant nominal rate for the entire term, monthly payments and no special repayments, running costs, refurbishment or lender approval.

MaBV §3 uses 30% (ownership) or 20% (leasehold) of contract value first; later components use the **remaining** amount. The app groups them into seven illustrative instalments. All legal prerequisites and contractual milestones still apply. Rates, KfW availability and eligibility can change; confirm with the relevant state authority, a financing partner and the official programme pages before making a commitment.

## Architecture

```mermaid
flowchart LR
  Inputs --> Costs[State and fee assumptions]
  Costs --> Finance[Payment and capacity scenarios]
  Inputs --> Milestones[Grouped MaBV plan]
  PDF --> Local[Local field extraction]
  Local --> Review[Missing-information checklist]
```

## Roadmap

Refinancing at the end of a shorter fixed-rate period, renovation budgets and side-by-side saved scenarios. No credit applications or KfW eligibility decisions.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Rate changes need a dated source.

## License

[MIT](LICENSE).
