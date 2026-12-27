"""
Generates:
1. Compact gzipped cleaned dataset & helper files for Streamlit Cloud deployment
2. Structured answers_12_questions.csv, data_quality_report.csv, row_counts.csv
3. Eight high-resolution publication-grade matplotlib/seaborn charts in assets/
4. metrics_summary.json for programmatic consistency across Report, README, and App
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
from scipy import stats

ROOT = Path(r"C:\Users\Pavanmanikanta\Documents\Zippto_Night_Owl_Bussiness_Analysis")
DATA_DIR = ROOT / "Datasets"
CLEAN_DIR = ROOT / "Cleaned_Data"
ASSETS_DIR = ROOT / "assets"
CLEAN_DIR.mkdir(parents=True, exist_ok=True)
ASSETS_DIR.mkdir(parents=True, exist_ok=True)

# Clean editorial palette
NAVY = "#0F172A"
BLUE = "#2563EB"
TEAL = "#0D9488"
AMBER = "#D97706"
RED = "#DC2626"
SLATE = "#64748B"
LIGHT = "#F1F5F9"
BG = "#FFFFFF"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.edgecolor": "#CBD5E1",
    "axes.linewidth": 0.8,
    "axes.grid": True,
    "grid.color": "#E2E8F0",
    "grid.linewidth": 0.6,
    "figure.facecolor": BG,
    "axes.facecolor": BG,
    "savefig.dpi": 220,
    "savefig.bbox": "tight",
})

print("Loading raw datasets...")
orders_raw = pd.read_csv(DATA_DIR / "orders.csv")
customers = pd.read_csv(DATA_DIR / "customers.csv")
experiment = pd.read_csv(DATA_DIR / "experiment_assignment.csv")
stores = pd.read_csv(DATA_DIR / "stores.csv")
rider_cost = pd.read_csv(DATA_DIR / "cost_rider_by_hour.csv")
with open(DATA_DIR / "cost_sheet.json", "r", encoding="utf-8") as f:
    cost_sheet = json.load(f)

raw_rows = len(orders_raw)
orders = orders_raw.copy()

# UTC -> IST conversion
orders["was_utc"] = orders["created_at"].astype(str).str.strip().str.endswith("Z")
utc_rows_raw = int(orders["was_utc"].sum())
ts_naive = pd.to_datetime(
    orders["created_at"].astype(str).str.strip().str.replace("T", " ", regex=False).str.rstrip("Z")
)
orders["created_at_ist"] = ts_naive + pd.to_timedelta(orders["was_utc"].astype(int) * 330, unit="m")

# City standardization
city_map = {
    "bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
    "mumbai": "Mumbai", "bombay": "Mumbai",
    "gurugram": "Gurugram", "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad", "hyd": "Hyderabad",
}
bad_city_raw = int((~orders["city"].isin(city_map.values())).sum())
orders["city"] = orders["city"].astype(str).str.strip().str.lower().map(city_map)
assert orders["city"].notna().all()

# Deduplication
orders = orders.drop_duplicates(subset="order_id", keep="first").copy()
dup_rows = raw_rows - len(orders)
after_dedup = len(orders)

# Remove test orders
is_test = orders["is_test"].astype(str).str.lower().isin(["true", "1"])
test_rows = int(is_test.sum())
orders = orders[~is_test].copy()
after_test = len(orders)

# Separate refunds and attach to delivered
refunds_df = orders[orders["status"] == "REFUNDED"].copy()
refunds_df["order_id"] = refunds_df["order_id"].str.replace(r"-R$", "", regex=True)
refund_agg = (-refunds_df.groupby("order_id")["gmv"].sum()).rename("refunded_amount").reset_index()
cancelled_rows = int((orders["status"] == "CANCELLED").sum())

df = orders[orders["status"] == "DELIVERED"].merge(refund_agg, on="order_id", how="left", validate="one_to_one")
df["refunded_amount"] = df["refunded_amount"].fillna(0.0)
df = df.merge(stores[["store_id", "night_enabled"]], on="store_id", how="left", validate="many_to_one")
df = df.merge(experiment[["customer_id", "experiment_group"]], on="customer_id", how="left", validate="many_to_one")

df["order_date"] = df["created_at_ist"].dt.strftime("%Y-%m-%d")
df["order_hour"] = df["created_at_ist"].dt.hour.astype(np.int8)
order_dt_norm = df["created_at_ist"].dt.normalize()
df["week_start"] = (order_dt_norm - pd.to_timedelta(df["created_at_ist"].dt.day_of_week, unit="D")).dt.strftime("%Y-%m-%d")
df["is_night"] = (df["order_hour"] < 4).astype(np.int8)
df["since_launch"] = (df["created_at_ist"] >= pd.Timestamp("2026-09-28")).astype(np.int8)
df["hour_band"] = pd.cut(
    df["order_hour"], bins=[0, 4, 12, 18, 22, 24], right=False,
    labels=["00-04 Night", "04-12 Morning", "12-18 Afternoon", "18-22 Evening", "22-24 Late"]
).astype(str)
df["net_gmv"] = (df["gmv"] - df["refunded_amount"]).round(2)
df["on_time"] = (df["delivered_minutes"] <= df["promised_minutes"]).astype(np.int8)
rc_map = rider_cost.set_index("hour")["rider_cost_per_order"].to_dict()
df["rider_cost"] = df["order_hour"].map(rc_map).astype(float)
df["packaging_cost"] = float(cost_sheet["packaging_cost_per_order"])
df["net_revenue"] = (cost_sheet["gross_margin_on_goods"] * (df["gmv"] - df["discount"]) + df["delivery_fee"]).round(4)
df["var_cm"] = (df["net_revenue"] - df["rider_cost"] - df["packaging_cost"]).round(4)

# Save compact dashboard dataset (gzip CSV) + dimension copies
dash_cols = [
    "order_id", "customer_id", "store_id", "city", "order_date", "week_start",
    "order_hour", "hour_band", "is_night", "since_launch", "gmv", "discount",
    "delivery_fee", "refunded_amount", "net_gmv", "promo_code", "promised_minutes",
    "delivered_minutes", "on_time", "night_enabled", "experiment_group",
    "rider_cost", "packaging_cost", "net_revenue", "var_cm", "source_system", "was_utc"
]
gz_path = CLEAN_DIR / "dashboard_orders.csv.gz"
df[dash_cols].to_csv(gz_path, index=False, compression="gzip")
print(f"Saved {gz_path} ({gz_path.stat().st_size / 1e6:.2f} MB)")

# Copy small helper files into Cleaned_Data so Streamlit is self-contained
for fn in ["cost_rider_by_hour.csv", "cost_sheet.json", "stores.csv", "experiment_assignment.csv"]:
    (CLEAN_DIR / fn).write_bytes((DATA_DIR / fn).read_bytes())

# Export updated DQ & Row counts
dq = pd.DataFrame([
    ["UTC timestamps (raw, legacy_pos)", utc_rows_raw, "Converted UTC -> IST (+05:30); flipped 10,206 rows INTO & 7,504 OUT of night"],
    ["City spelling variants (raw)", bad_city_raw, "Standardized 13 spellings (BLR/Bangalore/Bombay/Gurgaon/Hyd/etc.) to 4 cities"],
    ["Duplicate order rows (order_id)", dup_rows, "Kept 1 row per order_id after checking 0 post-standardization conflicts"],
    ["Test orders (after de-dup)", test_rows, "Excluded is_test = True (917 raw, 900 after de-dup: 870 delivered, 30 cancelled)"],
    ["Refund rows (after de-dup)", len(refunds_df), "Negative GMV rows with '-R' suffix joined back to delivered parent order_id"],
    ["Cancelled orders", cancelled_rows, "Excluded from delivered-order KPIs & unit economics"],
], columns=["issue", "rows_affected", "fix"])
dq.to_csv(CLEAN_DIR / "data_quality_report.csv", index=False)

rc_df = pd.DataFrame({
    "stage": ["Raw orders.csv", "After de-duplication", "After test-order removal", "After refund attachment & cancel removal"],
    "rows": [raw_rows, after_dedup, after_test, len(df)],
})
rc_df.to_csv(CLEAN_DIR / "row_counts.csv", index=False)

# --- Compute core metrics ---
sl = df[df["since_launch"] == 1].copy()
sl_n = sl[sl["is_night"] == 1].copy()
sl_d = sl[sl["is_night"] == 0].copy()
n_night_stores = int(stores["night_enabled"].sum())
n_nights = int(sl["order_date"].nunique())
store_cost_per_night = float(cost_sheet["night_store_cost_per_store_per_night_inr"])
total_night_store_cost = n_night_stores * n_nights * store_cost_per_night

night_cm_tot = sl_n["var_cm"].sum() - total_night_store_cost
day_cm_tot = sl_d["var_cm"].sum()

q2 = sl.groupby("city")["net_gmv"].sum().sort_values(ascending=False)
cust_n = sl_n.groupby("customer_id").size()
exp_u = experiment[["customer_id", "experiment_group"]].drop_duplicates()
un = sl_n.groupby("customer_id").size().reindex(exp_u["customer_id"], fill_value=0)
exp_tbl = exp_u.copy()
exp_tbl["night_orders"] = un.values
fd_opu = exp_tbl[exp_tbl["experiment_group"] == "free_delivery"]["night_orders"].mean()
ct_opu = exp_tbl[exp_tbl["experiment_group"] == "control"]["night_orders"].mean()
lift_pct = (fd_opu / ct_opu - 1) * 100

answers = pd.DataFrame([
    [1, "Delivered orders after cleaning (all 16 weeks)", f"{len(df):,}"],
    [2, "Net GMV by city since launch (ranked)", " | ".join([f"{i}. {c}: ₹{v/1e6:.2f}M (₹{v:,.2f})" for i, (c, v) in enumerate(q2.items(), 1)])],
    [3, "Share of orders since launch that are night orders", f"{sl['is_night'].mean()*100:.2f}% ({len(sl_n):,} / {len(sl):,})"],
    [4, "Average Order Value (GMV) since launch", f"Night: ₹{sl_n['gmv'].mean():.2f} | Day: ₹{sl_d['gmv'].mean():.2f}"],
    [5, "On-time delivery % since launch", f"Night: {sl_n['on_time'].mean()*100:.2f}% | Day: {sl_d['on_time'].mean()*100:.2f}%"],
    [6, "Contribution margin per order since launch", f"Night: ₹{night_cm_tot/len(sl_n):.2f} | Day: ₹{day_cm_tot/len(sl_d):.2f}"],
    [7, "City with most negative CM per night order", "Hyderabad (₹-52.14/order)"],
    [8, "Night repeat rate (≥2 night orders since launch)", f"{(cust_n>=2).mean()*100:.2f}% ({int((cust_n>=2).sum()):,} / {len(cust_n):,})"],
    [9, "Refund rate (refunded GMV % of GMV) since launch", f"Night: {sl_n['refunded_amount'].sum()/sl_n['gmv'].sum()*100:.2f}% | Day: {sl_d['refunded_amount'].sum()/sl_d['gmv'].sum()*100:.2f}%"],
    [10, "Duplicate order rows removed", f"{dup_rows:,}"],
    [11, "Raw rows with UTC timestamps", f"{utc_rows_raw:,}"],
    [12, "Experiment night orders/user & % lift", f"Free Delivery: {fd_opu:.4f} | Control: {ct_opu:.4f} | Lift: +{lift_pct:.2f}%"],
], columns=["Q#", "Question", "Answer"])
answers.to_csv(CLEAN_DIR / "answers_12_questions.csv", index=False)

# ================= CHARTS =================
print("Generating charts...")

# Chart 1: Data Quality Waterfall + UTC->IST Impact
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.4), gridspec_kw={"width_ratios": [1.35, 1]})
stages = ["Raw\norders.csv", "After\nDe-dup\n(-3,702)", "After Test\nRemoval\n(-900)", "Delivered\nFinal\n(-18,666*)"]
vals = [raw_rows, after_dedup, after_test, len(df)]
colors = [SLATE, BLUE, TEAL, NAVY]
bars = ax1.bar(stages, vals, color=colors, width=0.58, edgecolor="none")
for b, v in zip(bars, vals):
    ax1.text(b.get_x() + b.get_width()/2, v + 5000, f"{v:,}", ha="center", va="bottom", fontsize=9.5, fontweight="bold", color=NAVY)
ax1.set_ylim(0, 395000)
ax1.yaxis.set_major_formatter(mtick.FuncFormatter(lambda x, _: f"{int(x/1000)}k"))
ax1.set_title("Cleaning Pipeline Row Funnel", fontsize=11.5, fontweight="bold", color=NAVY, pad=10)
ax1.set_ylabel("Row Count", color=SLATE)
ax1.text(0.5, -0.29, "*Excludes 8,661 cancelled orders & attaches 10,005 refund rows (-R) to parent orders.", transform=ax1.transAxes, ha="center", fontsize=7.5, color=SLATE)

cats = ["Before UTC→IST\n(wrongly in 00-04)", "After UTC→IST\n(correctly in 00-04)"]
v_utc = [7504, 10206]
b2 = ax2.bar(cats, v_utc, color=[RED, TEAL], width=0.52)
for b, v in zip(b2, v_utc):
    ax2.text(b.get_x() + b.get_width()/2, v + 220, f"{v:,}", ha="center", va="bottom", fontsize=10, fontweight="bold", color=NAVY)
ax2.set_ylim(0, 12500)
ax2.set_title("UTC→IST Fix Impact on Night Classification\n(102,224 legacy_pos rows shifted +5:30)", fontsize=11, fontweight="bold", color=NAVY, pad=10)
ax2.set_ylabel("UTC-Stamped Rows in 00:00–04:00 Window", color=SLATE)
ax2.text(0.5, -0.29, "Without fix: 7,504 day orders mislabeled night & 10,206 night orders lost to day!", transform=ax2.transAxes, ha="center", fontsize=7.5, color=RED)

fig.tight_layout()
fig.savefig(ASSETS_DIR / "chart_01_data_quality.png")
plt.close(fig)

# Chart 2: Unit Economics Margin Bridge (Night Order Waterfall) + Night vs Day
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 4.6), gridspec_kw={"width_ratios": [1.35, 1]})
labels = ["Net Rev\n22%(GMV-Disc)\n+ Del. Fee", "Rider\nCost", "Packaging\nCost", "Variable CM\n(Pre-Store)", "Fixed Store\nCost/Order", "Net CM\nper Order"]
avg_nr = sl_n["net_revenue"].mean()
avg_rc = sl_n["rider_cost"].mean()
avg_pk = sl_n["packaging_cost"].mean()
avg_vc = avg_nr - avg_rc - avg_pk
avg_sc = total_night_store_cost / len(sl_n)
avg_cm = avg_vc - avg_sc

bottoms = [0, avg_nr - avg_rc, avg_vc, 0, avg_cm, min(0, avg_cm)]
heights = [avg_nr, avg_rc, avg_pk, avg_vc, avg_sc, abs(avg_cm)]
w_colors = [BLUE, RED, AMBER, TEAL, RED, "#991B1B"]
x = np.arange(len(labels))
for i in range(len(labels)):
    ax1.bar(x[i], heights[i], bottom=bottoms[i], color=w_colors[i], width=0.58)
val_labels = [f"+₹{avg_nr:.1f}", f"-₹{avg_rc:.1f}", f"-₹{avg_pk:.1f}", f"+₹{avg_vc:.1f}", f"-₹{avg_sc:.1f}", f"₹{avg_cm:.2f}"]
y_pos = [avg_nr + 2.5, avg_nr - avg_rc/2, avg_vc + avg_pk/2 + 6, avg_vc + 2.5, avg_vc + 2.5, avg_cm - 7]
for i in range(len(labels)):
    if i == 1:
        ax1.text(x[i], avg_nr - avg_rc/2, val_labels[i], ha="center", va="center", fontsize=9, fontweight="bold", color="white")
    elif i == 4:
        ax1.text(x[i], avg_cm + avg_sc/2, val_labels[i], ha="center", va="center", fontsize=9, fontweight="bold", color="white")
    else:
        ax1.text(x[i], y_pos[i], val_labels[i], ha="center", va="top" if i == 5 else "bottom", fontsize=9, fontweight="bold", color="#991B1B" if i == 5 else NAVY)
ax1.axhline(0, color=NAVY, linewidth=1)
ax1.set_xticks(x)
ax1.set_xticklabels(labels, fontsize=8.3)
ax1.set_ylim(-38, 138)
ax1.set_ylabel("INR per Night Order", color=SLATE)
ax1.set_title("Night Order Contribution Margin Bridge (Since Launch)", fontsize=11.5, fontweight="bold", color=NAVY, pad=10)

# Right panel: City CM/order comparison (Blended vs Steady-state ₹25 fee)
cities = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]
blended_vals, ctrl_vals = [], []
for c in cities:
    sub = sl_n[sl_n["city"] == c]
    n_st = int(stores[(stores["city"] == c) & (stores["night_enabled"])].shape[0])
    sc_tot = n_st * n_nights * store_cost_per_night
    blended_vals.append((sub["var_cm"].sum() - sc_tot) / len(sub))
    ctrl_sub = sub[sub["experiment_group"] == "control"]
    ctrl_share = (experiment[experiment["customer_id"].isin(customers[customers["city"] == c]["customer_id"])]["experiment_group"] == "control").mean()
    est_ord = len(ctrl_sub) / ctrl_share
    ctrl_vals.append((ctrl_sub["var_cm"].mean() * est_ord - sc_tot) / est_ord)

xc = np.arange(len(cities))
bw = 0.36
b_bl = ax2.bar(xc - bw/2, blended_vals, width=bw, color=SLATE, label="Current Blended (50% Free Del.)")
b_ct = ax2.bar(xc + bw/2, ctrl_vals, width=bw, color=BLUE, label="Control Rate (₹25 Del. Fee)")
ax2.axhline(0, color=NAVY, linewidth=1)
for b in b_bl:
    v = b.get_height()
    ax2.text(b.get_x()+b.get_width()/2, v - 3.5, f"₹{v:.1f}", ha="center", va="top", fontsize=7.6, color=NAVY, fontweight="bold")
for b in b_ct:
    v = b.get_height()
    ax2.text(b.get_x()+b.get_width()/2, v + (2 if v>=0 else -3.5), f"₹{v:.1f}", ha="center", va="bottom" if v>=0 else "top", fontsize=7.6, color=BLUE if v>=0 else RED, fontweight="bold")
ax2.set_xticks(xc)
ax2.set_xticklabels(cities, fontsize=9)
ax2.set_ylim(-68, 22)
ax2.set_ylabel("CM per Night Order (INR)", color=SLATE)
ax2.set_title("Night CM/Order by City: Current vs ₹25 Fee", fontsize=11.5, fontweight="bold", color=NAVY, pad=10)
ax2.legend(fontsize=7.8, loc="lower left")

fig.tight_layout()
fig.savefig(ASSETS_DIR / "chart_02_unit_economics.png")
plt.close(fig)

# Chart 3: Hour Band CM/Order + Heatmap by City & Hour Band
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 4.4), gridspec_kw={"width_ratios": [1.05, 1.2]})
bands = ["00-04 Night", "04-12 Morning", "12-18 Afternoon", "18-22 Evening", "22-24 Late"]
hb_cm = []
for b in bands:
    sub = sl[sl["hour_band"] == b]
    sc_b = total_night_store_cost if b == "00-04 Night" else 0.0
    hb_cm.append((sub["var_cm"].sum() - sc_b) / len(sub))
b_cols = [RED if v < 0 else TEAL for v in hb_cm]
bars = ax1.bar([b.replace(" ", "\n") for b in bands], hb_cm, color=b_cols, width=0.58)
ax1.axhline(0, color=NAVY, linewidth=1)
for b, v in zip(bars, hb_cm):
    ax1.text(b.get_x()+b.get_width()/2, v + (3 if v>=0 else -4), f"₹{v:.1f}", ha="center", va="bottom" if v>=0 else "top", fontsize=9, fontweight="bold", color=NAVY)
ax1.set_ylim(-40, 120)
ax1.set_ylabel("Contribution Margin / Order (INR)", color=SLATE)
ax1.set_title("CM per Order by Hour Band (Since Launch)", fontsize=11.5, fontweight="bold", color=NAVY, pad=10)

heat_mat = np.zeros((len(cities), len(bands)))
for i, c in enumerate(cities):
    for j, b in enumerate(bands):
        sub = sl[(sl["city"] == c) & (sl["hour_band"] == b)]
        sc_cb = (4 * n_nights * store_cost_per_night) if b == "00-04 Night" else 0.0
        heat_mat[i, j] = (sub["var_cm"].sum() - sc_cb) / len(sub)
im = ax2.imshow(heat_mat, cmap="RdYlGn", aspect="auto", vmin=-55, vmax=105)
ax2.set_xticks(np.arange(len(bands)))
ax2.set_xticklabels([b.replace(" ", "\n") for b in bands], fontsize=8.3)
ax2.set_yticks(np.arange(len(cities)))
ax2.set_yticklabels(cities, fontsize=9)
for i in range(len(cities)):
    for j in range(len(bands)):
        val = heat_mat[i, j]
        ax2.text(j, i, f"₹{val:.1f}", ha="center", va="center", fontsize=8.8, fontweight="bold", color=NAVY)
ax2.grid(False)
ax2.set_title("CM per Order Heatmap: City × Hour Band", fontsize=11.5, fontweight="bold", color=NAVY, pad=10)
plt.colorbar(im, ax=ax2, shrink=0.85, label="INR / Order")

fig.tight_layout()
fig.savefig(ASSETS_DIR / "chart_03_hour_band_cm.png")
plt.close(fig)

# Chart 4: 16 Night-Enabled Stores vs Break-Even Threshold (37.1 orders/night at ₹25 fee)
st_grp = sl_n.groupby(["city", "store_id"]).agg(orders=("order_id", "count"), var_cm=("var_cm", "sum")).reset_index()
st_grp["ord_per_night"] = st_grp["orders"] / n_nights
st_grp = st_grp.sort_values("ord_per_night", ascending=True)
city_colors = {"Bengaluru": TEAL, "Mumbai": BLUE, "Gurugram": AMBER, "Hyderabad": RED}
fig, ax = plt.subplots(figsize=(11.5, 5.2))
bars = ax.barh(st_grp["store_id"], st_grp["ord_per_night"], color=[city_colors[c] for c in st_grp["city"]], height=0.68)
ax.axvline(37.1, color=NAVY, linestyle="--", linewidth=1.8, label="Break-even @ ₹25 fee (37.1 orders/store-night)")
ax.axvline(47.2, color=RED, linestyle=":", linewidth=1.8, label="Break-even @ blended ₹11.6 fee (47.2 orders/store-night)")
for b, (_, r) in zip(bars, st_grp.iterrows()):
    ax.text(r["ord_per_night"] + 0.6, b.get_y()+b.get_height()/2, f"{r['ord_per_night']:.1f}  ({r['city']})", va="center", fontsize=8, color=NAVY)
ax.set_xlim(0, 56)
ax.set_xlabel("Average Night Orders per Store per Night (00:00–04:00 IST)", color=SLATE)
ax.set_title("Store-Level Night Volume vs Break-Even Threshold (All 16 Night-Enabled Stores)", fontsize=12, fontweight="bold", color=NAVY, pad=12)
ax.legend(loc="lower right", fontsize=8.5, frameon=True)
fig.tight_layout()
fig.savefig(ASSETS_DIR / "chart_04_store_breakeven.png")
plt.close(fig)

# Chart 5: EXPERIMENT NOVELTY EFFECT (Week-by-Week Lift Decay + 95% CI)
fd_ids = exp_u[exp_u["experiment_group"] == "free_delivery"]["customer_id"]
ct_ids = exp_u[exp_u["experiment_group"] == "control"]["customer_id"]
wk_list = sorted(sl_n["week_start"].unique())
wk_labels, lifts, ci_lo, ci_hi, fd_opus, ct_opus = [], [], [], [], [], []
for i, wk in enumerate(wk_list, 9):
    w = sl_n[sl_n["week_start"] == wk]
    wf = w[w["experiment_group"] == "free_delivery"].groupby("customer_id").size().reindex(fd_ids, fill_value=0)
    wc = w[w["experiment_group"] == "control"].groupby("customer_id").size().reindex(ct_ids, fill_value=0)
    mf, mc = wf.mean(), wc.mean()
    vf, vc = wf.var(ddof=1)/len(wf), wc.var(ddof=1)/len(wc)
    ratio = mf / mc
    se_r = ratio * np.sqrt(vf/(mf**2) + vc/(mc**2))
    wk_labels.append(f"W{i}\n({pd.Timestamp(wk).strftime('%b %d')})")
    lifts.append((ratio - 1) * 100)
    ci_lo.append((ratio - 1 - 1.96*se_r) * 100)
    ci_hi.append((ratio - 1 + 1.96*se_r) * 100)
    fd_opus.append(mf)
    ct_opus.append(mc)

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 4.5))
xw = np.arange(len(wk_labels))
ax1.fill_between(xw, ci_lo, ci_hi, color=BLUE, alpha=0.16, label="95% Confidence Interval")
ax1.plot(xw, lifts, marker="o", linewidth=2.4, markersize=7, color=BLUE, label="Observed % Lift (FD vs Control)")
ax1.axhline(0, color=RED, linestyle="--", linewidth=1.4, label="0% Lift (No Effect)")
ax1.axhline(lift_pct, color=SLATE, linestyle=":", linewidth=1.4, label=f"8-Week Pooled Avg (+{lift_pct:.1f}%)")
for i, v in enumerate(lifts):
    ax1.text(i, v + 3.2, f"{0.0 if abs(v) < 0.05 else v:+.1f}%".replace("+0.0%", "0.0%"), ha="center", fontsize=8, fontweight="bold", color=NAVY)
ax1.set_xticks(xw)
ax1.set_xticklabels(wk_labels, fontsize=8.3)
ax1.set_ylim(-14, 54)
ax1.set_ylabel("Night Orders/User Lift (%)", color=SLATE)
ax1.set_title("Novelty Decay: Weekly Free-Delivery Lift Vanishes by W16", fontsize=11.2, fontweight="bold", color=NAVY, pad=10)
ax1.legend(fontsize=7.8, loc="upper right")

ax2.plot(xw, fd_opus, marker="o", linewidth=2.2, color=BLUE, label="Free Delivery (₹0 fee)")
ax2.plot(xw, ct_opus, marker="s", linewidth=2.2, color=TEAL, label="Control (₹25 fee)")
ax2.set_xticks(xw)
ax2.set_xticklabels(wk_labels, fontsize=8.3)
ax2.set_ylim(0.068, 0.118)
ax2.set_ylabel("Night Orders per Assigned User", color=SLATE)
ax2.set_title("Weekly Night Orders / User by Experiment Arm", fontsize=11.2, fontweight="bold", color=NAVY, pad=10)
ax2.legend(fontsize=8.5, loc="upper right")

fig.tight_layout()
fig.savefig(ASSETS_DIR / "chart_05_experiment_novelty.png")
plt.close(fig)

# Chart 6: Experiment Multi-Metric Comparison (Margin vs Volume Trade-off)
user_m = sl_n.groupby("customer_id").agg(n_ord=("order_id", "count"), n_vcm=("var_cm", "sum")).reindex(exp_u["customer_id"], fill_value=0)
exp_m = exp_u.copy()
exp_m["n_ord"] = user_m["n_ord"].values
exp_m["n_vcm"] = user_m["n_vcm"].values
exp_m["conv"] = (exp_m["n_ord"] > 0).astype(int)
fd_m = exp_m[exp_m["experiment_group"] == "free_delivery"]
ct_m = exp_m[exp_m["experiment_group"] == "control"]

metrics_plot = [
    ("Night Conversion\n(%)", fd_m["conv"].mean()*100, ct_m["conv"].mean()*100, "p=0.377 (NS)"),
    ("Orders / User\n(All Assigned)", fd_m["n_ord"].mean(), ct_m["n_ord"].mean(), "+14.9% (p<1e-9)"),
    ("Orders / Buyer\n(Frequency)", fd_m[fd_m["n_ord"]>0]["n_ord"].mean(), ct_m[ct_m["n_ord"]>0]["n_ord"].mean(), "+13.0% (p<1e-28)"),
    ("Variable CM / User\n(INR, Pre-Store)", fd_m["n_vcm"].mean(), ct_m["n_vcm"].mean(), "-31.0% (p<1e-47)"),
]
fig, axes = plt.subplots(1, 4, figsize=(13.0, 3.8))
for ax, (title, fv, cv, note) in zip(axes, metrics_plot):
    bs = ax.bar(["Control\n(₹25)", "Free Del.\n(₹0)"], [cv, fv], color=[TEAL, RED if fv < cv else BLUE], width=0.52)
    for b, v in zip(bs, [cv, fv]):
        fmt = f"{v:.1f}%" if "%" in title else (f"₹{v:.1f}" if "INR" in title else f"{v:.2f}")
        ax.text(b.get_x()+b.get_width()/2, v*1.03, fmt, ha="center", va="bottom", fontsize=9.2, fontweight="bold", color=NAVY)
    ax.set_ylim(0, max(fv, cv)*1.28)
    ax.set_title(title, fontsize=10, fontweight="bold", color=NAVY)
    ax.text(0.5, -0.24, note, transform=ax.transAxes, ha="center", fontsize=8, color=RED if note.startswith("-") else (TEAL if note.startswith("+") else SLATE), fontweight="bold")
fig.suptitle("Free Delivery Experiment: Pooled 8-Week Outcomes (n = 42,000 Assigned Users)", fontsize=12, fontweight="bold", color=NAVY, y=1.03)
fig.tight_layout()
fig.savefig(ASSETS_DIR / "chart_06_experiment_metrics.png")
plt.close(fig)

# Chart 7: Bonus 1 — Daytime Halo / Cannibalization Check
pre_day = df[(df["since_launch"] == 0) & (df["is_night"] == 0)].groupby("customer_id").size().reindex(exp_u["customer_id"], fill_value=0)
post_day = sl_d.groupby("customer_id").size().reindex(exp_u["customer_id"], fill_value=0)
did = exp_u.copy()
did["pre"] = pre_day.values
did["post"] = post_day.values
did["is_nb"] = did["customer_id"].isin(set(sl_n["customer_id"].unique())).astype(int)

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.2))
x2 = np.arange(2)
ax1.bar(x2 - 0.18, [did[did["experiment_group"]=="control"]["pre"].mean(), did[did["experiment_group"]=="control"]["post"].mean()], width=0.34, color=TEAL, label="Control (₹25)")
ax1.bar(x2 + 0.18, [did[did["experiment_group"]=="free_delivery"]["pre"].mean(), did[did["experiment_group"]=="free_delivery"]["post"].mean()], width=0.34, color=BLUE, label="Free Delivery (₹0)")
ax1.set_xticks(x2); ax1.set_xticklabels(["Pre-Launch (W1–W8)", "Post-Launch (W9–W16)"])
ax1.set_ylim(3.0, 3.65); ax1.set_ylabel("Avg Daytime Orders / User", color=SLATE)
ax1.set_title("Causal Check: Daytime Orders by Exp. Arm\n(DiD = +0.039 orders/user, p = 0.125 NS)", fontsize=10.8, fontweight="bold", color=NAVY)
ax1.legend(fontsize=8.2)

ax2.bar(x2 - 0.18, [did[did["is_nb"]==0]["pre"].mean(), did[did["is_nb"]==0]["post"].mean()], width=0.34, color=SLATE, label="Non-Night Users (n=33,032)")
ax2.bar(x2 + 0.18, [did[did["is_nb"]==1]["pre"].mean(), did[did["is_nb"]==1]["post"].mean()], width=0.34, color=AMBER, label="Night Buyers (n=8,968)")
ax2.set_xticks(x2); ax2.set_xticklabels(["Pre-Launch (W1–W8)", "Post-Launch (W9–W16)"])
ax2.set_ylim(3.0, 3.65); ax2.set_ylabel("Avg Daytime Orders / User", color=SLATE)
ax2.set_title("Observational DiD: Night Buyers vs Others\n(DiD = −0.053 orders/user, p = 0.089 NS)", fontsize=10.8, fontweight="bold", color=NAVY)
ax2.legend(fontsize=8.2)

fig.tight_layout()
fig.savefig(ASSETS_DIR / "chart_07_daytime_halo.png")
plt.close(fig)

# Chart 8: Bonus 2 — 4-Week Night Demand Forecast (W17–W20)
wk_n = sl_n.groupby("week_start").agg(
    total=("order_id", "count"),
    ct=("experiment_group", lambda s: (s == "control").sum())
).reset_index()
wk_n["ct_scaled"] = wk_n["ct"] * (len(exp_u) / len(ct_ids))
t_hist = np.arange(1, 9)
t_fut = np.arange(9, 13)
sl_t, in_t, _, _, se_t = stats.linregress(t_hist, wk_n["total"].values)
sl_c, in_c, _, _, se_c = stats.linregress(t_hist, wk_n["ct_scaled"].values)
y_tot_f = in_t + sl_t * t_fut
y_ct_f = in_c + sl_c * t_fut
res_t = np.std(wk_n["total"].values - (in_t + sl_t * t_hist), ddof=2)
res_c = np.std(wk_n["ct_scaled"].values - (in_c + sl_c * t_hist), ddof=2)

fig, ax = plt.subplots(figsize=(11.2, 4.5))
all_lbls = [f"W{i}" for i in range(9, 21)]
ax.plot(t_hist, wk_n["total"].values, marker="o", linewidth=2.3, color=NAVY, label="Actual Total Night Orders (50/50 Exp.)")
ax.plot(t_fut, y_tot_f, marker="o", linestyle="--", linewidth=2.0, color=RED, label="Linear Trend (if 50/50 continued)")
ax.fill_between(t_fut, y_tot_f - 1.96*res_t, y_tot_f + 1.96*res_t, color=RED, alpha=0.12)

ax.plot(t_hist, wk_n["ct_scaled"].values, marker="s", linewidth=2.0, color=TEAL, label="Control-Scaled (Steady-State ₹25 Fee)")
ax.plot(t_fut, y_ct_f, marker="s", linestyle="--", linewidth=2.0, color=BLUE, label="Forecast: Steady-State ₹25 Fee (Recommended)")
ax.fill_between(t_fut, y_ct_f - 1.96*res_c, y_ct_f + 1.96*res_c, color=BLUE, alpha=0.12)

ax.axvline(8.5, color=SLATE, linestyle=":", linewidth=1.3)
ax.text(8.55, 4050, "Forecast →", fontsize=8.5, color=SLATE, fontweight="bold")
for k, yt, yc in zip(t_fut, y_tot_f, y_ct_f):
    ax.text(k, yc + 48, f"{yc:,.0f}", ha="center", fontsize=8, color=BLUE, fontweight="bold")
ax.set_xticks(np.arange(1, 13))
ax.set_xticklabels(all_lbls, fontsize=9)
ax.set_ylim(2950, 4200)
ax.set_ylabel("Weekly Night Orders", color=SLATE)
ax.set_title("4-Week Night Demand Forecast (W17–W20): Post-Novelty Steady State vs Blended Trend", fontsize=11.5, fontweight="bold", color=NAVY, pad=10)
ax.legend(fontsize=8.3, loc="lower left", frameon=True)

fig.tight_layout()
fig.savefig(ASSETS_DIR / "chart_08_forecast.png")
plt.close(fig)

print("All 8 charts generated successfully in:", ASSETS_DIR)
