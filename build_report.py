"""Builds the polished publication-grade HTML report and prints it to PDF via headless Edge/Chrome."""
import subprocess
from pathlib import Path

ROOT = Path(r"C:\Users\Pavanmanikanta\Documents\Zippto_Night_Owl_Bussiness_Analysis")
REPORT_DIR = ROOT / "Report"
REPORT_DIR.mkdir(parents=True, exist_ok=True)
HTML_PATH = REPORT_DIR / "Zippto_Night_Owl_Report.html"
PDF_PATH = REPORT_DIR / "Zippto_Night_Owl_Report.pdf"

html = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Zippto Night Owl Business Analysis — Final Report</title>
<style>
  @page { size: A4; margin: 14mm 14mm 15mm 14mm; }
  * { box-sizing: border-box; }
  body {
    font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Arial, sans-serif;
    color: #0F172A;
    font-size: 9.2pt;
    line-height: 1.44;
    margin: 0;
    padding: 0;
    background: #FFFFFF;
  }
  .page-break { page-break-before: always; break-before: page; }
  .no-break { page-break-inside: avoid; break-inside: avoid; }

  /* Cover */
  .cover {
    background: linear-gradient(135deg, #0F172A 0%, #1E293B 55%, #1D4ED8 100%);
    color: #FFFFFF;
    padding: 46px 40px 38px 40px;
    border-radius: 10px;
    margin-bottom: 18px;
  }
  .cover .kicker {
    text-transform: uppercase;
    letter-spacing: 2px;
    font-size: 8.5pt;
    color: #93C5FD;
    font-weight: 700;
    margin-bottom: 10px;
  }
  .cover h1 { font-size: 27pt; line-height: 1.12; margin: 0 0 12px 0; font-weight: 800; }
  .cover .sub { font-size: 11.5pt; color: #E2E8F0; max-width: 600px; margin-bottom: 24px; }
  .badge-row { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 10px; }
  .badge {
    background: rgba(255,255,255,0.14);
    border: 1px solid rgba(255,255,255,0.28);
    border-radius: 999px;
    padding: 4px 12px;
    font-size: 8pt;
    font-weight: 600;
    color: #F8FAFC;
  }

  .kpi-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin: 16px 0; }
  .kpi {
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-top: 3px solid #2563EB;
    border-radius: 7px;
    padding: 11px 12px;
  }
  .kpi.red { border-top-color: #DC2626; }
  .kpi.teal { border-top-color: #0D9488; }
  .kpi.amber { border-top-color: #D97706; }
  .kpi .lbl { font-size: 7.5pt; text-transform: uppercase; letter-spacing: 0.6px; color: #64748B; font-weight: 700; }
  .kpi .val { font-size: 16pt; font-weight: 800; color: #0F172A; margin: 3px 0 2px 0; }
  .kpi .note { font-size: 7.6pt; color: #475569; }

  .arch-box {
    background: #F1F5F9;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    padding: 14px 18px;
    margin: 14px 0;
  }
  .arch-flow {
    display: flex; align-items: center; justify-content: space-between; gap: 6px; margin-top: 8px;
  }
  .arch-node {
    flex: 1; background: #FFFFFF; border: 1px solid #CBD5E1; border-radius: 6px;
    padding: 9px 10px; text-align: center; font-size: 8pt;
  }
  .arch-node strong { display: block; color: #1D4ED8; font-size: 8.6pt; margin-bottom: 2px; }
  .arch-arrow { color: #475569; font-weight: 800; font-size: 14pt; }

  /* Headings & Sections */
  h2 {
    font-size: 14pt;
    color: #0F172A;
    border-bottom: 2.5px solid #2563EB;
    padding-bottom: 4px;
    margin: 14px 0 9px 0;
    display: flex; align-items: center; gap: 8px;
  }
  h2 .tag {
    background: #2563EB; color: #FFFFFF; font-size: 7.8pt; font-weight: 700;
    padding: 2px 7px; border-radius: 4px; letter-spacing: 0.5px;
  }
  h3 { font-size: 10.4pt; color: #1E293B; margin: 11px 0 5px 0; }
  p { margin: 5px 0 7px 0; }
  ul, ol { margin: 4px 0 7px 18px; padding: 0; }
  li { margin-bottom: 3px; }

  /* Callouts */
  .callout {
    background: #EFF6FF;
    border-left: 4px solid #2563EB;
    padding: 10px 13px;
    border-radius: 5px;
    margin: 8px 0;
  }
  .callout.red { background: #FEF2F2; border-left-color: #DC2626; }
  .callout.green { background: #F0FDFA; border-left-color: #0D9488; }
  .callout.amber { background: #FFFBEB; border-left-color: #D97706; }
  .callout strong { color: #0F172A; }

  /* Tables */
  table {
    width: 100%; border-collapse: collapse; margin: 7px 0 11px 0; font-size: 8.1pt;
  }
  th {
    background: #0F172A; color: #FFFFFF; text-align: left;
    padding: 5.5px 7px; font-weight: 700; border: 1px solid #0F172A;
  }
  td {
    padding: 4.5px 7px; border: 1px solid #CBD5E1; vertical-align: top;
  }
  tr:nth-child(even) td { background: #F8FAFC; }
  .num { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
  .neg { color: #B91C1C; font-weight: 700; }
  .pos { color: #0F766E; font-weight: 700; }
  .small-table { font-size: 7.5pt; }
  .small-table td, .small-table th { padding: 3.5px 5.5px; }

  /* Figures */
  .fig { margin: 9px 0 11px 0; text-align: center; page-break-inside: avoid; }
  .fig img {
    max-width: 100%; border: 1px solid #CBD5E1; border-radius: 6px;
    display: block; margin: 0 auto;
  }
  .fig .cap { font-size: 7.6pt; color: #475569; margin-top: 4px; font-style: italic; }

  /* Code blocks */
  pre {
    background: #0F172A; color: #E2E8F0; padding: 9px 11px; border-radius: 6px;
    font-family: Consolas, 'Cascadia Code', monospace; font-size: 6.9pt; line-height: 1.35;
    overflow-x: auto; margin: 6px 0 9px 0; white-space: pre-wrap; word-break: break-word;
  }
  code {
    background: #F1F5F9; padding: 1px 4px; border-radius: 3px;
    font-family: Consolas, monospace; font-size: 8pt; color: #1E3A8A;
  }
  pre code { background: none; color: inherit; padding: 0; font-size: inherit; }

  /* Memo header */
  .memo-hdr {
    border: 1.5px solid #0F172A; border-radius: 7px; padding: 10px 14px;
    background: #F8FAFC; margin-bottom: 10px;
    display: grid; grid-template-columns: 1fr 1fr; gap: 4px 16px; font-size: 8.5pt;
  }
  .two-col { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
  .three-col { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 10px; }
  .card {
    background: #F8FAFC; border: 1px solid #CBD5E1; border-radius: 7px; padding: 9px 11px;
  }
  .card h4 { margin: 0 0 4px 0; font-size: 9pt; color: #1D4ED8; }
  .footer-note { font-size: 7.4pt; color: #64748B; border-top: 1px solid #CBD5E1; padding-top: 5px; margin-top: 12px; }
  a { color: #1D4ED8; text-decoration: none; }
</style>
</head>
<body>

<!-- ==================== PAGE 1: COVER ==================== -->
<div class="cover">
  <div class="kicker">India AI Open · Round 2 · Data Analyst (Build)</div>
  <h1>Zippto Night Owl:<br>CFO vs Growth Readout</h1>
  <div class="sub">
    An end-to-end audit of midnight-to-4 AM grocery delivery across 340,249 raw order rows, 16 weeks, 4 cities, and a 42,000-user randomized free-delivery experiment.
  </div>
  <div class="badge-row">
    <span class="badge">Python / Jupyter ETL</span>
    <span class="badge">SQL Server (ZipptoDB / SSMS)</span>
    <span class="badge">Power BI (Connected to SSMS)</span>
    <span class="badge">Streamlit Interactive Dashboard</span>
    <span class="badge">T-SQL Verified Answers</span>
  </div>
</div>

<div class="kpi-grid">
  <div class="kpi">
    <div class="lbl">Cleaned Delivered Orders</div>
    <div class="val">316,981</div>
    <div class="note">All 16 weeks · 173,726 since launch</div>
  </div>
  <div class="kpi red">
    <div class="lbl">Night CM / Order (Actual)</div>
    <div class="val">−₹21.52</div>
    <div class="note">−₹6.32L loss over 8 wks (Day: +₹97.17)</div>
  </div>
  <div class="kpi amber">
    <div class="lbl">Exp. Lift: W9 → W16</div>
    <div class="val">+36.6% → 0.0%</div>
    <div class="note">Pooled +14.85% hides complete novelty decay</div>
  </div>
  <div class="kpi teal">
    <div class="lbl">Night Repeat Rate</div>
    <div class="val">85.72%</div>
    <div class="note">7,687 / 8,968 buyers ordered ≥2 times</div>
  </div>
</div>

<div class="arch-box">
  <strong style="font-size:9.3pt; color:#0F172A;">End-to-End Analytics Stack &amp; Data Architecture</strong>
  <div class="arch-flow">
    <div class="arch-node"><strong>1. Raw CSV &amp; JSON</strong>6 tables · 340,249 order rows<br>UTC/IST mixed · dupes · refunds</div>
    <div class="arch-arrow">→</div>
    <div class="arch-node"><strong>2. Jupyter Notebook</strong>Python cleaning, validation,<br>experiment stats &amp; ETL load</div>
    <div class="arch-arrow">→</div>
    <div class="arch-node"><strong>3. SQL Server (SSMS)</strong><code>ZipptoDB</code> · 7 tables<br><code>vw_clean_delivered</code> &amp; T-SQL</div>
    <div class="arch-arrow">→</div>
    <div class="arch-node"><strong>4. Power BI + Streamlit</strong>SSMS → Power BI (<code>.pbix</code>)<br>Streamlit Cloud (live link)</div>
  </div>
</div>

<h3>Submission Links &amp; Repository Contents</h3>
<table>
  <tr><th style="width:28%">Deliverable</th><th>Location / Details</th></tr>
  <tr><td><strong>GitHub Repository (Public)</strong></td><td><a href="https://github.com/pavanmanikanta55/Ziptto-Night-Owl-Bussiness-Analysis">https://github.com/pavanmanikanta55/Ziptto-Night-Owl-Bussiness-Analysis</a></td></tr>
  <tr><td><strong>Live Interactive Dashboard</strong></td><td><a href="https://ziptto-night-owl-bussiness-analysis-esdkpwmdcwwmonmuotfpvz.streamlit.app/">https://ziptto-night-owl-bussiness-analysis-esdkpwmdcwwmonmuotfpvz.streamlit.app/</a> (Streamlit Cloud, <code>app.py</code>)</td></tr>
  <tr><td><strong>Power BI Workbook</strong></td><td><code>Dashboard/Ziptto dashboard analysis.pbix</code> (connected to SQL Server <code>.\SQLEXPRESS / ZipptoDB</code> via SSMS)</td></tr>
  <tr><td><strong>SQL Queries (T-SQL)</strong></td><td><code>QueriesFolder/Zippto_Queries.sql</code> (reusable view + Q1–Q12 + store-night <code>CROSS JOIN</code> + novelty check)</td></tr>
  <tr><td><strong>Jupyter Notebook</strong></td><td><code>Untitled.ipynb</code> (data audit, cleaning pipeline, assertions, SQL Server ETL load via <code>pyodbc</code>/<code>SQLAlchemy</code>)</td></tr>
  <tr><td><strong>Chart &amp; Report Pipeline</strong></td><td><code>generate_charts_and_data.py</code> + <code>build_report.py</code> (reproducible 8-chart &amp; PDF generation)</td></tr>
</table>

<div class="three-col" style="margin-top:12px;">
  <div class="card">
    <h4>M1 · Data Quality (12 pts)</h4>
    Every planted bug quantified: 102,224 UTC rows, 102,359 city variants, 3,702 dupes, 900 test orders, 10,005 refunds, 8,661 cancels.
  </div>
  <div class="card">
    <h4>M2 &amp; M4 · Economics + A/B (38 pts)</h4>
    Full CM build-up by city, hour band &amp; store vs 37.1 break-even. Randomization audit, CIs, novelty decay &amp; daytime halo test.
  </div>
  <div class="card">
    <h4>M3, M5, M6, M7 + Bonus</h4>
    All 12 verified queries, Power BI + Streamlit dashboard, 1-page CFO memo, honest AI judgment, forecast &amp; chat assistant.
  </div>
</div>

<!-- ==================== PAGE 2: M6 CFO MEMO (STRICT 1 PAGE) ==================== -->
<div class="page-break"></div>
<h2><span class="tag">M6</span> Executive CFO Memo: Night Owl Go / Fix / Kill Decision</h2>
<div class="memo-hdr">
  <div><strong>TO:</strong> Chief Financial Officer &amp; VP Growth, Zippto</div>
  <div><strong>DATE:</strong> 27 December 2026</div>
  <div><strong>FROM:</strong> Data Analytics Team</div>
  <div><strong>PERIOD:</strong> Weeks 9–16 (28 Sep – 22 Nov 2026, 56 nights)</div>
  <div style="grid-column: 1 / -1;"><strong>SUBJECT:</strong> Recommendation to end free night delivery immediately and right-size night store footprint</div>
</div>

<div class="callout green">
  <strong>DECISION: FIX, DO NOT KILL — End free night delivery (₹0 → ₹25) immediately and right-size night stores.</strong><br>
  Night Owl is <em>not</em> fundamentally broken at the unit level (+₹48.71 variable margin/order blended; <strong>+₹61.99/order at ₹25 fee</strong>). Losses stem from two fixable choices: (1) a <strong>zero-retention free-delivery subsidy</strong> costing ₹24.73/order, and (2) <strong>16 always-open night stores</strong> running fixed ₹2,300/store-night overhead in low-density cities.
</div>

<h3>Three Pieces of Evidence</h3>
<div class="three-col">
  <div class="card">
    <h4>1. Fixed Costs Drive Losses</h4>
    Night orders generate <strong>+₹48.71</strong> variable CM/order, but fixed store cost (₹2,300 × 896 store-nights = <strong>₹20.61L</strong>) averages <strong>₹70.23/order</strong>, yielding <strong>−₹21.52/order</strong> (−₹6.32L total). Break-even at ₹25 fee is <strong>37.1 orders/store-night</strong>. Bengaluru (45.0) already beats it; Hyderabad (22.6, −₹52.14) and Gurugram (23.4, −₹50.65) miss by ~38%.
  </div>
  <div class="card">
    <h4>2. Free Delivery Is Pure Novelty</h4>
    Pooled 8-week lift looks strong (<strong>+14.85%</strong> orders/user, p = 1.7×10<sup>−10</sup>), but decayed weekly from <strong>+36.6% (W9)</strong> → +12.1% (W11) → +7.5% (W15, NS) → <strong>0.0% in W16 (p = 0.994)</strong>. Conversion lift was never significant (+1.67%, p = 0.377). Variable CM/user collapsed <strong>−31.0% (−₹12.48/user)</strong>.
  </div>
  <div class="card">
    <h4>3. Strong Night Repeat, No Day Halo</h4>
    <strong>85.7%</strong> of night buyers placed ≥2 night orders — night demand itself is sticky. However, Growth’s daytime-habit claim is <strong>not supported</strong>: causal experiment DiD on daytime orders is +0.039/user (p = 0.125, NS) and observational DiD is −0.053/user (p = 0.089, NS). Do not subsidize nights expecting daytime payback.
  </div>
</div>

<h3>Recommended Action Plan &amp; 8-Week Financial Impact</h3>
<table>
  <tr>
    <th>Scenario (8-Week Window, 56 Nights)</th>
    <th class="num">Night Stores</th>
    <th class="num">Del. Fee</th>
    <th class="num">Est. Night Orders</th>
    <th class="num">CM / Order</th>
    <th class="num">8-Wk Net CM</th>
    <th class="num">Δ vs Current</th>
  </tr>
  <tr>
    <td><strong>Current Status Quo</strong> (50/50 exp., 4/city)</td>
    <td class="num">16</td><td class="num">₹11.58 avg</td><td class="num">29,343</td>
    <td class="num neg">−₹21.52</td><td class="num neg">−₹6,31,513</td><td class="num">—</td>
  </tr>
  <tr>
    <td>Step 1: End Free Delivery (keep all 16 stores)</td>
    <td class="num">16</td><td class="num">₹25.00</td><td class="num">27,309*</td>
    <td class="num neg">−₹13.48</td><td class="num neg">−₹3,68,029</td><td class="num pos">+₹2,63,484</td>
  </tr>
  <tr>
    <td>Step 2a: <em>Conservative</em> — Keep BLR (4) + MUM (3); pause GUR &amp; HYD</td>
    <td class="num">7</td><td class="num">₹25.00</td><td class="num">17,773*</td>
    <td class="num pos">+₹11.15</td><td class="num pos">+₹1,98,144</td><td class="num pos">+₹8,29,657</td>
  </tr>
  <tr>
    <td>Step 2b: <em>Consolidate</em> — BLR (4), MUM (3), GUR (2), HYD (2)</td>
    <td class="num">11</td><td class="num">₹25.00</td><td class="num">27,309*</td>
    <td class="num pos">+₹10.11</td><td class="num pos">+₹2,75,971</td><td class="num pos">+₹9,07,484</td>
  </tr>
</table>
<p style="font-size:7.6pt; color:#475569; margin-top:-6px;">*<strong>ASSUMPTION:</strong> Steady-state volume equals the control-group order rate scaled to 42,000 users (~3,413/wk, reflecting W16 convergence). Step 2b assumes each consolidated store captures its city’s existing night demand without breaching SLA.</p>

<div class="two-col" style="margin-top:8px;">
  <div class="callout amber" style="margin:0;">
    <strong>Day-1 Actions (Next 30 Days)</strong>
    <ol style="margin-top:4px;">
      <li><strong>End free night delivery</strong> across all 4 cities immediately (save ~₹2.63L / 8 weeks with near-zero steady-state volume loss).</li>
      <li><strong>Keep all 4 Bengaluru stores</strong> (42.6 ord/store-night steady-state, +₹75.4k/8 wks profit).</li>
      <li><strong>Run 2-store consolidation pilot in Mumbai, Gurugram &amp; Hyderabad</strong> (or pause GUR/HYD entirely if SLA drops below 75%).</li>
      <li><strong>Investigate night refund rate</strong> (2.72% vs 1.81% day, +50% higher) — a 0.9 pp drop recovers ~₹28k/8 wks GMV.</li>
    </ol>
  </div>
  <div class="callout red" style="margin:0;">
    <strong>Key Risks &amp; Mitigations</strong>
    <ul style="margin-top:4px;">
      <li><strong>Catchment &amp; SLA Risk:</strong> Cutting stores from 4→2 stretches delivery radius beyond 10-min SLA (night on-time is currently 80.3% vs 66.6% day). <em>Mitigation:</em> Pilot 3→2 in Mumbai first; track p90 delivery minutes weekly; revert if on-time falls &lt;72%.</li>
      <li><strong>Churn After Fee Return:</strong> Users conditioned on ₹0 may churn. <em>Mitigation:</em> W16 already showed parity (0.0842 vs 0.0843 ord/user); test minimum-order free-delivery threshold (e.g., ≥₹699) instead of blanket waivers.</li>
      <li><strong>Fixed Cost Assumptions:</strong> Analysis assumes ₹2,300/store-night is fully avoidable when pausing a night store. <em>Mitigation:</em> Confirm lease/security/staff notice periods with Ops before shutdown.</li>
      <li><strong>Small Pre-Launch Imbalance:</strong> Experiment arms differ slightly on <code>pre_active</code> (p=0.0017) &amp; tenure (p=0.0088); monitored via DiD.</li>
    </ul>
  </div>
</div>

<p class="footer-note"><strong>Bottom line for the Board:</strong> Reversing the subsidy and right-sizing night stores swings Night Owl from a <strong>−₹41L annualized burn</strong> to a <strong>+₹13–18L annualized contribution</strong> while preserving 10-minute service in core metros.</p>

<!-- ==================== PAGE 3: M1 DATA QUALITY ==================== -->
<div class="page-break"></div>
<h2><span class="tag">M1</span> Data Quality Audit &amp; Cleaning Pipeline</h2>
<p>Raw ingestion from <code>orders.csv</code> contained <strong>340,249 rows</strong> over 16 weeks (3 Aug – 22 Nov 2026 IST), alongside 42,000 customers, 42,000 experiment assignments, 240 riders, 28 stores (16 night-enabled: 4 per city), 24 hourly rider-cost rows, and <code>cost_sheet.json</code>. Every planted data issue was audited, asserted in Python, and reflected in SQL Server (<code>ZipptoDB</code>).</p>

<table class="small-table">
  <tr>
    <th>Issue Identified</th>
    <th class="num">Rows Affected</th>
    <th>Stage / Scope</th>
    <th>Root Cause &amp; Exact Fix Applied</th>
  </tr>
  <tr>
    <td><strong>Mixed UTC &amp; IST Timestamps</strong></td>
    <td class="num">102,224</td>
    <td>Raw (<code>legacy_pos</code>)</td>
    <td>100% of <code>legacy_pos</code> rows ended in <code>Z</code> (UTC); 100% of <code>app</code> rows (238,025) were naive IST. Added <strong>+05:30 (+330 min)</strong> and flagged <code>was_utc = 1</code>.</td>
  </tr>
  <tr>
    <td><strong>City Spelling Variants</strong></td>
    <td class="num">102,359</td>
    <td>Raw (13 spellings)</td>
    <td>Mapped <code>BLR/Bangalore/bengaluru</code>→Bengaluru; <code>Bombay/mumbai</code>→Mumbai; <code>Gurgaon/gurugram</code>→Gurugram; <code>Hyd/hyderabad</code>→Hyderabad. Asserted 0 unmapped rows.</td>
  </tr>
  <tr>
    <td><strong>Duplicate <code>order_id</code> Rows</strong></td>
    <td class="num">3,702</td>
    <td>Raw → De-dup</td>
    <td>Only 1,133 were exact string dupes; <strong>2,569 more</strong> differed in city spelling (1,794) or UTC vs IST timestamp (1,547)! Verified <strong>0 conflicts</strong> post-standardization, then kept 1 row per <code>order_id</code>.</td>
  </tr>
  <tr>
    <td><strong>Test Orders</strong></td>
    <td class="num">900</td>
    <td>Post de-dup (917 raw)</td>
    <td>Removed <code>is_test = True</code> (870 delivered + 30 cancelled). Verified 0 non-test refund rows linked to test orders.</td>
  </tr>
  <tr>
    <td><strong>Negative Refund Rows</strong></td>
    <td class="num">10,005</td>
    <td>Post de-dup &amp; test</td>
    <td>Status <code>REFUNDED</code>, negative GMV (sum −₹33.75L), <code>order_id</code> suffix <code>-R</code>. Stripped <code>-R</code> and joined 1:1 back to parent delivered orders (10,005/10,005 matched; refund ratio 20%–100%, mean 60%).</td>
  </tr>
  <tr>
    <td><strong>Cancelled Orders</strong></td>
    <td class="num">8,661</td>
    <td>Post de-dup &amp; test</td>
    <td>Missing <code>delivered_minutes</code> (null); excluded from delivered-order KPIs &amp; unit economics.</td>
  </tr>
  <tr>
    <td><strong>Null <code>promo_code</code> / <code>delivered_minutes</code></strong></td>
    <td class="num">280,899 / 18,921</td>
    <td>Raw</td>
    <td>Null <code>promo_code</code> = no promo applied (valid). Null <code>delivered_minutes</code> occur 100% on refunded/cancelled rows — <strong>0 nulls</strong> in final 316,981 delivered rows.</td>
  </tr>
</table>

<div class="fig">
  <img src="../assets/chart_01_data_quality.png" alt="Data Quality Funnel and UTC to IST Impact">
  <div class="cap">Figure 1. Left: Row count waterfall from 340,249 raw rows to 316,981 clean delivered orders. Right: Why fixing UTC→IST matters — without +05:30 conversion, 7,504 day orders are falsely tagged Night and 10,206 true Night orders disappear into Day.</div>
</div>

<h3>Integrity Checks Passed (Zero Failures)</h3>
<ul>
  <li><strong>Cross-table consistency:</strong> 0 store–city mismatches, 0 rider–city mismatches, 0 customer–city mismatches across all 316,981 delivered orders.</li>
  <li><strong>Business rule checks:</strong> 0 night orders before launch (28 Sep 2026); 0 night orders at non-night-enabled stores; 0 orders missing experiment assignment; 0 orders with <code>discount &gt; gmv</code> or <code>refund &gt; gmv</code>; 0 duplicate IDs in dimensions.</li>
  <li><strong>Temporal coverage:</strong> Exactly 112 distinct dates (16 full Mon–Sun weeks); 56 distinct nights since launch (28 Sep – 22 Nov 2026); 896 total night-enabled store-nights (all 896 recorded ≥1 night order).</li>
</ul>

<div class="two-col no-break">
  <div>
    <h3>Jupyter Processing Pipeline (Python Excerpt)</h3>
<pre><code># 1. Standardize UTC -> IST BEFORE deduplicating!
orders["was_utc"] = orders["created_at"].str.strip().str.endswith("Z")
ts = pd.to_datetime(orders["created_at"].str.strip()
                    .str.replace("T"," ").str.rstrip("Z"))
orders["created_at_ist"] = ts + pd.to_timedelta(orders["was_utc"]*330, unit="m")

# 2. Map 13 city spellings -> 4 canonical cities
orders["city"] = orders["city"].str.strip().str.lower().map(city_map)
assert orders["city"].notna().all()

# 3. Verify 0 conflicts post-standardization, then dedup
conflicts = (orders.groupby("order_id")[check_cols]
             .nunique(dropna=False) > 1).any(axis=1).sum()
assert conflicts == 0
orders = orders.drop_duplicates(subset="order_id", keep="first")

# 4. Drop tests & attach '-R' negative refund rows 1:1
orders = orders[~orders["is_test"].astype(str).str.lower().isin(["true","1"])]
refunds["order_id"] = refunds["order_id"].str.replace(r"-R$", "", regex=True)
clean = delivered.merge(-refunds.groupby("order_id")["gmv"].sum(),
                        on="order_id", how="left", validate="one_to_one")</code></pre>
  </div>
  <div class="fig" style="margin-top:0;">
    <h3>SQL Server Database (<code>ZipptoDB</code> in SSMS)</h3>
    <img src="../assets/ssms_zipptodb.png" alt="SQL Server Management Studio ZipptoDB Screenshot">
    <div class="cap">Figure 2. SSMS connected to <code>.\SQLEXPRESS / ZipptoDB</code> holding all 7 cleaned tables loaded via Jupyter (<code>pyodbc</code> + <code>SQLAlchemy</code>). Power BI connects directly to this database.</div>
  </div>
</div>

<!-- ==================== PAGE 4: M2 UNIT ECONOMICS ==================== -->
<div class="page-break"></div>
<h2><span class="tag">M2</span> Unit Economics &amp; Contribution Margin Build-Up</h2>
<p>Per <code>cost_sheet.json</code> and <code>cost_rider_by_hour.csv</code>: <strong>Net Revenue</strong> = 22% × (GMV − discount) + delivery fee; <strong>Variable CM</strong> = Net Revenue − rider cost (₹58 for hrs 0–3, ₹42 for hrs 4–5 &amp; 22–23, ₹34 for hrs 6–21) − packaging (₹7/order). <strong>Fixed night store cost</strong> = ₹2,300 × 16 night-enabled stores × 56 nights = <strong>₹20,60,800</strong> (₹70.23/night order).</p>

<div class="fig">
  <img src="../assets/chart_02_unit_economics.png" alt="Night Order Contribution Margin Bridge and City Comparison">
  <div class="cap">Figure 3. Left: Exact contribution margin bridge per night order since launch. Night orders are +₹48.71 variable-margin positive, but ₹70.23/order fixed store cost pushes them to −₹21.52/order. Right: City-level CM/order under current blended fee (₹11.58) vs steady-state control fee (₹25.00).</div>
</div>

<h3>Unit Economics by Hour Band (Since Launch, W9–W16)</h3>
<table class="small-table">
  <tr>
    <th>Hour Band (IST)</th><th class="num">Orders</th><th class="num">Avg GMV</th><th class="num">Avg Disc.</th>
    <th class="num">Del. Fee</th><th class="num">Net Rev</th><th class="num">Rider</th><th class="num">Pack</th>
    <th class="num">Store Cost</th><th class="num">Var CM/Ord</th><th class="num">Net CM/Ord</th><th class="num">Total CM</th>
  </tr>
  <tr>
    <td><strong>00–04 Night</strong></td><td class="num">29,343</td><td class="num">₹475.08</td><td class="num">₹10.84</td>
    <td class="num">₹11.58</td><td class="num">₹113.71</td><td class="num">₹58.00</td><td class="num">₹7.00</td>
    <td class="num">₹70.23</td><td class="num pos">+₹48.71</td><td class="num neg">−₹21.52</td><td class="num neg">−₹6,31,513</td>
  </tr>
  <tr>
    <td>04–12 Morning</td><td class="num">30,545</td><td class="num">₹573.51</td><td class="num">₹11.63</td>
    <td class="num">₹15.00</td><td class="num">₹138.61</td><td class="num">₹34.00</td><td class="num">₹7.00</td>
    <td class="num">₹0.00</td><td class="num pos">+₹97.61</td><td class="num pos">+₹97.61</td><td class="num pos">+₹29,81,613</td>
  </tr>
  <tr>
    <td>12–18 Afternoon</td><td class="num">49,634</td><td class="num">₹577.25</td><td class="num">₹11.72</td>
    <td class="num">₹15.00</td><td class="num">₹139.42</td><td class="num">₹34.00</td><td class="num">₹7.00</td>
    <td class="num">₹0.00</td><td class="num pos">+₹98.42</td><td class="num pos">+₹98.42</td><td class="num pos">+₹48,84,796</td>
  </tr>
  <tr>
    <td>18–22 Evening</td><td class="num">49,548</td><td class="num">₹574.40</td><td class="num">₹11.78</td>
    <td class="num">₹15.00</td><td class="num">₹138.77</td><td class="num">₹34.00</td><td class="num">₹7.00</td>
    <td class="num">₹0.00</td><td class="num pos">+₹97.77</td><td class="num pos">+₹97.77</td><td class="num pos">+₹48,44,532</td>
  </tr>
  <tr>
    <td>22–24 Late</td><td class="num">14,656</td><td class="num">₹575.48</td><td class="num">₹11.74</td>
    <td class="num">₹15.00</td><td class="num">₹139.02</td><td class="num">₹42.00</td><td class="num">₹7.00</td>
    <td class="num">₹0.00</td><td class="num pos">+₹90.02</td><td class="num pos">+₹90.02</td><td class="num pos">+₹13,19,373</td>
  </tr>
  <tr style="font-weight:700; background:#EFF6FF;">
    <td>Day Total (04–24)</td><td class="num">144,383</td><td class="num">₹575.30</td><td class="num">₹11.73</td>
    <td class="num">₹15.00</td><td class="num">₹138.99</td><td class="num">₹34.81</td><td class="num">₹7.00</td>
    <td class="num">₹0.00</td><td class="num pos">+₹97.17</td><td class="num pos">+₹97.17</td><td class="num pos">+₹1,40,30,314</td>
  </tr>
</table>
<p style="font-size:7.6pt; color:#475569; margin-top:-6px;"><strong>Refund sensitivity:</strong> Using the exact <code>cost_sheet.json</code> formula gives Night CM = <strong>−₹21.52/order</strong> (Day: +₹97.17). If 22% margin is also deducted on refunded GMV, Night CM = <strong>−₹24.36/order</strong> (Day: +₹94.88). If 100% of refunded GMV were written off against revenue, Night CM = −₹34.44/order. Direction and city rankings are unchanged under all three definitions.</p>

<div class="fig">
  <img src="../assets/chart_03_hour_band_cm.png" alt="CM per Order by Hour Band and City Heatmap">
  <div class="cap">Figure 4. Contribution margin per order across hour bands and cities. Daytime bands are uniformly profitable (₹89–₹99/order) across all 4 cities; only the 00–04 Night window loses money due to fixed store overhead and higher rider pay (₹58 vs ₹34).</div>
</div>

<h3>City-Level Night Economics &amp; Store Break-Even</h3>
<table class="small-table">
  <tr>
    <th>City</th><th class="num">Night Stores</th><th class="num">Night Orders</th><th class="num">Ord / St-Night</th>
    <th class="num">Avg GMV</th><th class="num">Blended Var CM</th><th class="num">Store Cost/Ord</th>
    <th class="num">Actual CM/Ord</th><th class="num">₹25 Fee Var CM</th><th class="num">Break-Even*</th><th class="num">₹25 Steady CM/Ord</th>
  </tr>
  <tr><td><strong>Bengaluru</strong></td><td class="num">4</td><td class="num">10,070</td><td class="num">44.96</td><td class="num">₹477.32</td><td class="num">₹49.39</td><td class="num">₹51.16</td><td class="num neg">−₹1.77</td><td class="num">₹61.83</td><td class="num">37.2</td><td class="num pos">+₹7.90</td></tr>
  <tr><td><strong>Mumbai</strong></td><td class="num">4</td><td class="num">8,973</td><td class="num">40.06</td><td class="num">₹472.94</td><td class="num">₹48.01</td><td class="num">₹57.42</td><td class="num neg">−₹9.41</td><td class="num">₹61.93</td><td class="num">37.1</td><td class="num neg">−₹0.74</td></tr>
  <tr><td><strong>Gurugram</strong></td><td class="num">4</td><td class="num">5,239</td><td class="num">23.39</td><td class="num">₹471.39</td><td class="num">₹47.68</td><td class="num">₹98.34</td><td class="num neg">−₹50.65</td><td class="num">₹61.08</td><td class="num">37.7</td><td class="num neg">−₹47.92</td></tr>
  <tr><td><strong>Hyderabad</strong></td><td class="num">4</td><td class="num">5,061</td><td class="num">22.59</td><td class="num">₹478.21</td><td class="num">₹49.65</td><td class="num">₹101.80</td><td class="num neg">−₹52.14</td><td class="num">₹63.28</td><td class="num">36.3</td><td class="num neg">−₹43.85</td></tr>
</table>
<p style="font-size:7.6pt; color:#475569; margin-top:-6px;">*Break-even orders/store-night = ₹2,300 / Control Variable CM (at ₹25 delivery fee). Notice all 4 stores within each city perform evenly (no single outlier store dragging a city down — see Figure 5).</p>

<div class="fig">
  <img src="../assets/chart_04_store_breakeven.png" alt="Store Level Night Volume vs Break-Even Threshold">
  <div class="cap">Figure 5. Every single Bengaluru and Mumbai night store clears the ₹25-fee break-even line (37.1 orders/store-night) during the experiment; every Gurugram and Hyderabad store sits ~35–40% below it.</div>
</div>

<h3>Weekly Night Economics Trend (All 16 Night Stores, Since Launch)</h3>
<table class="small-table">
  <tr>
    <th>Launch Week</th><th class="num">Total Night Ord.</th><th class="num">Free Del. Ord.</th><th class="num">Control Ord.</th>
    <th class="num">Exp. Lift %</th><th class="num">Variable CM</th><th class="num">Fixed Store Cost</th><th class="num">Net Night CM</th><th class="num">CM / Order</th>
  </tr>
  <tr><td>W9 (28 Sep)</td><td class="num">3,946</td><td class="num">2,287</td><td class="num">1,659</td><td class="num pos">+36.57%</td><td class="num">₹1,82,793</td><td class="num">₹2,57,600</td><td class="num neg">−₹74,807</td><td class="num neg">−₹18.96</td></tr>
  <tr><td>W10 (05 Oct)</td><td class="num">3,766</td><td class="num">2,117</td><td class="num">1,649</td><td class="num pos">+27.19%</td><td class="num">₹1,85,693</td><td class="num">₹2,57,600</td><td class="num neg">−₹71,907</td><td class="num neg">−₹19.09</td></tr>
  <tr><td>W11 (12 Oct)</td><td class="num">3,791</td><td class="num">2,012</td><td class="num">1,779</td><td class="num pos">+12.05%</td><td class="num">₹1,83,981</td><td class="num">₹2,57,600</td><td class="num neg">−₹73,619</td><td class="num neg">−₹19.42</td></tr>
  <tr><td>W12 (19 Oct)</td><td class="num">3,560</td><td class="num">1,908</td><td class="num">1,652</td><td class="num pos">+14.42%</td><td class="num">₹1,72,792</td><td class="num">₹2,57,600</td><td class="num neg">−₹84,808</td><td class="num neg">−₹23.82</td></tr>
  <tr><td>W13 (26 Oct)</td><td class="num">3,538</td><td class="num">1,863</td><td class="num">1,675</td><td class="num pos">+10.19%</td><td class="num">₹1,73,671</td><td class="num">₹2,57,600</td><td class="num neg">−₹83,929</td><td class="num neg">−₹23.72</td></tr>
  <tr><td>W14 (02 Nov)</td><td class="num">3,637</td><td class="num">1,934</td><td class="num">1,703</td><td class="num pos">+12.51%</td><td class="num">₹1,79,757</td><td class="num">₹2,57,600</td><td class="num neg">−₹77,843</td><td class="num neg">−₹21.40</td></tr>
  <tr><td>W15 (09 Nov)</td><td class="num">3,567</td><td class="num">1,856</td><td class="num">1,711</td><td class="num">+7.47%</td><td class="num">₹1,73,420</td><td class="num">₹2,57,600</td><td class="num neg">−₹84,180</td><td class="num neg">−₹23.60</td></tr>
  <tr><td>W16 (16 Nov)</td><td class="num">3,538</td><td class="num">1,777</td><td class="num">1,761</td><td class="num">−0.03%</td><td class="num">₹1,77,180</td><td class="num">₹2,57,600</td><td class="num neg">−₹80,420</td><td class="num neg">−₹22.73</td></tr>
</table>
<p style="font-size:7.6pt; color:#475569; margin-top:-4px;"><strong>Key insight:</strong> Fixed night store overhead stays flat at ₹2,57,600/week (16 stores × 7 nights × ₹2,300), while decaying free-delivery orders worsen weekly night losses from −₹74.8k (W9) to −₹80.4k (W16). Right-sizing to 11 stores saves <strong>₹80,500 every single week</strong>.</p>

<!-- ==================== PAGE 5: M3 THE 12 BUSINESS QUESTIONS ==================== -->
<div class="page-break"></div>
<h2><span class="tag">M3</span> The 12 Business Questions — Verified Answer Table</h2>
<p>All answers are computed on cleaned, delivered orders (<code>status = 'DELIVERED'</code>, <code>is_test = 0</code>, duplicates removed, city spellings standardized, UTC shifted to IST, refunds joined via <code>-R</code> base ID). Both Python (<code>generate_charts_and_data.py</code>) and SQL Server T-SQL (<code>QueriesFolder/Zippto_Queries.sql</code>) match to the decimal.</p>

<table class="small-table">
  <tr>
    <th style="width:4%">#</th>
    <th style="width:31%">Question</th>
    <th style="width:27%">Verified Answer</th>
    <th style="width:38%">Query Summary (Full T-SQL in <code>Zippto_Queries.sql</code>)</th>
  </tr>
  <tr><td><strong>1</strong></td><td>Delivered orders after cleaning (all 16 weeks)</td><td class="pos"><strong>316,981</strong></td><td><code>SELECT COUNT(*) FROM dbo.vw_clean_delivered;</code></td></tr>
  <tr><td><strong>2</strong></td><td>Net GMV by city since launch, ranked</td><td><strong>1. Bengaluru:</strong> ₹32,123,771.74<br><strong>2. Mumbai:</strong> ₹29,164,027.49<br><strong>3. Gurugram:</strong> ₹17,017,372.66<br><strong>4. Hyderabad:</strong> ₹16,815,852.52</td><td><code>SELECT city, SUM(gmv - refunded_amount) AS net_gmv, RANK() OVER (ORDER BY SUM(net_gmv) DESC) FROM vw_clean_delivered WHERE since_launch=1 GROUP BY city;</code></td></tr>
  <tr><td><strong>3</strong></td><td>Share of orders since launch that are night (%)</td><td><strong>16.89%</strong><br>(29,343 / 173,726)</td><td><code>SELECT SUM(is_night)*100.0/COUNT(*) FROM vw_clean_delivered WHERE since_launch=1;</code></td></tr>
  <tr><td><strong>4</strong></td><td>AOV (GMV) of night and day orders since launch</td><td><strong>Night:</strong> ₹475.08<br><strong>Day:</strong> ₹575.30</td><td><code>SELECT is_night, AVG(gmv) FROM vw_clean_delivered WHERE since_launch=1 GROUP BY is_night;</code></td></tr>
  <tr><td><strong>5</strong></td><td>On-time % (delivered ≤ promised) since launch</td><td><strong>Night:</strong> 80.31%<br><strong>Day:</strong> 66.58%</td><td><code>SELECT is_night, AVG(CASE WHEN delivered_minutes&lt;=promised_minutes THEN 100.0 ELSE 0 END) FROM vw_clean_delivered WHERE since_launch=1 GROUP BY is_night;</code></td></tr>
  <tr><td><strong>6</strong></td><td>Contribution margin per order since launch (incl. 0-order store-nights)</td><td><strong>Night:</strong> <span class="neg">−₹21.52</span><br><strong>Day:</strong> <span class="pos">+₹97.17</span></td><td><code>CROSS JOIN</code> 16 night-enabled stores × 56 nights × ₹2,300 = ₹20,60,800 subtracted from night variable CM; divided by 29,343 night orders. (See Q6 CTE in SQL file.)</td></tr>
  <tr><td><strong>7</strong></td><td>City with most negative CM per night order</td><td><strong class="neg">Hyderabad (−₹52.14)</strong><br>(GUR −₹50.65, MUM −₹9.41, BLR −₹1.77)</td><td>City-level <code>CROSS JOIN</code> (4 stores × 56 nights × ₹2,300 = ₹5,15,200/city), ordered by <code>(var_cm - store_cost)/night_orders ASC</code>.</td></tr>
  <tr><td><strong>8</strong></td><td>Night repeat rate (≥2 night orders since launch)</td><td><strong>85.72%</strong><br>(7,687 / 8,968 customers)</td><td>Subquery counts night orders per <code>customer_id</code> since launch; computes <code>% with COUNT(*) &gt;= 2</code>.</td></tr>
  <tr><td><strong>9</strong></td><td>Refund rate (refunded GMV % of GMV) since launch</td><td><strong>Night:</strong> 2.72% (₹3.79L / ₹1.39Cr)<br><strong>Day:</strong> 1.81% (₹15.04L / ₹8.31Cr)</td><td><code>SELECT is_night, SUM(refunded_amount)*100.0/SUM(gmv) FROM vw_clean_delivered WHERE since_launch=1 GROUP BY is_night;</code></td></tr>
  <tr><td><strong>10</strong></td><td>Duplicate order rows removed</td><td><strong>3,702</strong></td><td><code>340,249 raw − 336,547 unique order_id = 3,702</code> (<code>SUM(cnt - 1)</code> from <code>HAVING COUNT(*) &gt; 1</code>).</td></tr>
  <tr><td><strong>11</strong></td><td>Raw rows with UTC timestamps</td><td><strong>102,224</strong></td><td><code>SELECT COUNT(*) FROM orders_raw WHERE RIGHT(RTRIM(created_at),1)='Z';</code> (exact match to <code>source_system='legacy_pos'</code>).</td></tr>
  <tr><td><strong>12</strong></td><td>Experiment: night orders/assigned user &amp; % lift</td><td><strong>Free Del.:</strong> 0.7467 (15,754 / 21,098)<br><strong>Control:</strong> 0.6501 (13,589 / 20,902)<br><strong>Lift:</strong> <span class="pos">+14.85%</span></td><td><code>LEFT JOIN</code> all 42,000 rows in <code>experiment_assignment</code> to night orders since launch; <code>(0.746706 / 0.650129 − 1) × 100 = +14.85%</code>.</td></tr>
</table>

<div class="callout" style="margin-top:8px;">
  <strong>Key Operational Note on Q10 &amp; Q11 vs <code>ZipptoDB</code>:</strong> Because <code>dbo.orders</code> in SSMS stores the post-dedup/post-test cleaned table (335,647 rows, retaining <code>was_utc = 1</code>), raw counts for Q10 (<strong>3,702</strong> dupes) and Q11 (<strong>102,224</strong> UTC rows) are captured during the Jupyter ingestion stage before dropping duplicates and recorded in <code>Cleaned_Data/data_quality_report.csv</code>. Commented raw-staging SQL queries are included in <code>Zippto_Queries.sql</code>.
</div>

<!-- ==================== PAGE 6: M4 EXPERIMENT READOUT ==================== -->
<div class="page-break"></div>
<h2><span class="tag">M4</span> Free-Delivery Experiment Readout (n = 42,000 Users)</h2>
<p>At launch (28 Sep 2026), Zippto randomized 42,000 customers into <code>free_delivery</code> (₹0 night fee, n = 21,098) and <code>control</code> (₹25 night fee, n = 20,902). Compliance was <strong>100.0%</strong>: every free-delivery night order paid ₹0 delivery fee (15,754/15,754), and every control night order paid ₹25 (13,589/13,589). Promo code <code>NIGHT15</code> usage was balanced across arms (18.0% vs 18.2%).</p>

<h3>Randomization &amp; Covariate Balance Check</h3>
<table class="small-table">
  <tr><th>Check</th><th class="num">Free Delivery (n=21,098)</th><th class="num">Control (n=20,902)</th><th class="num">Test Statistic</th><th class="num">p-value</th><th>Verdict</th></tr>
  <tr><td><strong>Sample Ratio Mismatch (50/50)</strong></td><td class="num">21,098 (50.23%)</td><td class="num">20,902 (49.77%)</td><td class="num">χ² = 0.91</td><td class="num">0.3389</td><td class="pos">PASS</td></tr>
  <tr><td><strong>City Distribution (4 cities)</strong></td><td class="num">BLR 7,255 / MUM 6,387</td><td class="num">BLR 7,119 / MUM 6,254</td><td class="num">χ² = 2.41</td><td class="num">0.4925</td><td class="pos">PASS</td></tr>
  <tr><td>Pre-Launch Orders/User (W1–W8)</td><td class="num">3.4076</td><td class="num">3.4141</td><td class="num">Welch t</td><td class="num">0.8257</td><td class="pos">PASS</td></tr>
  <tr><td>Pre-Launch GMV/User (W1–W8)</td><td class="num">₹1,961.78</td><td class="num">₹1,972.91</td><td class="num">Welch t</td><td class="num">0.5337</td><td class="pos">PASS</td></tr>
  <tr><td>Pre-Launch Active Share (%)</td><td class="num">86.82%</td><td class="num">85.77%</td><td class="num">Welch t</td><td class="num">0.0017</td><td class="neg">FLAG (minor, +1.05 pp)</td></tr>
  <tr><td>Customer Tenure (days at launch)</td><td class="num">253.62</td><td class="num">256.57</td><td class="num">Welch t</td><td class="num">0.0088</td><td class="neg">FLAG (minor, −2.95 d)</td></tr>
</table>
<p style="font-size:7.6pt; color:#475569; margin-top:-6px;"><strong>Honest limitation:</strong> Although SRM, city balance, pre-orders, and pre-GMV all pass cleanly, slight imbalances appear in <code>pre_active</code> and <code>tenure_days</code>. Because both arms converge identically by W16 (0.0842 vs 0.0843 orders/user) and pre-orders/GMV are identical, this minor imbalance does not drive our novelty finding.</p>

<h3>Pooled 8-Week Treatment Effects (Welch t-test, 95% CIs)</h3>
<table class="small-table">
  <tr><th>Metric (W9–W16 Night)</th><th class="num">Free Del.</th><th class="num">Control</th><th class="num">Abs Diff</th><th class="num">Rel % Lift</th><th class="num">95% CI (Diff)</th><th class="num">p-value</th></tr>
  <tr><td>Conversion Rate (≥1 night order)</td><td class="num">21.53%</td><td class="num">21.18%</td><td class="num">+0.35 pp</td><td class="num">+1.67%</td><td class="num">[−0.43, +1.14 pp]</td><td class="num">0.377 (NS)</td></tr>
  <tr><td><strong>Orders / Assigned User (Primary)</strong></td><td class="num">0.7467</td><td class="num">0.6501</td><td class="num">+0.0966</td><td class="num pos">+14.85%</td><td class="num">[+0.067, +0.126]</td><td class="num">1.66×10<sup>−10</sup></td></tr>
  <tr><td>Frequency (Orders / Night Buyer)</td><td class="num">3.4685</td><td class="num">3.0703</td><td class="num">+0.3982</td><td class="num pos">+12.97%</td><td class="num">Welch t</td><td class="num">2.17×10<sup>−29</sup></td></tr>
  <tr><td>AOV (GMV / Night Order)</td><td class="num">₹475.54</td><td class="num">₹474.54</td><td class="num">+₹0.99</td><td class="num">+0.21%</td><td class="num">Welch t</td><td class="num">0.707 (NS)</td></tr>
  <tr><td>On-Time % (Night Orders)</td><td class="num">80.36%</td><td class="num">80.26%</td><td class="num">+0.10 pp</td><td class="num">+0.12%</td><td class="num">Welch t</td><td class="num">0.823 (NS)</td></tr>
  <tr><td><strong>Variable CM / Night Order</strong></td><td class="num">₹37.26</td><td class="num">₹61.99</td><td class="num neg">−₹24.73</td><td class="num neg">−39.89%</td><td class="num">Fee waiver</td><td class="num">&lt;10<sup>−300</sup></td></tr>
  <tr><td><strong>Variable CM / Assigned User</strong></td><td class="num">₹27.82</td><td class="num">₹40.30</td><td class="num neg">−₹12.48</td><td class="num neg">−30.96%</td><td class="num">[−₹14.16, −₹10.80]</td><td class="num">5.50×10<sup>−48</sup></td></tr>
</table>

<div class="fig">
  <img src="../assets/chart_06_experiment_metrics.png" alt="Pooled 8-Week Experiment Outcomes">
  <div class="cap">Figure 6. Pooled 8-week outcomes across all 42,000 assigned users. Free delivery did not convert new night users (p=0.377) and reduced variable contribution margin per user by 31.0%.</div>
</div>

<div class="fig">
  <img src="../assets/chart_05_experiment_novelty.png" alt="Week-by-Week Novelty Decay">
  <div class="cap">Figure 7. <strong>The decisive finding:</strong> Week-by-week lift decays monotonically from <strong>+36.6% (W9)</strong> → +27.2% (W10) → +12.0% (W11) → +14.4% (W12) → +10.2% (W13) → +12.5% (W14) → +7.5% (W15, p=0.062 NS) → <strong>0.0% (W16, p=0.994)</strong>. The 8-week pooled average (+14.9%) would lead management to a costly mistake if read without time-series disaggregation.</div>
</div>

<p style="font-size:8pt;"><strong>City Heterogeneity (pooled W9–W16):</strong> Gurugram +21.88% · Mumbai +18.12% · Bengaluru +10.74% · Hyderabad +10.47%. Note that free delivery boosted pooled volume most in low-density Gurugram, yet still left it deeply unprofitable (−₹50.65/order).</p>

<!-- ==================== PAGE 7: M5 DASHBOARD & M7 AI JUDGMENT ==================== -->
<div class="page-break"></div>
<h2><span class="tag">M5</span> Dashboard Architecture: Power BI (SSMS) + Live Streamlit</h2>
<p>This project pairs two complementary dashboards: (1) the original <strong>Power BI Desktop workbook</strong> connected directly to <strong>SQL Server (<code>.\SQLEXPRESS / ZipptoDB</code> via SSMS)</strong>, and (2) an upgraded <strong>interactive Streamlit web app (<code>app.py</code>)</strong> deployed via GitHub → Streamlit Cloud for a free public evaluation URL with every required M5 metric, filter, and drill-down.</p>

<div class="fig">
  <img src="../assets/powerbi_dashboard.png" alt="Power BI Dashboard connected to SQL Server">
  <div class="cap">Figure 8. Original Power BI dashboard (<code>Dashboard/Ziptto dashboard analysis.pbix</code>) connected to SQL Server (<code>ZipptoDB</code> via SSMS). Shows daily order trend, city distribution, order status donut (335.65K total incl. cancelled/refunded), hourly area chart, and slicers for rider, status, city, and signup date.</div>
</div>

<div class="callout amber">
  <strong>Self-Audit &amp; Fixes Applied Between Power BI v1 and Streamlit v2:</strong>
  <ul>
    <li><strong>Fixed mislabeled chart:</strong> Power BI v1 plotted <code>source_system</code> (<code>app</code> vs <code>legacy_pos</code>) under the title <em>“Night VS Day Order Comparison”</em>. Those values actually mark IST vs UTC source systems, <strong>not</strong> Night (00–04 IST) vs Day! Fixed in <code>app.py</code> using <code>is_night</code> (<code>order_hour &lt; 4</code>).</li>
    <li><strong>Fixed KPI scope:</strong> Power BI v1 showed <code>335.65K</code> total rows (including 10,005 refund rows &amp; 8,661 cancelled rows) and avg GMV of ₹539.56. Streamlit v2 strictly evaluates the <strong>316,981 delivered orders</strong>.</li>
    <li><strong>Added missing M5 metrics &amp; filters:</strong> Added Net GMV, Contribution Margin/Order (with dynamic store-night cost allocation), Repeat Rate %, On-Time %, and filters for <strong>City, Hour Band, Week, and Experiment Group</strong>, plus store-level break-even drill-down &amp; an interactive what-if simulator.</li>
  </ul>
</div>

<h2><span class="tag">M7</span> AI Judgment: Honest Review</h2>
<table class="small-table">
  <tr>
    <th style="width:20%">Dimension</th>
    <th>Specific Examples from This Project</th>
  </tr>
  <tr>
    <td><strong>Where AI Helped</strong></td>
    <td>
      <ul>
        <li>Rapidly scaffolded the Python ETL cleaning assertions, T-SQL <code>CROSS JOIN</code> store-night CTE, Welch t-test / delta-method CI script, matplotlib visual styling, Streamlit dashboard layout, and HTML→PDF report template.</li>
        <li>Accelerated exploratory checks for subtle interactions (e.g., testing <em>both</em> pooled and week-by-week experiment lift, store-level dispersion, and daytime halo DiD).</li>
      </ul>
    </td>
  </tr>
  <tr>
    <td><strong>How I Checked It</strong></td>
    <td>
      <ul>
        <li><strong>Cross-engine reconciliation:</strong> Recomputed all 12 KPIs independently in Python (pandas/scipy) and SQL Server T-SQL (<code>ZipptoDB</code>) — confirming exact agreement (e.g., 316,981 delivered orders, 0.7467 vs 0.6501 experiment orders/user, +14.85% lift).</li>
        <li><strong>Hard assertions:</strong> Asserted 0 post-standardization duplicate conflicts, 0 unmapped cities, 0 null <code>delivered_minutes</code> in delivered rows, 100% 1:1 refund matching (10,005/10,005), and 0 store/rider/customer city mismatches.</li>
        <li><strong>Visual QA:</strong> Opened every generated chart PNG directly to verify axis labels, bar annotations, and signs matched raw tables.</li>
      </ul>
    </td>
  </tr>
  <tr>
    <td><strong>Where AI / Early Drafts Were Wrong</strong></td>
    <td>
      <ul>
        <li><strong>Error 1 — Wrong column mapped to Night vs Day:</strong> The initial Power BI visual plotted <code>source_system</code> (<code>app</code> vs <code>legacy_pos</code>) as “Night vs Day”, completely distorting the business split. Caught during audit by cross-tabulating <code>source_system</code> against <code>created_at</code> trailing <code>Z</code>.</li>
        <li><strong>Error 2 — Incomplete initial SQL cost logic:</strong> The first draft of <code>Zippto_Queries.sql</code> computed Q6 as average rider cost only (omitting packaging, 22% margin formula, and ₹2,300/store-night fixed cost), left Q7 as <code>PENDING</code>, and omitted the <code>since_launch</code> filter on Q2–Q9 and Q12. Also used <code>DATEADD(WEEK, -8, MAX(created_at_ist))</code> instead of the exact launch timestamp <code>'2026-09-28 00:00:00'</code>.</li>
        <li><strong>Error 3 — Missing hours in lookup table:</strong> An automated script assumed hours <code>4</code> and <code>5</code> existed in orders when indexing the hourly table and threw a <code>KeyError</code> — revealing zero orders actually occur between 04:00 and 05:59 IST.</li>
      </ul>
    </td>
  </tr>
</table>

<!-- ==================== PAGE 8: BONUS ANALYSES ==================== -->
<div class="page-break"></div>
<h2><span class="tag">BONUS +30</span> Daytime Halo, 4-Week Forecast &amp; Ask-the-Data Chat</h2>

<h3>Bonus 1: Do Night Users Order More During the Day Too?</h3>
<p>To test Growth’s claim that Night Owl builds an all-day habit, we ran <strong>two complementary tests</strong> comparing pre-launch (W1–W8) vs post-launch (W9–W16) daytime orders per user:</p>
<ul>
  <li><strong>Causal Experiment DiD (Free Delivery vs Control):</strong> Daytime orders rose +0.046/user in Free Delivery vs +0.007/user in Control (<strong>DiD = +0.039 orders/user, p = 0.125 — not significant</strong>).</li>
  <li><strong>Observational DiD (Night Buyers vs Non-Night Users):</strong> Daytime orders moved −0.015/user for night buyers (n = 8,968) vs +0.038/user for non-night users (n = 33,032) (<strong>DiD = −0.053 orders/user, p = 0.089 — not significant</strong>).</li>
  <li><strong>Takeaway:</strong> There is <strong>no statistically reliable evidence</strong> of a daytime halo or cannibalization. Night Owl must stand on its own unit economics.</li>
</ul>

<div class="fig">
  <img src="../assets/chart_07_daytime_halo.png" style="max-height:220px; width:auto;" alt="Daytime Halo Difference in Differences">
  <div class="cap">Figure 9. Pre- vs post-launch daytime orders per user. Neither the randomized experiment arm nor night-buyer cohort shows a statistically significant daytime lift.</div>
</div>

<h3>Bonus 2: 4-Week Night Demand Forecast (W17–W20)</h3>
<p>Because free-delivery novelty caused total blended night orders to trend down (−51.6 orders/wk, R² = 0.71, p = 0.0091), naively extrapolating the 50/50 total understates steady-state demand after the experiment stabilizes. Modeling the <strong>control arm scaled to 42,000 users</strong> (all users on ₹25 fee) gives a slightly positive, stable trajectory (+19.6 orders/wk, R² = 0.23, p = 0.228):</p>

<div class="fig">
  <img src="../assets/chart_08_forecast.png" style="max-height:230px; width:auto;" alt="4-Week Night Demand Forecast">
  <div class="cap">Figure 10. Four-week forecast (W17–W20) comparing the recommended steady-state ₹25-fee forecast (~3,501–3,560 orders/wk) against linear extrapolation of the decaying 50/50 blend (~3,281–3,436 orders/wk).</div>
</div>

<table class="small-table">
  <tr><th>Forecast Week</th><th class="num">Recommended: Steady-State ₹25 Fee</th><th class="num">Alternative: Blended 50/50 Trend</th><th class="num">Expected Store-Night Ord (11 Stores)</th></tr>
  <tr><td>W17 (23 Nov 2026)</td><td class="num"><strong>3,501</strong></td><td class="num">3,436</td><td class="num">45.5 (above 37.1 BE)</td></tr>
  <tr><td>W18 (30 Nov 2026)</td><td class="num"><strong>3,521</strong></td><td class="num">3,384</td><td class="num">45.7 (above 37.1 BE)</td></tr>
  <tr><td>W19 (07 Dec 2026)</td><td class="num"><strong>3,541</strong></td><td class="num">3,332</td><td class="num">46.0 (above 37.1 BE)</td></tr>
  <tr><td>W20 (14 Dec 2026)</td><td class="num"><strong>3,560</strong></td><td class="num">3,281</td><td class="num">46.2 (above 37.1 BE)</td></tr>
</table>

<h3>Bonus 3: Built-In “Ask the Data” Chat Assistant</h3>
<p>Tab 5 of the Streamlit app (<code>app.py</code>) includes an interactive natural-language Q&amp;A assistant powered directly by the filtered dataframe (requiring <strong>zero external API keys</strong> so evaluators can test it live immediately). It answers ad-hoc queries on contribution margin, worst/best city, break-even thresholds, experiment lift &amp; novelty decay, repeat rate, refund rate, SLA on-time %, daytime halo, and 4-week forecast.</p>

<p class="footer-note"><strong>Reproducibility:</strong> All tables, charts, and numbers in this report were computed directly from the Zippto Night Owl v1.1 dataset via <code>generate_charts_and_data.py</code>, cross-checked against SQL Server <code>ZipptoDB</code> (<code>QueriesFolder/Zippto_Queries.sql</code>), and rendered via headless Chromium. No fabricated metrics or screenshots were used.</p>

</body>
</html>
"""

HTML_PATH.write_text(html, encoding="utf-8")
print(f"Wrote HTML report: {HTML_PATH}")

# Render PDF using Chrome or Edge headless
browser_candidates = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
]
browser = next((p for p in browser_candidates if Path(p).exists()), None)
if not browser:
    raise RuntimeError("Neither Chrome nor Edge found for PDF export.")

cmd = [
    browser,
    "--headless=new",
    "--disable-gpu",
    "--no-pdf-header-footer",
    f"--print-to-pdf={PDF_PATH}",
    HTML_PATH.as_uri(),
]
res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
if res.returncode != 0 or not PDF_PATH.exists():
    # Fallback without =new
    cmd[1] = "--headless"
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)

if PDF_PATH.exists():
    print(f"Successfully generated PDF: {PDF_PATH} ({PDF_PATH.stat().st_size / 1e6:.2f} MB)")
else:
    raise RuntimeError(f"PDF export failed: {res.stderr}")
