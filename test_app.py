"""Smoke test of every requirement. Run: python test_app.py (uses a temporary copy of the database)."""
import os, shutil, tempfile
tmp = os.path.join(tempfile.mkdtemp(), "t.db"); shutil.copy(os.path.join(os.path.dirname(__file__), "data", "qazaq_republic.db"), tmp); os.environ["QR_DB"] = tmp
# Add a deliberately inconsistent cancelled order with a non-zero total. KPI revenue
# must still exclude it by status, not rely on the cancelled row having total=0.
import sqlite3
_seed = sqlite3.connect(tmp)
_seed.execute("INSERT INTO Orders(customer_id,channel,store_id,status,created_at,total) VALUES(1,'online',1,'cancelled','2026-06-01 12:00:00',999999)")
_seed.commit(); _seed.close()
from fastapi.testclient import TestClient
import app as A
with TestClient(A.app) as c:
    def tok(u, p): return {"Authorization": "Bearer " + c.post("/api/login", json=dict(username=u, password=p)).json()["token"]}
    op, mg, s1 = tok("operator", "operator123"), tok("manager", "manager123"), tok("store01", "store01")
    assert c.post("/api/login", json=dict(username="operator", password="x")).status_code == 401
    assert c.get("/api/orders").status_code == 401
    st = c.get("/api/stock?variant_id=1", headers=op).json(); best = st[0]; print("best store", best["name"], best["stock_qty"])
    r = c.post("/api/orders", headers=op, json=dict(customer_name="Test User", phone="+77001112233", city="Almaty", variant_id=1, quantity=1)); assert r.status_code == 200, r.text
    o = r.json(); print(o["message"]); assert o["store_id"] == best["store_id"] and o["stock_left"] == best["stock_qty"] - 1
    assert c.post("/api/orders", headers=op, json=dict(customer_name="T", phone="1", variant_id=1, quantity=1)).status_code == 422
    assert c.post("/api/orders", headers=op, json=dict(customer_name="Big Order", phone="+77001112234", variant_id=1, quantity=20)).status_code in (200, 409)
    assert c.get("/api/kpis", headers=op).status_code == 403
    oid = o["order_id"]; other = tok(f"store{(o['store_id'] % 12) + 1:02d}", f"store{(o['store_id'] % 12) + 1:02d}")
    assert c.patch(f"/api/orders/{oid}/status", headers=other, json=dict(status="packed")).status_code == 403
    sx = tok(f"store{o['store_id']:02d}", f"store{o['store_id']:02d}")
    assert c.patch(f"/api/orders/{oid}/status", headers=sx, json=dict(status="shipped")).status_code == 409
    for s in ("packed", "shipped", "delivered"): assert c.patch(f"/api/orders/{oid}/status", headers=sx, json=dict(status=s)).status_code == 200
    items = [i for i in c.get("/api/orders", headers=sx).json() if i["order_id"] == oid]; assert items[0]["delivered_at"] and items[0]["packed_at"]
    assert c.post("/api/returns", headers=op, json=dict(order_item_id=items[0]["order_item_id"], reason="size")).status_code == 200
    assert c.post("/api/returns", headers=op, json=dict(order_item_id=items[0]["order_item_id"], reason="size")).status_code == 409
    o2 = c.post("/api/orders", headers=op, json=dict(customer_name="Cancel Me", phone="+77001112235", variant_id=1, quantity=2)).json(); before = o2["stock_left"]
    assert c.patch(f"/api/orders/{o2['order_id']}/status", headers=mg, json=dict(status="cancelled")).status_code == 200
    after = [x for x in c.get("/api/stock?variant_id=1", headers=op).json() if x["store_id"] == o2["store_id"]][0]["stock_qty"]; assert after == before + 2; print("cancel restores stock:", before, "->", after)
    k = c.get("/api/kpis", headers=mg).json(); print({x: k[x] for x in ("online_share", "avg_hours", "stockout_rate", "return_rate", "repeat_rate")})
    assert k["online_share"] == 17.0 and k["avg_hours"] == 8.61 and k["stockout_rate"] == 5.0 and k["repeat_rate"] == 8.3
    assert k["return_rate"] == 5.6
    assert "order-item lines" in k["return_rate_definition"]
    # Database-level 1 : 0..1 rule is present even if API validation is bypassed.
    db = sqlite3.connect(tmp)
    indexes = list(db.execute("PRAGMA index_list(Returns)"))
    assert any(ix[2] == 1 and [col[2] for col in db.execute(f'PRAGMA index_info("{ix[1]}")')] == ["order_item_id"] for ix in indexes)
    db.close()
    assert c.get("/api/audit", headers=mg).json(); print("backup:", c.post("/api/backup", headers=mg).json())
    assert c.get("/").status_code == 200
print("ALL TESTS PASSED")
