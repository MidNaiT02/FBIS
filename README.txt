Qazaq Republic IS project: data and code (all data are SIMULATED)
GitHub: https://github.com/MidNaiT02/FBIS
data/*.csv                  8 tables (customers, products, product_variants, stores, inventory, orders, order_items, returns)
data/qazaq_republic.db      SQLite database with the same 8 tables
data/queries.sql            the 8 SQL queries (Q1-Q8) used in the report
data/forecast_notebook.ipynb  demand forecast notebook (also forecast.py), incl. 1/4/8-week horizon check
data/forecast_horizons.json   MAE by horizon; data/bizcase.json, bizcase_sensitivity.json  business case and sensitivity
data.py, analysis.py, forecast.py   scripts that generate the data, run queries/KPIs and train the forecast (run in this order)
qazaq_republic_prototype.html  working prototype (open in any browser)
