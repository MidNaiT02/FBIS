"""Qazaq Republic online order and stock system - working prototype (FastAPI + SQLite).
Run: pip install -r requirements.txt && uvicorn app:app --reload   then open http://127.0.0.1:8000
"""
import os, secrets, shutil, sqlite3
from datetime import datetime
from typing import Optional
from fastapi import FastAPI, HTTPException, Header, Depends
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.environ.get("QR_DB", os.path.join(BASE, "data", "qazaq_republic.db"))
P0, P1 = os.environ.get("QR_P0", "2025-12-01"), os.environ.get("QR_P1", "2026-12-01")  # KPI period (as in the report)
app = FastAPI(title="Qazaq Republic IS prototype")

# Demo users (R9). In production: hashed passwords in a table + proper sessions.
USERS = {
    "operator": dict(password="operator123", role="operator", store_id=None),
    "manager": dict(password="manager123", role="manager", store_id=None),
    **{f"store{i:02d}": dict(password=f"store{i:02d}", role="store", store_id=i) for i in range(1, 13)},
}
TOKENS: dict = {}
NEXT = {"new": "packed", "packed": "shipped", "shipped": "delivered"}

def db():
    c = sqlite3.connect(DB); c.row_factory = sqlite3.Row; c.execute("PRAGMA foreign_keys=ON"); return c

def now(): return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

@app.on_event("startup")
def migrate():
    c = db()
    cols = [r["name"] for r in c.execute("PRAGMA table_info(Orders)")]
    if "packed_at" not in cols: c.execute("ALTER TABLE Orders ADD COLUMN packed_at TEXT")
    c.execute("CREATE TABLE IF NOT EXISTS AuditLog(log_id INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT, user TEXT, action TEXT, detail TEXT)")
    # A return represents one returned order-item line in this prototype.
    # Add the unique index for older databases; do not duplicate a UNIQUE
    # constraint/index already created by the current data generator.
    has_unique_return_key = False
    for idx in c.execute("PRAGMA index_list(Returns)"):
        if idx["unique"]:
            indexed_columns = [r["name"] for r in c.execute(f'PRAGMA index_info("{idx["name"]}")')]
            if indexed_columns == ["order_item_id"]:
                has_unique_return_key = True
                break
    if not has_unique_return_key:
        c.execute("CREATE UNIQUE INDEX ux_returns_order_item_id ON Returns(order_item_id)")
    c.commit(); c.close()

def audit(c, user, action, detail): c.execute("INSERT INTO AuditLog(at,user,action,detail) VALUES(?,?,?,?)", (now(), user, action, detail))

def auth(authorization: Optional[str] = Header(None)):
    tok = (authorization or "").replace("Bearer ", "")
    if tok not in TOKENS: raise HTTPException(401, "Please log in")
    return TOKENS[tok]

def need(user, *roles):
    if user["role"] not in roles: raise HTTPException(403, "Your role cannot do this")

class Login(BaseModel): username: str; password: str
@app.post("/api/login")
def login(b: Login):
    u = USERS.get(b.username)
    if not u or u["password"] != b.password: raise HTTPException(401, "Wrong username or password")
    tok = secrets.token_hex(16); TOKENS[tok] = dict(username=b.username, role=u["role"], store_id=u["store_id"])
    return dict(token=tok, username=b.username, role=u["role"], store_id=u["store_id"])

@app.get("/api/catalog")
def catalog(u=Depends(auth)):
    c = db()
    prods = [dict(r) for r in c.execute("SELECT product_id, name, category, price FROM Products ORDER BY name")]
    vars_ = [dict(r) for r in c.execute("SELECT variant_id, product_id, size, colour FROM ProductVariants ORDER BY product_id, variant_id")]
    return dict(products=prods, variants=vars_)

@app.get("/api/stock")
def stock(variant_id: int, u=Depends(auth)):
    """R2: availability of one size/colour in every store, best store first."""
    c = db()
    rows = [dict(r) for r in c.execute("""SELECT s.store_id, s.name, s.city, i.stock_qty, i.reorder_level FROM Inventory i
        JOIN Stores s ON s.store_id=i.store_id WHERE i.variant_id=? ORDER BY i.stock_qty DESC, s.store_id""", (variant_id,))]
    for r in rows: r["state"] = "out" if r["stock_qty"] == 0 else ("low" if r["stock_qty"] <= r["reorder_level"] else "ok")
    return rows

class NewOrder(BaseModel):
    customer_name: str = Field(min_length=2); phone: str = Field(min_length=5); city: str = "Almaty"
    variant_id: int; quantity: int = Field(ge=1, le=20)

@app.post("/api/orders")
def create_order(b: NewOrder, u=Depends(auth)):
    """R1, R3, R4: create an online order, assign the store with most stock, reduce its stock in one transaction."""
    need(u, "operator", "manager")
    c = db()
    try:
        c.execute("BEGIN IMMEDIATE")
        v = c.execute("""SELECT v.variant_id, v.size, v.colour, p.name, p.price FROM ProductVariants v JOIN Products p ON p.product_id=v.product_id
                         WHERE v.variant_id=?""", (b.variant_id,)).fetchone()
        if not v: raise HTTPException(404, "Unknown product variant")
        best = c.execute("""SELECT i.store_id, i.stock_qty, i.reorder_level, s.name, s.city FROM Inventory i JOIN Stores s ON s.store_id=i.store_id
                            WHERE i.variant_id=? AND i.stock_qty>=? ORDER BY i.stock_qty DESC, i.store_id LIMIT 1""", (b.variant_id, b.quantity)).fetchone()
        if not best: raise HTTPException(409, f"Not enough stock in any single store for {v['name']} {v['size']} {v['colour']} x{b.quantity}")
        cu = c.execute("SELECT customer_id FROM Customers WHERE phone=?", (b.phone,)).fetchone()
        cid = cu["customer_id"] if cu else c.execute("INSERT INTO Customers(name,phone,city,created_at) VALUES(?,?,?,?)", (b.customer_name, b.phone, b.city, now())).lastrowid
        total = v["price"] * b.quantity
        oid = c.execute("INSERT INTO Orders(customer_id,channel,store_id,status,created_at,total) VALUES(?,?,?,?,?,?)",
                        (cid, "online", best["store_id"], "new", now(), total)).lastrowid
        c.execute("INSERT INTO OrderItems(order_id,variant_id,quantity,unit_price) VALUES(?,?,?,?)", (oid, b.variant_id, b.quantity, v["price"]))
        left = best["stock_qty"] - b.quantity
        c.execute("UPDATE Inventory SET stock_qty=? WHERE store_id=? AND variant_id=?", (left, best["store_id"], b.variant_id))
        audit(c, u["username"], "order_created", f"order {oid}, variant {b.variant_id} x{b.quantity}, store {best['store_id']}, stock left {left}")
        c.commit()
    except HTTPException: c.rollback(); raise
    except Exception: c.rollback(); raise
    return dict(order_id=oid, store=f"{best['name']} ({best['city']})", store_id=best["store_id"], stock_left=left, total=total,
                low_stock_alert=left <= best["reorder_level"], message=f"Order {oid} assigned to {best['name']}; stock there is now {left}.")

@app.get("/api/orders")
def orders(status: Optional[str] = None, u=Depends(auth)):
    c = db(); q = """SELECT o.order_id, o.status, o.created_at, o.packed_at, o.shipped_at, o.delivered_at, o.total, o.store_id, s.name AS store,
        cu.name AS customer, oi.order_item_id, oi.quantity, p.name AS product, v.size, v.colour,
        (SELECT reason FROM Returns r WHERE r.order_item_id=oi.order_item_id) AS return_reason
        FROM Orders o JOIN Stores s ON s.store_id=o.store_id JOIN Customers cu ON cu.customer_id=o.customer_id
        JOIN OrderItems oi ON oi.order_id=o.order_id JOIN ProductVariants v ON v.variant_id=oi.variant_id JOIN Products p ON p.product_id=v.product_id
        WHERE o.channel='online'"""
    args = []
    if u["role"] == "store": q += " AND o.store_id=?"; args.append(u["store_id"])
    if status: q += " AND o.status=?"; args.append(status)
    q += " ORDER BY o.order_id DESC LIMIT 60"
    return [dict(r) for r in c.execute(q, args)]

class Status(BaseModel): status: str
@app.patch("/api/orders/{oid}/status")
def set_status(oid: int, b: Status, u=Depends(auth)):
    """R5: new -> packed -> shipped -> delivered with timestamps; cancel returns stock."""
    need(u, "store", "manager", "operator")
    c = db(); o = c.execute("SELECT * FROM Orders WHERE order_id=? AND channel='online'", (oid,)).fetchone()
    if not o: raise HTTPException(404, "Order not found")
    if u["role"] == "store" and o["store_id"] != u["store_id"]: raise HTTPException(403, "This order belongs to another store")
    if b.status == "cancelled":
        if o["status"] not in ("new", "packed"): raise HTTPException(409, "Only new or packed orders can be cancelled")
        for it in c.execute("SELECT variant_id, quantity FROM OrderItems WHERE order_id=?", (oid,)):
            c.execute("UPDATE Inventory SET stock_qty=stock_qty+? WHERE store_id=? AND variant_id=?", (it["quantity"], o["store_id"], it["variant_id"]))
        c.execute("UPDATE Orders SET status='cancelled' WHERE order_id=?", (oid,))
    else:
        if NEXT.get(o["status"]) != b.status: raise HTTPException(409, f"Order is '{o['status']}'; next step is '{NEXT.get(o['status'])}'")
        col = {"packed": "packed_at", "shipped": "shipped_at", "delivered": "delivered_at"}[b.status]
        c.execute(f"UPDATE Orders SET status=?, {col}=? WHERE order_id=?", (b.status, now(), oid))
    audit(c, u["username"], "status", f"order {oid}: {o['status']} -> {b.status}"); c.commit()
    return dict(order_id=oid, status=b.status)

class Ret(BaseModel): order_item_id: int; reason: str = Field(pattern="^(size|defect|changed_mind|other)$")
@app.post("/api/returns")
def add_return(b: Ret, u=Depends(auth)):
    """R6: record a return with a reason (only for delivered items, once per item)."""
    c = db()
    it = c.execute("SELECT o.status, o.store_id FROM OrderItems oi JOIN Orders o ON o.order_id=oi.order_id WHERE oi.order_item_id=?", (b.order_item_id,)).fetchone()
    if not it: raise HTTPException(404, "Order item not found")
    if u["role"] == "store" and it["store_id"] != u["store_id"]: raise HTTPException(403, "Other store")
    if it["status"] != "delivered": raise HTTPException(409, "Only delivered items can be returned")
    if c.execute("SELECT 1 FROM Returns WHERE order_item_id=?", (b.order_item_id,)).fetchone(): raise HTTPException(409, "Return already recorded")
    try:
        rid = c.execute("INSERT INTO Returns(order_item_id,reason,returned_at) VALUES(?,?,?)", (b.order_item_id, b.reason, now())).lastrowid
        audit(c, u["username"], "return", f"item {b.order_item_id}: {b.reason}")
        c.commit()
    except sqlite3.IntegrityError:
        c.rollback()
        raise HTTPException(409, "Return already recorded for this order item")
    finally:
        c.close()
    return dict(return_id=rid)

@app.get("/api/low-stock")
def low_stock(u=Depends(auth)):
    c = db(); q = """SELECT s.name AS store, p.name AS product, v.size, v.colour, i.variant_id, i.store_id, i.stock_qty FROM Inventory i
        JOIN Stores s ON s.store_id=i.store_id JOIN ProductVariants v ON v.variant_id=i.variant_id JOIN Products p ON p.product_id=v.product_id
        WHERE i.stock_qty<=i.reorder_level"""
    args = []
    if u["role"] == "store": q += " AND i.store_id=?"; args.append(u["store_id"])
    q += " ORDER BY i.stock_qty, s.store_id LIMIT 100"
    return [dict(r) for r in c.execute(q, args)]

class Restock(BaseModel): variant_id: int; stock_qty: int = Field(ge=0, le=1000)
@app.put("/api/stock")
def set_stock(b: Restock, u=Depends(auth)):
    need(u, "store"); c = db()
    r = c.execute("UPDATE Inventory SET stock_qty=? WHERE store_id=? AND variant_id=?", (b.stock_qty, u["store_id"], b.variant_id))
    if r.rowcount == 0: raise HTTPException(404, "Variant not stocked in your store")
    audit(c, u["username"], "stock_set", f"variant {b.variant_id} -> {b.stock_qty}"); c.commit(); return dict(ok=True)

@app.get("/api/kpis")
def kpis(u=Depends(auth)):
    """R7: dashboard KPIs, same definitions and period as the report (Q2, Q3, Q4, Q5, Q6, Q8)."""
    need(u, "manager"); c = db(); w = f"created_at>='{P0}' AND created_at<'{P1}'"
    one = lambda s: c.execute(s).fetchone()
    h = one(f"SELECT COUNT(*) n, ROUND(AVG((julianday(shipped_at)-julianday(created_at))*24),2) a FROM Orders WHERE channel='online' AND shipped_at IS NOT NULL AND {w}")
    share = one(f"SELECT ROUND(100.0*SUM(CASE WHEN channel='online' THEN total END)/NULLIF(SUM(total),0),1) s, SUM(total) t, SUM(CASE WHEN channel='online' THEN total END) o FROM Orders WHERE status='delivered' AND {w}")
    inv = one("SELECT ROUND(100.0*SUM(stock_qty=0)/COUNT(*),1) so, SUM(stock_qty<=reorder_level) low FROM Inventory")
    ret = one(f"""SELECT ROUND(100.0*COUNT(DISTINCT r.order_item_id)/NULLIF(COUNT(DISTINCT oi.order_item_id),0),1) rr
                  FROM OrderItems oi JOIN Orders o ON o.order_id=oi.order_id
                  LEFT JOIN Returns r ON r.order_item_id=oi.order_item_id
                  WHERE o.status='delivered' AND o.{w}""")
    rep = one(f"SELECT ROUND(100.0*SUM(n>1)/COUNT(*),1) r FROM (SELECT COUNT(*) n FROM Orders WHERE status='delivered' AND {w} GROUP BY customer_id)")
    months = [dict(r) for r in c.execute(f"""SELECT strftime('%Y-%m',created_at) month,
                 ROUND(100.0*SUM(CASE WHEN channel='online' THEN total END)/NULLIF(SUM(total),0),1) share
                 FROM Orders WHERE status='delivered' AND {w} GROUP BY month ORDER BY month""")]
    stores = [dict(r) for r in c.execute("""SELECT s.name store, s.city, COUNT(*) low, SUM(i.stock_qty=0) zero FROM Inventory i JOIN Stores s ON s.store_id=i.store_id
                 WHERE i.stock_qty<=i.reorder_level GROUP BY s.store_id ORDER BY low DESC LIMIT 5""")]
    top = [dict(r) for r in c.execute(f"""SELECT p.name product, SUM(oi.quantity*oi.unit_price) revenue FROM OrderItems oi JOIN Orders o ON o.order_id=oi.order_id
                 JOIN ProductVariants v ON v.variant_id=oi.variant_id JOIN Products p ON p.product_id=v.product_id WHERE o.status='delivered' AND o.{w}
                 GROUP BY p.name ORDER BY revenue DESC LIMIT 5""")]
    openo = one("SELECT COUNT(*) n FROM Orders WHERE channel='online' AND status IN ('new','packed','shipped')")
    return dict(period=f"{P0} to {P1}", online_share=share["s"], target=20, online_revenue=share["o"], total_revenue=share["t"], avg_hours=h["a"], shipped_orders=h["n"],
                stockout_rate=inv["so"], low_rows=inv["low"], return_rate=ret["rr"],
                return_rate_definition="returned delivered order-item lines / all delivered order-item lines",
                repeat_rate=rep["r"], open_online_orders=openo["n"],
                months=months, worst_stores=stores, top_products=top)

@app.get("/api/audit")
def audit_log(u=Depends(auth)):
    need(u, "manager"); return [dict(r) for r in db().execute("SELECT at,user,action,detail FROM AuditLog ORDER BY log_id DESC LIMIT 50")]

@app.post("/api/backup")
def backup(u=Depends(auth)):
    """R10: manual/daily backup copy of the database (schedule with cron or Task Scheduler)."""
    need(u, "manager"); os.makedirs(os.path.join(BASE, "backups"), exist_ok=True)
    dst = os.path.join(BASE, "backups", f"qazaq_republic_{datetime.now():%Y%m%d_%H%M%S}.db")
    src = db(); out = sqlite3.connect(dst); src.backup(out); out.close(); return dict(file=os.path.basename(dst))

app.mount("/static", StaticFiles(directory=os.path.join(BASE, "static")), name="static")
@app.get("/")
def index(): return FileResponse(os.path.join(BASE, "static", "index.html"))
