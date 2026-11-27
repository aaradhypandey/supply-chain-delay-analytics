# Supply Chain Delay Analytics

An end-to-end analytics pipeline and control-tower dashboard for monitoring delivery reliability, diagnosing operational bottlenecks, and prioritizing orders with elevated delay risk.

The project mirrors a practical reporting and analytics use case: raw order records are validated, enriched with business metrics, stored in SQLite, and presented through an interactive Streamlit application. The included data is deterministic and synthetic, so the project contains no customer information or external API credentials.

## Business questions answered

- What percentage of orders arrive on or before the promised date?
- Which regions, product categories, and shipping modes have the weakest reliability?
- How many days late is a delayed order on average?
- Which orders should operations teams review first?
- How are delivery performance and order volume changing over time?

## Architecture

```mermaid
flowchart LR
    A[Synthetic order CSV] --> B[Schema and business validation]
    B --> C[Python feature transformations]
    C --> D[(SQLite analytics store)]
    D --> E[Reusable SQL view]
    D --> F[Streamlit control tower]
    G[pytest tests] --> B
    G --> C
    G --> D
    H[GitHub Actions] --> G
```

## Features

- Reproducible generator for 600 realistic synthetic supply-chain orders
- Validation for schema, uniqueness, dates, numeric types, and business rules
- Reusable delivery, revenue, gross-margin, and risk transformations
- Indexed SQLite analytics table and a regional-performance SQL view
- Three-page Streamlit application with Executive Overview, Performance Analysis, and Risk Monitor
- Interactive filters, date ranges, Plotly visualizations, and downloadable risk queues
- Transparent order-risk rules using only information available at order time
- Automated unit and integration tests
- CI workflow for linting, tests, and a complete pipeline smoke test
- No external APIs, secrets, cloud account, or paid service required

## Technology

Python, pandas, SQLite, Streamlit, Plotly, pytest, Ruff, and GitHub Actions.

## Quick start

Python 3.9 or newer is required.

```bash
git clone https://github.com/aaradhypandey/supply-chain-delay-analytics.git
cd supply-chain-delay-analytics
python -m venv .venv
source .venv/bin/activate              # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m src.pipeline
streamlit run app.py
```

The dashboard will be available at `http://localhost:8501`.

To regenerate the sample data and rebuild the database:

```bash
python -m src.data_generator --rows 600 --seed 42
python -m src.pipeline
```

## Data model

Each source record represents one fulfilled order. The source includes order dates, promised and actual delivery dates, product category, region, shipping mode, quantity, price, and cost. The pipeline adds:

| Field | Definition |
|---|---|
| `promised_lead_days` | Days from order placement to the promised delivery date |
| `actual_lead_days` | Days from order placement to actual delivery |
| `delay_days` | Days delivered after the promise date; zero for early/on-time orders |
| `is_on_time` | Whether actual delivery was on or before the promise date |
| `revenue` | Quantity multiplied by unit price |
| `gross_margin` | Quantity multiplied by unit price less unit cost |
| `risk_score` | Transparent operational-priority score between 0 and 0.95 |
| `risk_band` | Low, Medium, or High priority derived from the risk score |

### KPI definitions

- **On-time delivery rate:** on-time orders divided by all delivered orders.
- **Average delay:** mean delay days among late orders only.
- **Revenue:** sum of quantity multiplied by unit price.
- **High-risk orders:** orders whose order-time characteristics produce a risk score above 0.34.

The risk score is deliberately presented as a rule-based prioritization aid, not a machine-learning prediction. It avoids target leakage by using only region, shipping mode, category, quantity, and promised lead time—never the actual delivery outcome.

## Example SQL

The pipeline creates a reusable view called `regional_delivery_performance`:

```sql
SELECT
    region,
    total_orders,
    on_time_rate,
    average_delay_days,
    revenue
FROM regional_delivery_performance
ORDER BY on_time_rate ASC;
```

## Tests and quality checks

Install development dependencies and run:

```bash
pip install -r requirements-dev.txt
ruff check .
pytest
```

The tests cover validation failures, delivery calculations, KPI definitions, risk classification, database persistence, and the SQL view. GitHub Actions repeats these checks on every push and pull request.

## Design decisions and trade-offs

- **SQLite instead of a cloud warehouse:** keeps the demonstration reproducible and free while preserving real SQL transformations and views.
- **Rule-based risk instead of a trained model:** 600 synthetic rows are not evidence for a reliable predictive model. The transparent rules are easier for operations teams to audit.
- **Synthetic data:** protects privacy and makes every result reproducible, but it cannot establish real business impact.
- **Batch pipeline:** suitable for this portfolio-scale dataset. Production usage would require orchestration, incremental loads, data contracts, and monitoring.

## Production roadmap

1. Load incremental orders from an operational API or object store.
2. Add data-quality observability and failed-record quarantine.
3. Move transformations to a warehouse and schedule them with an orchestrator.
4. Train and evaluate a delay model on historical, non-synthetic outcomes.
5. Add authentication, role-based access, monitoring, and deployment automation.

## Repository structure

```text
.
├── .github/workflows/quality.yml
├── .streamlit/config.toml
├── data/sample_orders.csv
├── pages/
│   ├── 0_Executive_Overview.py
│   ├── 1_Performance_Analysis.py
│   └── 2_Risk_Monitor.py
├── src/
│   ├── config.py
│   ├── data_generator.py
│   ├── database.py
│   ├── metrics.py
│   ├── pipeline.py
│   ├── ui.py
│   └── validation.py
├── tests/
├── app.py
├── requirements.txt
└── requirements-dev.txt
```

## Interview discussion guide

Be prepared to explain the KPI definitions, why the risk rules avoid target leakage, how validation prevents bad data from reaching the dashboard, why the database has indexes, and what would change for millions of records. The most useful extension is to replace the synthetic source with a versioned public dataset and compare a baseline classifier against the transparent rules.

