Qazaq Republic IS project — code and simulated datasets

All operational data in this project are SIMULATED, not verified company records.

Run locally:
  python -m pip install -r requirements.txt
  uvicorn app:app --reload

Reproduce outputs from the project root:
  python test_app.py
  python analysis.py
  python business_case.py
  python forecast.py
  python diagrams.py

The Graphviz system executable (dot) is required by diagrams.py.

Project files:
  app.py                 FastAPI prototype
  data.py                generates simulated data and SQLite database
  analysis.py            runs the 8 SQL analyses and KPI calculations
  business_case.py       transparent illustrative Business Case calculation
  BUSINESS_CASE_SUMMARY.md human-readable Business Case with assumptions
  forecast.py            trains and evaluates the demand-forecasting model
  diagrams.py            regenerates the ERD, BPMN, architecture and dashboard figures
  data/*.csv             eight simulated business tables
  data/qazaq_republic.db SQLite database
  data/queries.sql       reproducible SQL Q1–Q8
  figures/*.png          generated project figures

Scope:
  * Revenue excludes cancelled orders (delivered orders only).
  * Return Rate = returned delivered order-item lines / all delivered order-item lines.
  * One return per order-item line; no exchange workflow.
  * Low-stock warning is in-app only; email/SMS notifications are not implemented.
  * Backups are manager-triggered/manual; no automatic scheduler is configured.
  * Payment and courier APIs are future integration points only.
  * packed_at exists in the schema; historical simulated rows retain NULL because no packing timestamp was generated.

Business Case: the margin, recovery, labour and cost inputs are assumptions. Validate them with Qazaq Republic before presenting ROI as a factual result.
