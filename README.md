# Zippto Night Owl Business Analysis (CFO vs Growth Readout)

An end-to-end data analytics case study settling the debate over **Zippto's midnight–4 AM grocery delivery launch**: *does it burn cash (CFO) or build a habit (Growth)?*

---

## Executive Verdict: **FIX, DO NOT KILL**

1. **End free night delivery (₹0 → ₹25) immediately.** Pooled 8-week lift looks attractive (**+14.85%**, *p* = 1.7×10⁻¹⁰), but week-by-week analysis reveals a **complete novelty decay**: **+36.6% (W9) → +7.5% (W15, NS) → 0.0% (W16, *p* = 0.994)**. Meanwhile, variable contribution margin per assigned user fell **−31.0% (−₹12.48/user)**.
2. **Right-size night stores to clear the 37.1 orders/store-night break-even.** Night orders are **variable-margin positive** (+₹48.71 blended; **+₹61.99 at ₹25 fee**). Fixed store cost (₹2,300/store-night × 896 store-nights = ₹20.61L) drives the **−₹21.52/order** overall loss. **Bengaluru** (45.0/st-night) is already profitable at ₹25 fee (**+₹7.90/order**); **Hyderabad** (22.6, −₹52.14) and **Gurugram** (23.4, −₹50.65) require consolidation or pausing.
3. **No daytime habit halo.** Night repeat rate is strong (**85.72%**), but Growth's claim of daytime spillover is **not statistically supported** (experiment DiD = +0.039 orders/user, *p* = 0.125; observational DiD = −0.053, *p* = 0.089).

---

## Key Deliverables & Links

| Deliverable | Path / Link |
|---|---|
| **Final PDF Report** (1-Page CFO Memo + M1–M7 + Bonus) | [`Report/Zippto_Night_Owl_Report.pdf`](Report/Zippto_Night_Owl_Report.pdf) |
| **Interactive Streamlit Dashboard** (M5 + Ask-the-Data Chat) | [`app.py`](app.py) — *Deploy free in 1 click on [share.streamlit.io](https://share.streamlit.io) pointing to this repo's `app.py`!* |
| **Power BI Dashboard** (Connected to SQL Server / SSMS) | [`Dashboard/Ziptto dashboard analysis.pbix`](Dashboard/Ziptto%20dashboard%20analysis.pbix) |
| **T-SQL Queries** (SQL Server `ZipptoDB`, Q1–Q12 + Novelty) | [`QueriesFolder/Zippto_Queries.sql`](QueriesFolder/Zippto_Queries.sql) |
| **Jupyter Notebook** (ETL, Cleaning, Assertions & SSMS Load) | [`Untitled.ipynb`](Untitled.ipynb) |
| **Reproducible Chart & Bundle Script** | [`generate_charts_and_data.py`](generate_charts_and_data.py) |

---

## Architecture & Tech Stack

```
Raw CSV / JSON (340,249 order rows)
        │
        ▼
Jupyter Notebook (Python: pandas, numpy, scipy, pyodbc, SQLAlchemy)
  • UTC→IST (+05:30), 13 city spellings→4, dedup (3,702), tests (900), refunds (-R)
  • Loads 7 clean tables into SQL Server (.\SQLEXPRESS / ZipptoDB)
        │
        ├───────────────────────────────────────┐
        ▼                                       ▼
SQL Server Management Studio (SSMS)     Compact Bundle (.csv.gz, 11 MB)
  • dbo.vw_clean_delivered                      │
  • T-SQL Q1–Q12 & store-night CROSS JOIN       ▼
        │                               Streamlit Cloud (app.py)
        ▼                                 • All M5 KPIs & filters
Power BI Desktop (.pbix)                  • Scenario simulator + Ask-the-Data chat
  • Connected directly to ZipptoDB
```

---

## The 12 Business Questions (Verified Summary)

| # | Question | Verified Answer |
|---|---|---|
| 1 | Delivered orders after cleaning (all 16 weeks) | **316,981** |
| 2 | Net GMV by city since launch (ranked) | **1.** Bengaluru ₹32.12M · **2.** Mumbai ₹29.16M · **3.** Gurugram ₹17.02M · **4.** Hyderabad ₹16.82M |
| 3 | Night order share since launch (%) | **16.89%** (29,343 / 173,726) |
| 4 | AOV (GMV) since launch | Night **₹475.08** · Day **₹575.30** |
| 5 | On-time % since launch | Night **80.31%** · Day **66.58%** |
| 6 | Contribution margin / order since launch | Night **−₹21.52** · Day **+₹97.17** |
| 7 | City with most negative CM / night order | **Hyderabad (−₹52.14/order)** |
| 8 | Night repeat rate (≥2 orders since launch) | **85.72%** (7,687 / 8,968) |
| 9 | Refund rate (refunded GMV / GMV) since launch | Night **2.72%** · Day **1.81%** |
| 10 | Duplicate order rows removed | **3,702** |
| 11 | Raw rows with UTC timestamps | **102,224** |
| 12 | Experiment night orders/user & % lift | Free Del. **0.7467** · Control **0.6501** · Lift **+14.85%** *(decays to 0.0% by W16!)* |

---

## Preview Visuals

### Night Order Margin Bridge & City Comparison
![Unit Economics](assets/chart_02_unit_economics.png)

### Experiment Novelty Decay (W9 → W16)
![Experiment Novelty Decay](assets/chart_05_experiment_novelty.png)

### SQL Server (`ZipptoDB` in SSMS) & Power BI Dashboard
| SSMS (`ZipptoDB`) | Power BI (Connected to SSMS) |
|---|---|
| ![SSMS](assets/ssms_zipptodb.png) | ![Power BI](assets/powerbi_dashboard.png) |

---

## Run the Interactive Dashboard Locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

### Deploy Live in 60 Seconds (Free Public URL)
1. Go to **[https://share.streamlit.io](https://share.streamlit.io)** and sign in with GitHub.
2. Click **Create app** → select repository **`pavanmanikanta55/Ziptto-Night-Owl-Bussiness-Analysis`**, branch **`main`**, main file **`app.py`**.
3. Click **Deploy** — you will get a permanent public URL (e.g., `https://zippto-night-owl.streamlit.app`) to submit as your live dashboard link!
