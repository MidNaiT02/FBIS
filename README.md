# Qazaq Republic - working prototype v2 (FastAPI + SQLite)

Run:  pip install -r requirements.txt  &&  uvicorn app:app --reload   ->  http://127.0.0.1:8000
Test: python test_app.py   (runs on a temporary copy of the database)

Users (R9): operator / operator123, manager / manager123, store01..store12 (password = username)

| Req | Where |
|---|---|
| R1 order entry | POST /api/orders, "New order" tab |
| R2 stock by size and store | GET /api/stock, "Stock check" tab |
| R3 stock decreases on order | same transaction as order creation; cancel restores stock |
| R4 store assignment + alert | store with most stock; low-stock alert when stock <= reorder level |
| R5 status with timestamps | PATCH /api/orders/{id}/status (new > packed > shipped > delivered) |
| R6 returns with reason | POST /api/returns (delivered items only, once per item) |
| R7 KPI dashboard | GET /api/kpis (same SQL definitions and period as the report) |
| R8 mobile pages | responsive layout |
| R9 roles | operator / store staff (own store only) / manager |
| R10 backup | POST /api/backup, AuditLog table (demo passwords are for the prototype only) |

Deploy: push to GitHub, create a Render/Railway web service, start command  uvicorn app:app --host 0.0.0.0 --port $PORT
