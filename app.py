import json
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from scipy import stats
import streamlit as st

st.set_page_config(
    page_title="Zippto Night Owl — Executive Analytics Dashboard",
    page_icon="🦉",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Subtle editorial styling
st.markdown(
    """
    <style>
      .stMetric {
        background: #FFFFFF;
        border: 1px solid #CBD5E1;
        border-top: 3px solid #2563EB;
        border-radius: 10px;
        padding: 10px 12px;
      }
      [data-testid="stMetricValue"], [data-testid="stMetricValue"] > div {
        font-size: 1.25rem !important;
        font-weight: 700 !important;
        color: #0F172A !important;
      }
      [data-testid="stMetricLabel"], [data-testid="stMetricLabel"] p, [data-testid="stMetricLabel"] div {
        font-size: 0.78rem !important;
        color: #334155 !important;
        font-weight: 700 !important;
      }
      .callout-box {
        background: #EFF6FF;
        border-left: 4px solid #2563EB;
        padding: 12px 16px;
        border-radius: 6px;
        color: #1E3A8A;
        margin-bottom: 14px;
      }
      .warn-box {
        background: #FEF2F2;
        border-left: 4px solid #DC2626;
        padding: 12px 16px;
        border-radius: 6px;
        color: #7F1D1D;
        margin-bottom: 14px;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

BASE_DIR = Path(__file__).resolve().parent
CLEAN_DIR = BASE_DIR / "Cleaned_Data"


@st.cache_data(show_spinner="Loading cleaned Zippto dataset (316,981 delivered orders)...")
def load_data():
    df = pd.read_csv(CLEAN_DIR / "dashboard_orders.csv.gz", compression="gzip")
    stores = pd.read_csv(CLEAN_DIR / "stores.csv")
    exp = pd.read_csv(CLEAN_DIR / "experiment_assignment.csv")
    cust = pd.read_csv(BASE_DIR / "Datasets" / "customers.csv")
    dq = pd.read_csv(CLEAN_DIR / "data_quality_report.csv")
    rc = pd.read_csv(CLEAN_DIR / "row_counts.csv")
    ans = pd.read_csv(CLEAN_DIR / "answers_12_questions.csv")
    with open(CLEAN_DIR / "cost_sheet.json", "r", encoding="utf-8") as f:
        cost_sheet = json.load(f)
    return df, stores, exp, cust, dq, rc, ans, cost_sheet


df_all, stores_df, exp_df, cust_df, dq_df, rc_df, ans_df, cost_sheet = load_data()
STORE_COST_PER_NIGHT = float(cost_sheet["night_store_cost_per_store_per_night_inr"])

# ---------------- SIDEBAR FILTERS ----------------
st.sidebar.title("🦉 Zippto Night Owl")
st.sidebar.caption("10-Minute Grocery | Midnight–4 AM IST Unit Economics & A/B Readout")

period_opt = st.sidebar.radio(
    "Time Window",
    ["Since Launch (W9–W16, Sep 28+)", "All 16 Weeks (Aug 3–Nov 22)"],
    index=0,
)

all_cities = sorted(df_all["city"].unique().tolist())
sel_cities = st.sidebar.multiselect("City", all_cities, default=all_cities)

band_order = ["00-04 Night", "04-12 Morning", "12-18 Afternoon", "18-22 Evening", "22-24 Late"]
sel_bands = st.sidebar.multiselect("Hour Band (IST)", band_order, default=band_order)

exp_opt = st.sidebar.selectbox(
    "Experiment Group",
    ["All Users", "free_delivery (₹0 fee)", "control (₹25 fee)"],
)

base_df = df_all[df_all["since_launch"] == 1].copy() if period_opt.startswith("Since") else df_all.copy()
all_weeks = sorted(base_df["week_start"].unique().tolist())
sel_weeks = st.sidebar.multiselect("Week Starting", all_weeks, default=all_weeks)

st.sidebar.divider()
st.sidebar.markdown(
    "**Architecture**\n"
    "- ETL & Stats: Jupyter Notebook (Python)\n"
    "- Warehouse: SQL Server (`ZipptoDB` / SSMS)\n"
    "- BI: Power BI (connected to SSMS) + Streamlit Cloud (live link)"
)

# Apply filters
fdf = base_df[
    base_df["city"].isin(sel_cities)
    & base_df["hour_band"].isin(sel_bands)
    & base_df["week_start"].isin(sel_weeks)
].copy()
if exp_opt.startswith("free_delivery"):
    fdf = fdf[fdf["experiment_group"] == "free_delivery"]
elif exp_opt.startswith("control"):
    fdf = fdf[fdf["experiment_group"] == "control"]

# Store cost attribution (only applies to night-enabled stores for launch nights inside filtered city & week selection)
launch_dates_in_filter = (
    base_df[(base_df["since_launch"] == 1) & (base_df["week_start"].isin(sel_weeks))]["order_date"].nunique()
)
night_stores_in_filter = stores_df[(stores_df["city"].isin(sel_cities)) & (stores_df["night_enabled"])].shape[0]
include_night_store_cost = "00-04 Night" in sel_bands
fixed_store_cost = (
    night_stores_in_filter * launch_dates_in_filter * STORE_COST_PER_NIGHT
    if include_night_store_cost and launch_dates_in_filter > 0
    else 0.0
)

# If filtered to one experiment arm, scale fixed store cost proportionally by arm share (~50%) so per-order CM stays meaningful
if exp_opt.startswith("free_delivery"):
    arm_share = (exp_df["experiment_group"] == "free_delivery").mean()
    fixed_store_cost_adj = fixed_store_cost * arm_share
elif exp_opt.startswith("control"):
    arm_share = (exp_df["experiment_group"] == "control").mean()
    fixed_store_cost_adj = fixed_store_cost * arm_share
else:
    fixed_store_cost_adj = fixed_store_cost

# ---------------- HEADER ----------------
st.title("Zippto Night Owl: CFO vs Growth Data Readout")
st.caption("Midnight–4 AM delivery launched Sept 28, 2026 across 4 cities (16 night-enabled stores, 42,000 assigned users).")

if len(fdf) == 0:
    st.warning("No orders match the current filter selection. Please widen your filters.")
    st.stop()

# KPI Calculations
n_orders = len(fdf)
net_gmv = fdf["net_gmv"].sum()
aov = fdf["gmv"].mean()
on_time_pct = fdf["on_time"].mean() * 100
total_cm = fdf["var_cm"].sum() - fixed_store_cost_adj
cm_per_order = total_cm / n_orders
cust_counts = fdf.groupby("customer_id").size()
repeat_pct = (cust_counts >= 2).mean() * 100
refund_pct = fdf["refunded_amount"].sum() / fdf["gmv"].sum() * 100 if fdf["gmv"].sum() > 0 else 0.0

k1, k2, k3, k4, k5, k6 = st.columns(6)
k1.metric("Delivered Orders", f"{n_orders:,}")
k2.metric("Net GMV", f"₹{net_gmv/1e6:,.2f}M", f"Refund: {refund_pct:.2f}%", delta_color="inverse")
k3.metric("AOV (GMV)", f"₹{aov:,.2f}")
k4.metric("CM / Order", f"₹{cm_per_order:,.2f}", f"Total: ₹{total_cm/1e5:,.2f}L", delta_color="normal" if cm_per_order >= 0 else "inverse")
k5.metric("Repeat Rate (≥2)", f"{repeat_pct:.1f}%")
k6.metric("On-Time Delivery", f"{on_time_pct:.1f}%")

st.markdown(
    '<div class="callout-box"><strong>Executive Verdict:</strong> End free delivery immediately (lift decayed from '
    '<strong>+36.6% in W9 to 0.0% in W16</strong> while destroying ₹24.7/order). Keep Night Owl in '
    '<strong>Bengaluru</strong> (profitable at ₹25 fee) and right-size <strong>Mumbai, Gurugram &amp; Hyderabad</strong> '
    'stores to clear the <strong>37.1 orders/store-night</strong> break-even threshold.</div>',
    unsafe_allow_html=True,
)

# ---------------- TABS ----------------
t1, t2, t3, t4, t5 = st.tabs([
    "📊 Overview & Unit Economics",
    "🏙️ City & Store Drill-Down",
    "🧪 A/B Experiment & Novelty",
    "📋 12 Questions & Data Quality",
    "🤖 Halo, Forecast & Ask the Data",
])

# === TAB 1 ===
with t1:
    c1, c2 = st.columns([1.25, 1])
    with c1:
        st.subheader("Weekly Orders: Night vs Day")
        wk_agg = fdf.groupby(["week_start", "is_night"]).size().reset_index(name="orders")
        wk_agg["Period"] = wk_agg["is_night"].map({1: "Night (00–04 IST)", 0: "Day (04–24 IST)"})
        fig_wk = px.bar(
            wk_agg, x="week_start", y="orders", color="Period", barmode="stack",
            color_discrete_map={"Night (00–04 IST)": "#F59E0B", "Day (04–24 IST)": "#2563EB"},
            labels={"week_start": "Week Starting", "orders": "Delivered Orders"},
        )
        fig_wk.update_layout(height=360, legend_title="", margin=dict(t=15, b=10, l=10, r=10))
        st.plotly_chart(fig_wk, use_container_width=True)

    with c2:
        st.subheader("Contribution Margin / Order by Hour Band")
        hb_rows = []
        for b in band_order:
            sub = fdf[fdf["hour_band"] == b]
            if len(sub) == 0:
                continue
            sc_b = fixed_store_cost_adj if b == "00-04 Night" else 0.0
            cm_b = (sub["var_cm"].sum() - sc_b) / len(sub)
            hb_rows.append({"Hour Band": b, "Orders": len(sub), "CM/Order (₹)": cm_b, "Var CM/Order (₹)": sub["var_cm"].mean()})
        hb_df = pd.DataFrame(hb_rows)
        fig_hb = px.bar(
            hb_df, x="Hour Band", y="CM/Order (₹)",
            color=hb_df["CM/Order (₹)"].apply(lambda x: "Loss" if x < 0 else "Profit"),
            color_discrete_map={"Loss": "#DC2626", "Profit": "#0D9488"},
            text_auto=".1f",
        )
        fig_hb.add_hline(y=0, line_color="#0F172A")
        fig_hb.update_layout(height=360, showlegend=False, margin=dict(t=15, b=10, l=10, r=10))
        st.plotly_chart(fig_hb, use_container_width=True)

    st.subheader("Night Order Unit Economics Bridge (Filtered Selection)")
    night_sub = fdf[fdf["is_night"] == 1]
    if len(night_sub) > 0:
        avg_nr = night_sub["net_revenue"].mean()
        avg_rc = night_sub["rider_cost"].mean()
        avg_pk = night_sub["packaging_cost"].mean()
        avg_sc = fixed_store_cost_adj / len(night_sub) if include_night_store_cost else 0.0
        avg_cm = avg_nr - avg_rc - avg_pk - avg_sc
        fig_wf = go.Figure(go.Waterfall(
            orientation="v",
            measure=["relative", "relative", "relative", "total", "relative", "total"],
            x=["Net Revenue", "Rider Cost", "Packaging", "Variable CM", "Store Night Cost", "Net CM / Order"],
            y=[avg_nr, -avg_rc, -avg_pk, 0, -avg_sc, 0],
            text=[f"₹{avg_nr:.1f}", f"-₹{avg_rc:.1f}", f"-₹{avg_pk:.1f}", f"₹{avg_nr-avg_rc-avg_pk:.1f}", f"-₹{avg_sc:.1f}", f"₹{avg_cm:.2f}"],
            textposition="outside",
            increasing={"marker": {"color": "#2563EB"}},
            decreasing={"marker": {"color": "#DC2626"}},
            totals={"marker": {"color": "#0D9488" if avg_cm >= 0 else "#991B1B"}},
        ))
        fig_wf.update_layout(height=350, yaxis_title="INR per Night Order", margin=dict(t=20, b=10))
        st.plotly_chart(fig_wf, use_container_width=True)
    else:
        st.info("Select the `00-04 Night` hour band and a post-launch week to view the night margin bridge.")

# === TAB 2 ===
with t2:
    st.subheader("City Performance & Store-Level Break-Even Drill-Down")
    c_sl = base_df[(base_df["since_launch"] == 1) & (base_df["is_night"] == 1) & (base_df["city"].isin(sel_cities))].copy()
    if len(c_sl) > 0:
        n_nights_cur = max(1, base_df[base_df["since_launch"] == 1]["order_date"].nunique())
        st_agg = c_sl.groupby(["city", "store_id"]).agg(
            orders=("order_id", "count"),
            avg_gmv=("gmv", "mean"),
            var_cm=("var_cm", "sum"),
            on_time=("on_time", "mean"),
        ).reset_index()
        st_agg["ord_per_night"] = st_agg["orders"] / n_nights_cur
        st_agg["store_cost"] = n_nights_cur * STORE_COST_PER_NIGHT
        st_agg["net_cm"] = st_agg["var_cm"] - st_agg["store_cost"]
        st_agg["cm_per_order"] = st_agg["net_cm"] / st_agg["orders"]
        st_agg["on_time_pct"] = st_agg["on_time"] * 100

        fig_st = px.bar(
            st_agg.sort_values("ord_per_night"),
            x="ord_per_night", y="store_id", color="city", orientation="h",
            labels={"ord_per_night": "Avg Night Orders / Store-Night", "store_id": "Store ID"},
            hover_data={"cm_per_order": ":.2f", "avg_gmv": ":.1f", "on_time_pct": ":.1f"},
        )
        fig_st.add_vline(x=37.1, line_dash="dash", line_color="#0F172A", annotation_text="Break-even @ ₹25 fee (37.1)")
        fig_st.update_layout(height=460, margin=dict(t=20, b=10))
        st.plotly_chart(fig_st, use_container_width=True)

        st.markdown("#### Interactive Scenario Simulator (Post-Novelty ₹25 Fee + Store Right-Sizing)")
        sim_col1, sim_col2, sim_col3, sim_col4 = st.columns(4)
        st_blr = sim_col1.slider("Bengaluru night stores", 0, 4, 4)
        st_mum = sim_col2.slider("Mumbai night stores", 0, 4, 3)
        st_gur = sim_col3.slider("Gurugram night stores", 0, 4, 2)
        st_hyd = sim_col4.slider("Hyderabad night stores", 0, 4, 2)
        st_choice = {"Bengaluru": st_blr, "Mumbai": st_mum, "Gurugram": st_gur, "Hyderabad": st_hyd}
        sim_rows = []
        tot_sim_cm = 0.0
        for city, k_st in st_choice.items():
            sub_ct = df_all[(df_all["since_launch"] == 1) & (df_all["is_night"] == 1) & (df_all["city"] == city) & (df_all["experiment_group"] == "control")]
            # scale control group to full city assigned user base (matches CFO memo exactly)
            city_exp = exp_df[exp_df["customer_id"].isin(cust_df[cust_df["city"] == city]["customer_id"])]
            ctrl_share = (city_exp["experiment_group"] == "control").mean() if len(city_exp) > 0 else 0.5
            est_orders = (len(sub_ct) / ctrl_share) if k_st > 0 else 0.0
            est_var_cm = sub_ct["var_cm"].mean() * est_orders if k_st > 0 else 0.0
            est_store_cost = k_st * n_nights_cur * STORE_COST_PER_NIGHT
            est_net_cm = est_var_cm - est_store_cost
            tot_sim_cm += est_net_cm
            sim_rows.append({
                "City": city, "Active Night Stores": k_st,
                "Est. Steady Orders (8 wk)": int(round(est_orders)),
                "Orders / Store-Night": round(est_orders / max(1, k_st * n_nights_cur), 1) if k_st > 0 else 0.0,
                "Est. 8-Wk CM (₹)": round(est_net_cm, 0),
                "CM / Order (₹)": round(est_net_cm / est_orders, 2) if est_orders > 0 else 0.0,
            })
        st.dataframe(pd.DataFrame(sim_rows), use_container_width=True, hide_index=True)
        st.metric("Simulated Total 8-Week Night CM (₹25 Fee, Assumed Demand Retention)", f"₹{tot_sim_cm:,.0f}", f"vs -₹6,31,513 actual ({tot_sim_cm - (-631513.43):+,.0f})")
        st.caption("ASSUMPTION: Consolidating stores preserves catchment demand without breaching the 10-min SLA. Monitor on-time % if running fewer stores.")
    else:
        st.info("No post-launch night orders in the current city filter.")

# === TAB 3 ===
with t3:
    st.subheader("Free Delivery A/B Experiment (₹0 vs ₹25 Fee, n = 42,000 Users)")
    st.markdown(
        '<div class="warn-box"><strong>Novelty Effect Warning:</strong> Pooled 8-week lift looks attractive '
        '(<strong>+14.85% orders/user</strong>, p = 1.7e-10), but weekly lift decays monotonically from '
        '<strong>+36.6% in W9 to −0.03% in W16</strong> (p = 0.994). Meanwhile, variable margin/user drops '
        '<strong>−31.0% (−₹12.48/user)</strong>.</div>',
        unsafe_allow_html=True,
    )
    sl_n_all = df_all[(df_all["since_launch"] == 1) & (df_all["is_night"] == 1)]
    fd_ids = exp_df[exp_df["experiment_group"] == "free_delivery"]["customer_id"]
    ct_ids = exp_df[exp_df["experiment_group"] == "control"]["customer_id"]
    wks_e = sorted(sl_n_all["week_start"].unique())
    w_data = []
    for idx, wk in enumerate(wks_e, 9):
        w = sl_n_all[sl_n_all["week_start"] == wk]
        wf = w[w["experiment_group"] == "free_delivery"].groupby("customer_id").size().reindex(fd_ids, fill_value=0)
        wc = w[w["experiment_group"] == "control"].groupby("customer_id").size().reindex(ct_ids, fill_value=0)
        mf, mc = wf.mean(), wc.mean()
        vf, vc = wf.var(ddof=1) / len(wf), wc.var(ddof=1) / len(wc)
        r = mf / mc
        sr = r * np.sqrt(vf / (mf ** 2) + vc / (mc ** 2))
        _, pval = stats.ttest_ind(wf, wc, equal_var=False)
        w_data.append({
            "Week": f"W{idx} ({wk[5:]})",
            "Free Del Orders/User": mf, "Control Orders/User": mc,
            "Lift %": (r - 1) * 100, "CI Low": (r - 1 - 1.96 * sr) * 100, "CI High": (r - 1 + 1.96 * sr) * 100,
            "p-value": pval,
        })
    wdf = pd.DataFrame(w_data)
    fig_nov = go.Figure()
    fig_nov.add_trace(go.Scatter(x=wdf["Week"], y=wdf["CI High"], mode="lines", line=dict(width=0), showlegend=False))
    fig_nov.add_trace(go.Scatter(x=wdf["Week"], y=wdf["CI Low"], mode="lines", line=dict(width=0), fill="tonexty", fillcolor="rgba(37,99,235,0.18)", name="95% CI"))
    fig_nov.add_trace(go.Scatter(x=wdf["Week"], y=wdf["Lift %"], mode="lines+markers+text", text=[("0.0%" if abs(x) < 0.05 else f"{x:+.1f}%") for x in wdf["Lift %"]], textposition="top center", line=dict(color="#2563EB", width=3), name="Observed % Lift"))
    fig_nov.add_hline(y=0, line_dash="dash", line_color="#DC2626", annotation_text="0% Lift", annotation_position="bottom left")
    fig_nov.update_layout(height=390, yaxis_title="Night Orders/User Lift (%)", margin=dict(t=20, b=10))
    st.plotly_chart(fig_nov, use_container_width=True)

    wdf_disp = wdf.copy()
    wdf_disp["Free Del Orders/User"] = wdf_disp["Free Del Orders/User"].map(lambda x: f"{x:.5f}")
    wdf_disp["Control Orders/User"] = wdf_disp["Control Orders/User"].map(lambda x: f"{x:.5f}")
    wdf_disp["Lift %"] = wdf_disp["Lift %"].map(lambda x: f"{x:+.2f}%")
    wdf_disp["CI Low"] = wdf_disp["CI Low"].map(lambda x: f"{x:+.2f}%")
    wdf_disp["CI High"] = wdf_disp["CI High"].map(lambda x: f"{x:+.2f}%")
    wdf_disp["p-value"] = wdf_disp["p-value"].map(lambda x: "<0.0001" if x < 0.0001 else f"{x:.4f}")
    st.dataframe(wdf_disp, use_container_width=True, hide_index=True)

# === TAB 4 ===
with t4:
    st.subheader("The 12 Business Questions — Verified Answer Table")
    st.dataframe(ans_df, use_container_width=True, hide_index=True)
    col_a, col_b = st.columns(2)
    with col_a:
        st.subheader("Data Quality Audit (M1)")
        st.dataframe(dq_df, use_container_width=True, hide_index=True)
    with col_b:
        st.subheader("Cleaning Row Funnel")
        st.dataframe(rc_df, use_container_width=True, hide_index=True)

# === TAB 5 ===
with t5:
    st.subheader("Bonus 1: Do Night Users Order More During the Day?")
    st.write(
        "- **Causal Experiment Check (FD vs Control):** Post-launch daytime orders differ by **+0.033/user** (DiD = +0.039, **p = 0.125 — NOT significant**).\n"
        "- **Observational DiD (Night Buyers vs Non-Night):** Day order change is **−0.015** for night buyers vs **+0.038** for non-night users (DiD = −0.053, **p = 0.089 — NOT significant**).\n"
        "- **Conclusion:** Growth's claim that night delivery builds a daytime habit is **not supported** by 8 weeks of data."
    )
    st.subheader("Bonus 2: 4-Week Night Demand Forecast (W17–W20)")
    fc_rows = pd.DataFrame([
        {"Week": "W17 (Nov 23)", "Steady-State ₹25 Fee (Recommended)": 3501, "Blended 50/50 Linear Trend": 3436},
        {"Week": "W18 (Nov 30)", "Steady-State ₹25 Fee (Recommended)": 3521, "Blended 50/50 Linear Trend": 3384},
        {"Week": "W19 (Dec 07)", "Steady-State ₹25 Fee (Recommended)": 3541, "Blended 50/50 Linear Trend": 3332},
        {"Week": "W20 (Dec 14)", "Steady-State ₹25 Fee (Recommended)": 3560, "Blended 50/50 Linear Trend": 3281},
    ])
    st.dataframe(fc_rows, use_container_width=True, hide_index=True)

    st.divider()
    st.subheader("Bonus 3: Ask the Data (Interactive Q&A Chat)")
    st.caption("Ask any business question about the currently filtered Zippto dataset (no external API key required).")
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = [
            {"role": "assistant", "content": "Hi! Ask me about **margin**, **worst city**, **best city**, **AOV**, **on-time %**, **repeat rate**, **refund rate**, **experiment / novelty**, **halo**, **forecast**, or **break-even**!"}
        ]
    chat_box = st.container()
    user_q = st.chat_input("e.g., Which city loses the most per night order?")
    if user_q:
        st.session_state.chat_history.append({"role": "user", "content": user_q})
        q = user_q.lower()
        sl_n_chat = df_all[(df_all["since_launch"] == 1) & (df_all["is_night"] == 1)]
        sl_d_chat = df_all[(df_all["since_launch"] == 1) & (df_all["is_night"] == 0)]
        if any(w in q for w in ["worst", "negative", "lose", "hyderabad", "gurugram"]):
            reply = "Based on the cleaned post-launch data (including all 896 store-nights at ₹2,300/store-night), **Hyderabad** has the most negative night CM/order at **−₹52.14/order** (total loss: −₹2.64L), followed closely by **Gurugram** (−₹50.65/order, −₹2.65L). **Mumbai** is −₹9.41/order and **Bengaluru** is −₹1.77/order."
        elif any(w in q for w in ["best", "profit", "bengaluru", "bangalore"]):
            reply = "**Bengaluru** is the strongest night market: **44.96 orders/store-night** (10,070 orders over 8 weeks). At the blended experiment fee it is near break-even (−₹1.77/order); once free delivery ends (₹25 fee), Bengaluru turns **+₹7.90/order profitable (+₹75,430 over 8 weeks)**."
        elif any(w in q for w in ["experiment", "free", "novelty", "lift", "control", "a/b"]):
            reply = "Pooled over W9–W16, Free Delivery shows **+14.85% lift** in night orders/user (0.7467 vs 0.6501, p=1.66e-10). However, that is a **classic novelty effect**: lift fell from **+36.6% (W9)** to **+7.5% (W15, NS)** to **−0.03% (W16, p=0.994)**. Variable CM/user fell **−31.0% (−₹12.48/user)**. Recommendation: **End free delivery.**"
        elif any(w in q for w in ["break", "even", "threshold", "store"]):
            reply = "At the ₹25 delivery fee (control variable CM = **₹61.99/order**), break-even is `₹2,300 / ₹61.99` = **37.1 orders/store-night**. Currently Bengaluru (45.0) and Mumbai (40.1) clear or hug break-even, while Gurugram (23.4) and Hyderabad (22.6) sit ~38% below it."
        elif any(w in q for w in ["repeat", "habit", "retention"]):
            reply = "Night repeat rate since launch is **85.72%** (7,687 of 8,968 night buyers placed ≥2 night orders). However, **daytime habit spillover is NOT significant** (experiment DiD +0.039 orders/user, p=0.125; observational DiD −0.053, p=0.089)."
        elif any(w in q for w in ["refund", "cancel"]):
            reply = "Since launch, refund rate (refunded GMV / GMV) is **2.72% at night** vs **1.81% during the day** (+50% higher at night — worth monitoring operationally). **8,661** cancelled orders were excluded from delivered metrics."
        elif any(w in q for w in ["on-time", "ontime", "sla", "late", "speed"]):
            reply = "On-time % (delivered ≤ promised minutes) is **80.31% at night** vs **66.58% during the day** (+13.7 pp better at night due to lighter traffic and lower order density)."
        elif any(w in q for w in ["forecast", "predict", "next 4", "future"]):
            reply = "Scaling the stable control arm (₹25 fee) gives a flat/mildly positive forecast of **~3,501–3,560 night orders/week** for W17–W20 (slope +19.6/wk, R²=0.23). Continuing the blended 50/50 trend projects decay to **~3,281/wk by W20** due to novelty fade."
        elif any(w in q for w in ["margin", "cm", "unit", "economics", "aov", "gmv"]):
            reply = (
                f"With your **current filters** ({n_orders:,} orders): Net GMV = **₹{net_gmv/1e6:.2f}M**, AOV = **₹{aov:.2f}**, "
                f"CM/Order = **₹{cm_per_order:.2f}** (Total CM = **₹{total_cm:,.0f}**). "
                f"Benchmark (since launch, unfiltered): Night CM/order = **−₹21.52** (variable +₹48.71, store cost −₹70.23) vs Day **+₹97.17**."
            )
        else:
            reply = (
                f"Under current filters: **{n_orders:,}** delivered orders | Net GMV **₹{net_gmv/1e6:.2f}M** | "
                f"AOV **₹{aov:.2f}** | CM/order **₹{cm_per_order:.2f}** | Repeat **{(repeat_pct):.1f}%** | On-Time **{on_time_pct:.1f}%**. "
                "Try asking about *worst city*, *novelty effect*, *break-even*, *refund rate*, *forecast*, or *daytime halo*."
            )
        st.session_state.chat_history.append({"role": "assistant", "content": reply})
    with chat_box:
        for msg in st.session_state.chat_history:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
