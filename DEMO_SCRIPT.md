# PakkaSamadhan — 3-Minute Hackathon Demo Script

**Goal:** Show how municipal/utility teams move from *kaam-chalau* ticket closures to *pakka samadhan*—eliminating root causes and preventing repeat complaints.

---

### 0:00 – 0:35 | Hook & Data Ingestion (Overview)
- **Say:** *"Cities close thousands of citizen complaints every month with 'issue resolved', yet 40%+ of tickets come right back because the real problem is never fixed. Meet **PakkaSamadhan**."*
- **Action:**
  1. Point to the top-right **Upload CSV** button (optionally upload a sample CSV or click **Use Seed Dataset** to show instant ingestion of 1,500 bilingual English + Hinglish complaints).
  2. Highlight the **Overview** KPIs: Total Complaints (1,500), Repeat Complaint Rate, Recurring Root Issues detected via `all-MiniLM-L6-v2` + KMeans, and Open Early-Warning Alerts.
  3. Point to the **12-Month Trend** showing total filings vs. repeat/reopened tickets climbing together.

### 0:35 – 1:25 | Uncover the Hidden Root Cause (Issue Explorer)
- **Say:** *"Citizens phrase the same problem in completely different ways—sometimes English, sometimes Hinglish. Our embedding pipeline groups them automatically."*
- **Action:**
  1. Click **Water Pressure & Pump** in the Top 5 Recurring Issues table (jumps straight to **Issue Explorer**).
  2. Read the **Root Cause Diagnosis**: aging feeder pipeline leaks + booster pump starter/relay failures recurring every ~3 weeks in Ward 04 & Ward 07.
  3. Point to **Evidence & Representative Complaints** at the bottom: show `"Paani bilkul nahi aa raha subah se"` clustered together with `"Booster pump failed again in Ward 04"`, and highlight the shallow `"issue resolved"` remarks driving a high reopen rate.
  4. Point to **Recommended Source Fixes** (ultrasonic leak detection, replace starter relay, require PSI photo before closure).

### 1:25 – 2:05 | Early-Warning Alert & Spatial Hotspots (Alerts & Hotspots)
- **Say:** *"PakkaSamadhan doesn't just do post-mortems—it catches emerging failures before they overwhelm the helpline."*
- **Action:**
  1. Open **Alerts** from the sidebar (badge shows open alert count).
  2. Show the high-severity **Sewer & Drain Overflow** surge alert with its z-score, percentage increase above the 12-month baseline, and weekly spike chart.
  3. Open **Hotspots**, toggle between **Ward Grid** and **Leaflet Map**, and scroll to the **Ward × Category Matrix** showing exact ward-level concentration.

### 2:05 – 2:45 | Prevent Repeat Tickets at Intake (New Triage)
- **Say:** *"Now watch what happens when a brand-new complaint arrives today."*
- **Action:**
  1. Open **New Triage** and click the **"Low Water Pressure (Hinglish)"** preset (or type: *"Subah se paani ka pressure bilkul zero hai Ward 04 mein, booster pump fir trip ho gaya hai"*).
  2. Click **Analyze & Match Root Cause**.
  3. Show the instant output: **Likely Repeat Complaint**, similarity score, cluster repeat rate, why it's flagged, and the **Recommended Proven Fix**—preventing another useless `"issue resolved"` closure.

### 2:45 – 3:00 | Accountability & Close (Departments)
- **Action:** Open **Departments** and show the **Closure Quality Scorecard**—highlighting which departments have the highest shallow-closure & reopen rates (e.g., `"issue resolved"`, `"matter closed"`).
- **Say:** *"With PakkaSamadhan, organizations stop counting closed tickets and start delivering permanent fixes at the source. Thank you!"*

