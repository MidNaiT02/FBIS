import json, sqlite3, textwrap, subprocess
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle, Polygon, FancyArrowPatch
plt.rcParams["font.family"] = "DejaVu Sans"
NAVY, BLUE, ORANGE, GREY, RED, GREEN = "#1F3864", "#2F5496", "#E48A2A", "#D9D9D9", "#C0392B", "#2E8B57"

# =============== 1. Value chain ===============
def value_chain():
    fig, ax = plt.subplots(figsize=(9.4, 3.5)); ax.set_xlim(0, 100); ax.set_ylim(0, 40); ax.axis("off")
    sup = [("Firm infrastructure", "Finance, logistics and retail,\nmanaged centrally for 12 stores", False),
           ("HR management", "About 230 mostly young staff;\nstore teams need simple tools", False),
           ("Technology development", "NEW: one IS for orders, stock\nby size and store, dashboard", True),
           ("Procurement", "Factories in Turkey and China:\nforecast helps plan orders", True)]
    for i, (t, d, hi) in enumerate(sup):
        y = 39.2 - (i+1)*4.6
        ax.add_patch(Rectangle((1, y), 80, 4.2, fc=ORANGE if hi else GREY, ec="white"))
        ax.text(3, y+3.0, t, fontsize=8.1, weight="bold", va="center", color="white" if hi else "black")
        ax.text(3, y+1.0, d.replace("\n", " "), fontsize=6.6, va="center", color="white" if hi else "#333")
    ax.text(90.5, 29, "Margin", fontsize=9, weight="bold", rotation=270, va="center", color=NAVY)
    prim = [("Inbound\nlogistics", "Stock arrives from\nTurkish and Chinese\nfactories", False),
            ("Operations", "Stock held in 12 stores:\none view by size\nand store", True),
            ("Outbound\nlogistics", "Online orders shipped\nfrom the best store;\nstatus tracked", True),
            ("Marketing\nand sales", "Stores plus online\n(about 10% now,\n20% target)", True),
            ("Service", "Returns and\nexchanges recorded\nwith reasons", True)]
    w = 18.6
    for i, (t, d, hi) in enumerate(prim):
        x = 1 + i*w
        ax.add_patch(Polygon([[x, 0.5], [x+w-2.5, 0.5], [x+w, 8], [x+w-2.5, 15.5], [x, 15.5], [x+2.5, 8]], closed=True, fc=ORANGE if hi else GREY, ec="white", lw=2))
        ax.text(x+w/2+0.5, 11.9, t, ha="center", va="center", fontsize=7.8, weight="bold", color="white" if hi else "black")
        ax.text(x+w/2+0.5, 5.0, d, ha="center", va="center", fontsize=6.3, color="white" if hi else "#333")
    ax.text(1, 18.0, "Primary activities", fontsize=8, weight="bold", color=NAVY)
    ax.text(1, 39.3, "Support activities", fontsize=8, weight="bold", color=NAVY)
    ax.add_patch(Rectangle((58, 17.2), 2.2, 1.6, fc=ORANGE)); ax.text(61, 18.0, "= activity where the IS creates advantage", fontsize=7, va="center")
    fig.savefig("fig/fig_valuechain.png", dpi=220, bbox_inches="tight"); plt.close(fig)

# =============== 2. BPMN ===============
def bpmn(fname, lanes, elems, flows, notes, markers, color_marker):
    LW, PITCH, BW, BH, LH = 0.85, 0.925, 0.76, 0.46, 0.66
    nl = len(lanes); H = nl*LH + 0.42; Wd = 10.1
    fig = plt.figure(figsize=(Wd, H)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, Wd); ax.set_ylim(0, H); ax.axis("off")
    top = H
    lane_y = {}
    for i, name in enumerate(lanes):
        y0 = top - (i+1)*LH; lane_y[name] = y0 + LH/2
        ax.add_patch(Rectangle((0.02, y0), Wd-0.04, LH, fc="#FBFBFB" if i % 2 == 0 else "#F1F4F9", ec="#7F7F7F", lw=0.8))
        ax.add_patch(Rectangle((0.02, y0), LW-0.1, LH, fc=BLUE, ec="#7F7F7F", lw=0.8))
        ax.text(0.02+(LW-0.1)/2, y0+LH/2, name, rotation=90, ha="center", va="center", fontsize=6.4, color="white", weight="bold", linespacing=0.95)
    cx = lambda c: LW + 0.28 + c*PITCH
    box = {}
    for key, (kind, lane, col, label) in elems.items():
        x, y = cx(col), lane_y[lane]
        if kind == "task":
            ax.add_patch(FancyBboxPatch((x-BW/2, y-BH/2), BW, BH, boxstyle="round,pad=0.0,rounding_size=0.06", fc="white", ec=NAVY, lw=1.1))
            ax.text(x, y, label, ha="center", va="center", fontsize=5.9, linespacing=1.02)
            box[key] = dict(l=(x-BW/2, y), r=(x+BW/2, y), t=(x, y+BH/2), b=(x, y-BH/2))
        elif kind == "gw":
            d = 0.19; ax.add_patch(Polygon([[x-d, y], [x, y+d], [x+d, y], [x, y-d]], closed=True, fc="#FFF4D6", ec=NAVY, lw=1.1))
            ax.text(x, y, "×", ha="center", va="center", fontsize=9, color=NAVY)
            ax.text(x, y-d-0.075, label, ha="center", va="center", fontsize=5.6, color="#333")
            box[key] = dict(l=(x-d, y), r=(x+d, y), t=(x, y+d), b=(x, y-d))
        else:
            r = 0.12; ec = RED if kind == "end_bad" else (GREEN if kind == "end" else "#333")
            ax.add_patch(Circle((x, y), r, fc="white", ec=ec, lw=2.4 if kind.startswith("end") else 1.2))
            if label: ax.text(x, y-r-0.075, label, ha="center", va="center", fontsize=5.6, color=ec)
            box[key] = dict(l=(x-r, y), r=(x+r, y), t=(x, y+r), b=(x, y-r))
    def arrow(p, q, style="-|>", ls="-", color="#222"):
        ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=7, lw=0.9, color=color, ls=ls, shrinkA=0, shrinkB=0))
    for a, b, kind, label in flows:
        A, B = box[a], box[b]
        if kind == "h":
            arrow(A["r"], B["l"])
        elif kind == "elbow":
            x1, y1 = A["r"]; x2, y2 = B["l"]; xm = (x1+x2)/2
            ax.plot([x1, xm, xm], [y1, y1, y2], color="#222", lw=0.9); arrow((xm, y2), (x2, y2))
        elif kind == "up":
            arrow(A["t"], B["b"])
        elif kind == "down_dash":
            arrow(A["b"], B["t"], ls=(0, (3, 2)), color="#555")
        if label:
            mx, my = ((A["r"][0]+B["l"][0])/2, A["r"][1]+0.07) if kind in ("h",) else ((A["t"][0]+0.07, (A["t"][1]+B["b"][1])/2) if kind in ("up", "down_dash") else (0, 0))
            if kind in ("h", "up", "down_dash"): ax.text(mx, my, label, fontsize=5.5, color="#333", ha="center" if kind == "h" else "left", va="bottom" if kind == "h" else "center")
    for key, txt in markers.items():
        x, y = box[key]["t"] if elems[key][0] != "task" else (box[key]["r"][0]-0.02, box[key]["t"][1]-0.02)
        ax.add_patch(Circle((x, y), 0.085, fc=color_marker, ec="white", lw=0.8, zorder=5)); ax.text(x, y, txt, ha="center", va="center", fontsize=5.5, color="white", weight="bold", zorder=6)
    for i, n in enumerate(notes):
        ax.text(0.1, 0.30 - i*0.14, n, fontsize=6.1, color="#333", va="center")
    fig.savefig(fname, dpi=200); plt.close(fig)

def bpmn_diagrams():
    L1 = ["Customer", "Online\noperator", "Store staff", "Courier", "Manager"]
    E = {"s": ("start", "Customer", 0, ""), "t1": ("task", "Customer", 1, "Order on website\nor Instagram"),
         "t2": ("task", "Online\noperator", 2, "Retype order;\nmessage stores\nabout size"), "t3": ("task", "Store staff", 3, "Check shelf\nand reply\nby message"),
         "g": ("gw", "Online\noperator", 4, "In stock?"), "x": ("end_bad", "Customer", 4, "Cancelled"),
         "t4": ("task", "Online\noperator", 5, "Confirm order\nand payment\nwith customer"), "t5": ("task", "Store staff", 6, "Pack order"),
         "t6": ("task", "Courier", 7, "Collect and\ndeliver (arranged\nby phone)"), "t7": ("task", "Customer", 8, "Receive\nand pay"),
         "e": ("end", "Customer", 9, "Delivered"), "m": ("task", "Manager", 2, "Build weekly\nreport by hand\nfrom sheets")}
    F = [("s", "t1", "h", ""), ("t1", "t2", "elbow", ""), ("t2", "t3", "elbow", ""), ("t3", "g", "elbow", ""), ("g", "t4", "h", "Yes"), ("g", "x", "up", "No"),
         ("t4", "t5", "elbow", ""), ("t5", "t6", "elbow", ""), ("t6", "t7", "elbow", ""), ("t7", "e", "h", ""), ("t2", "m", "down_dash", "")]
    notes = ["Pain points: 1 order retyped and stock checked by messages; 2 no live stock view, so customers wait or orders are cancelled; 3 reports built by hand.",
             "Simulated AS-IS: average order-to-dispatch time 8.6 hours; 14.3% of online orders delayed over 24 hours or cancelled."]
    bpmn("fig/fig_bpmn_asis.png", L1, E, F, notes, {"t2": "1", "t3": "2", "m": "3"}, RED)
    L2 = ["Customer", "Online\noperator / IS", "Store staff", "Courier", "Manager"]
    E2 = {"s": ("start", "Customer", 0, ""), "t1": ("task", "Customer", 1, "Order on website\nor Instagram"),
          "t2": ("task", "Online\noperator / IS", 2, "Enter order once;\nIS shows stock by\nsize and store"), "g": ("gw", "Online\noperator / IS", 3, "In stock?"),
          "x": ("end_bad", "Customer", 3, "Other size"), "t3": ("task", "Online\noperator / IS", 4, "IS assigns\nstore and sends\nmobile alert"),
          "t4": ("task", "Store staff", 5, "Pick and pack\n(alert on phone)"), "t5": ("task", "Online\noperator / IS", 6, "Status updates\nautomatically;\ncustomer notified"),
          "t6": ("task", "Courier", 7, "Deliver and\nconfirm in IS"), "t7": ("task", "Customer", 8, "Receive\nand pay"), "e": ("end", "Customer", 9, "Delivered"),
          "m": ("task", "Manager", 4, "Monitor KPI\ndashboard")}
    F2 = [("s", "t1", "h", ""), ("t1", "t2", "elbow", ""), ("t2", "g", "h", ""), ("g", "t3", "h", "Yes"), ("g", "x", "up", "No"), ("t3", "t4", "elbow", ""), ("t4", "t5", "elbow", ""),
          ("t5", "t6", "elbow", ""), ("t6", "t7", "elbow", ""), ("t7", "e", "h", ""), ("t3", "m", "down_dash", "")]
    notes2 = ["Improvements: A order entered once, live stock by size and store; B automatic store assignment and alerts replace messages; C dashboard replaces manual reports.",
              "TO-BE target (team estimate to be confirmed in a pilot): average order-to-dispatch time about 3 hours."]
    bpmn("fig/fig_bpmn_tobe.png", L2, E2, F2, notes2, {"t2": "A", "t3": "B", "m": "C"}, GREEN)

# =============== 3. ERD and architecture (graphviz) ===============
def table_node(name, fields, color=BLUE):
    rows = "".join(f'<TR><TD ALIGN="LEFT" PORT="{f.split()[0]}"><FONT POINT-SIZE="9">{f}</FONT></TD></TR>' for f in fields)
    return f'{name} [shape=plaintext label=<<TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" CELLPADDING="3"><TR><TD BGCOLOR="{color}"><FONT COLOR="white" POINT-SIZE="10"><B>{name}</B></FONT></TD></TR>{rows}</TABLE>>];'
def erd():
    T = {"Customers": ["customer_id (PK)", "name", "phone", "city", "created_at"],
         "Products": ["product_id (PK)", "name", "category", "price"],
         "ProductVariants": ["variant_id (PK)", "product_id (FK)", "size", "colour"],
         "Stores": ["store_id (PK)", "name", "city"],
         "Inventory": ["store_id (PK, FK)", "variant_id (PK, FK)", "stock_qty", "reorder_level"],
         "Orders": ["order_id (PK)", "customer_id (FK)", "store_id (FK)", "channel", "status", "created_at", "shipped_at", "delivered_at", "total"],
         "OrderItems": ["order_item_id (PK)", "order_id (FK)", "variant_id (FK)", "quantity", "unit_price"],
         "Returns": ["return_id (PK)", "order_item_id (FK)", "reason", "returned_at"]}
    dot = 'digraph G { rankdir=LR; nodesep=0.35; ranksep=0.7; node [fontname="DejaVu Sans"]; edge [fontname="DejaVu Sans", fontsize=9, arrowhead=crow, arrowtail=none, dir=both, arrowtail=tee, color="#555555"];\n'
    for n, f in T.items(): dot += table_node(n, f, NAVY if n in ("Orders", "OrderItems", "Inventory") else BLUE) + "\n"
    for a, b in [("Customers", "Orders"), ("Stores", "Orders"), ("Orders", "OrderItems"), ("ProductVariants", "OrderItems"), ("Products", "ProductVariants"),
                 ("Stores", "Inventory"), ("ProductVariants", "Inventory"), ("OrderItems", "Returns")]:
        dot += f"{a} -> {b};\n"
    dot += "}"
    open("fig/erd.dot", "w").write(dot); subprocess.run(["dot", "-Tpng", "-Gdpi=200", "fig/erd.dot", "-o", "fig/fig_erd.png"], check=True)
def arch():
    dot = '''digraph A { rankdir=LR; nodesep=0.3; ranksep=0.55; compound=true; fontname="DejaVu Sans";
node [shape=box, style="rounded,filled", fontname="DejaVu Sans", fontsize=10, fillcolor="#FFFFFF", color="#1F3864", penwidth=1.3];
edge [fontname="DejaVu Sans", fontsize=8.5, color="#555555"];
subgraph cluster_users { label="Users"; style="rounded"; color="#7F7F7F"; fontsize=10;
  cust [label="Customer\\n(website, Instagram)"]; op [label="Online operator"]; st [label="Store staff\\n(mobile)"]; mg [label="Manager"]; }
subgraph cluster_cloud { label="Cloud hosting"; style="rounded,filled"; fillcolor="#F1F4F9"; color="#2F5496"; fontsize=10;
  app [label="Web application\\n(orders, stock check,\\nstatus, returns)", fillcolor="#FFF4D6"];
  db [label="Central database\\n(8 tables; SQLite in the\\nprototype, cloud SQL later)", shape=cylinder, fillcolor="#FFF4D6"];
  bi [label="BI dashboard\\n(KPIs, forecast)", fillcolor="#FFF4D6"]; }
subgraph cluster_ext { label="External services (APIs)"; style="rounded"; color="#7F7F7F"; fontsize=10;
  pay [label="Payment gateway"]; cour [label="Courier or delivery\\nservice"]; msg [label="Email / messaging\\nnotifications"]; }
cust -> app [label="orders"]; op -> app; st -> app [label="alerts, packing"]; mg -> bi [label="decisions"];
app -> db [dir=both]; db -> bi; app -> pay [label="REST API"]; app -> cour [label="REST API"]; app -> msg [label="API"];
}'''
    open("fig/arch.dot", "w").write(dot); subprocess.run(["dot", "-Tpng", "-Gdpi=200", "fig/arch.dot", "-o", "fig/fig_arch.png"], check=True)

# =============== 4. Dashboard ===============
def dashboard():
    R = json.load(open("data/results.json"))["kpi"]; con = sqlite3.connect("data/qazaq_republic.db")
    m = pd.read_sql_query("""SELECT substr(created_at,1,7) AS month, channel, SUM(total) AS rev FROM Orders WHERE status='delivered' GROUP BY month, channel""", con)
    pv = m.pivot(index="month", columns="channel", values="rev").fillna(0); pv = pv.iloc[-12:]
    share = 100*pv["online"]/(pv["online"]+pv["store"])
    fig = plt.figure(figsize=(9.6, 5.8)); gt = fig.add_gridspec(1, 6, left=0.04, right=0.98, top=0.90, bottom=0.76, wspace=0.12); gs = fig.add_gridspec(2, 6, left=0.07, right=0.98, top=0.68, bottom=0.10, hspace=0.62, wspace=1.0)
    tiles = [("Online share of revenue", f'{R["online_share"]}%', "target 20%", ORANGE), ("Avg online processing", f'{R["avg_hours"]} h', f'{R["pct_over_24h"]}% over 24 h', RED),
             ("Stock-out rate", f'{R["stockout_rate"]}%', "variants at zero stock", BLUE), ("Return rate", f'{R["return_rate_all"]}%', f'online {R["return_rate_online"]}%, store {R["return_rate_store"]}%', BLUE),
             ("Repeat customers", f'{R["repeat"]}%', "2+ orders in 12 months", BLUE), ("Revenue, 12 months", f'{R["revenue_12m"]/1e6:.1f}M', f'online {R["online_revenue_12m"]/1e6:.1f}M KZT', NAVY)]
    for i, (t, v, s, c) in enumerate(tiles):
        ax = fig.add_subplot(gt[0, i]); ax.axis("off"); ax.add_patch(Rectangle((0, 0), 1, 1, fc="#F7F7F7", ec=c, lw=2.2, transform=ax.transAxes))
        ax.text(0.5, 0.80, t, ha="center", fontsize=6.8, color="#333", transform=ax.transAxes, weight="bold"); ax.text(0.5, 0.45, v, ha="center", va="center", fontsize=15, color=c, weight="bold", transform=ax.transAxes)
        ax.text(0.5, 0.12, s, ha="center", fontsize=6.4, color="#555", transform=ax.transAxes)
    ax = fig.add_subplot(gs[0, :3]); ax.plot(range(12), share.values, color=ORANGE, marker="o", lw=2); ax.axhline(20, color=RED, ls="--", lw=1); ax.text(0.1, 20.4, "target 20%", color=RED, fontsize=7)
    ax.set_xticks(range(12)); ax.set_xticklabels([x[2:] for x in pv.index], fontsize=7, rotation=45); ax.set_title("Online share of revenue by month (%)", fontsize=9); ax.set_ylim(0, 28); ax.grid(alpha=.25); ax.tick_params(labelsize=7)
    ax = fig.add_subplot(gs[0, 3:]); ax.bar(range(12), pv["store"]/1e6, color=BLUE, label="Store"); ax.bar(range(12), pv["online"]/1e6, bottom=pv["store"]/1e6, color=ORANGE, label="Online")
    ax.set_xticks(range(12)); ax.set_xticklabels([x[2:] for x in pv.index], fontsize=7, rotation=45); ax.set_title("Revenue per channel (M KZT)", fontsize=9); ax.set_ylim(0, 21); ax.legend(fontsize=7, loc="upper center", ncol=2); ax.tick_params(labelsize=7); ax.grid(axis="y", alpha=.25)
    sz = R["stockout_by_size"]; order = ["XS", "S", "M", "L", "XL", "4-5Y", "6-7Y", "8-9Y", "One size"]
    ax = fig.add_subplot(gs[1, :3]); ax.bar(order, [sz[k] for k in order], color=[RED if sz[k] >= 7 else BLUE for k in order]); ax.set_title("Stock-out rate by size (% of store-variant rows)", fontsize=9); ax.tick_params(labelsize=7); ax.grid(axis="y", alpha=.25)
    for l in ax.get_xticklabels(): l.set_rotation(30)
    rr = pd.DataFrame(json.load(open("data/results.json"))["res"]["Q5"])
    ax = fig.add_subplot(gs[1, 3:]); ax.barh(rr.category[::-1], rr.return_rate_pct[::-1], color=BLUE); ax.set_title("Return rate by category (%)", fontsize=9); ax.tick_params(labelsize=7); ax.grid(axis="x", alpha=.25)
    for i, v in enumerate(rr.return_rate_pct[::-1]): ax.text(v+0.1, i, f"{v}", va="center", fontsize=7)
    fig.suptitle("Qazaq Republic online channel dashboard (simulated data, 01.12.2025 - 30.11.2026)", fontsize=10.5, weight="bold", color=NAVY, y=0.985)
    fig.savefig("fig/fig_dashboard.png", dpi=200, bbox_inches="tight"); plt.close(fig)

# =============== 5. SQL results screenshot ===============
def sqlshot():
    res = json.load(open("data/results.json"))["res"]
    titles = {"Q1": "Q1 Top 5 products by revenue (KZT, last 12 months)", "Q2": "Q2 Online order processing time", "Q3": "Q3 Online share of revenue",
              "Q4": "Q4 Stores with most sizes at or below reorder level", "Q5": "Q5 Return rate by category"}
    lines = []
    for k in ["Q1", "Q2", "Q3", "Q4", "Q5"]:
        lines.append(("title", titles[k])); lines += [("row", l) for l in pd.DataFrame(res[k]).to_string(index=False).split("\n")]; lines.append(("gap", ""))
    h = 0.17*len(lines) + 0.5
    fig = plt.figure(figsize=(7.4, h)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 7.4); ax.set_ylim(0, h); ax.axis("off")
    ax.add_patch(Rectangle((0, h-0.34), 7.4, 0.34, fc="#2B2B2B")); ax.text(0.12, h-0.17, "sqlite3 qazaq_republic.db   |   queries.sql   |   results", color="#DDD", fontsize=7.5, va="center", family="DejaVu Sans Mono")
    ax.add_patch(Rectangle((0, 0), 7.4, h-0.34, fc="#1E1E1E")); y = h-0.55
    for kind, t in lines:
        if kind == "title": ax.text(0.12, y, "-- "+t, color="#6A9955", fontsize=7.4, family="DejaVu Sans Mono", va="center", weight="bold")
        elif kind == "row": ax.text(0.12, y, t, color="#D4D4D4", fontsize=7.2, family="DejaVu Sans Mono", va="center")
        y -= 0.17
    fig.savefig("fig/fig_sql.png", dpi=200); plt.close(fig)

value_chain(); bpmn_diagrams(); erd(); arch(); dashboard(); sqlshot()
print("done")
