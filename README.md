# PakkaSamadhan — Permanent Grievance Resolution & Root-Cause Intelligence

Municipal portals, utilities, and government grievance desks close tickets one by one without fixing the underlying failure—causing citizens to refile the same complaints repeatedly. **PakkaSamadhan** (*"Permanent Solution"*) clusters incoming grievances semantically, flags repeat & shallow-closure patterns, diagnoses the systemic root cause, detects rising surges early, and triages new complaints to proven fixes before another superficial closure happens.

---

## Architecture Overview

```
CSV Upload / Seed (~1,500 grievances)
        │
        ▼
[1] NLP & Clustering (services/nlp_service.py)
    ├─ Sentence-Transformers (all-MiniLM-L6-v2) L2 embeddings
    │  (automatic TF-IDF + SVD fallback if offline)
    └─ Silhouette-guided KMeans clustering + centroid caching
        │
        ▼
[2] Repeat & Closure Quality Engine (services/repeat_service.py)
    ├─ Flags reopened tickets, repeat_count >= 1, and same-citizen refilings within 30 days
    └─ Detects shallow resolution remarks ("issue resolved", "done", etc.) per department
        │
        ├──► [3] Early-Warning Detector (services/alert_service.py)
        │        └─ Compares recent 2-week volume vs. 12-month baseline (z-score & % surge)
        │
        └──► [4] Root-Cause Synthesizer (services/rootcause_service.py)
                 └─ Gemini API (GEMINI_API_KEY from .env) -> structured JSON
                    (graceful rule-based fallback if key missing or API fails)
        │
        ▼
[5] Precomputed Cache (backend/data/cache/) + FastAPI REST API
        │
        ▼
[6] React + Vite Dashboard (Recharts + Leaflet / Ward Grid + CSS-variable theme.css)
```

---

## Folder Structure

```text
anti/
├── backend/
│   ├── app/
│   │   ├── config.py              # Env loading & shallow-remark rules
│   │   ├── main.py                # FastAPI routes & startup cache loader
│   │   └── models.py              # Pydantic request/response schemas
│   ├── services/
│   │   ├── data_service.py        # CSV ingestion, normalization, ward geo metadata
│   │   ├── nlp_service.py         # all-MiniLM-L6-v2 embeddings & KMeans clustering
│   │   ├── repeat_service.py      # Repeat detection & department closure quality
│   │   ├── alert_service.py       # Weekly baseline z-score early warnings
│   │   ├── rootcause_service.py   # Gemini API structured JSON + rule-based fallback
│   │   └── pipeline_service.py    # End-to-end orchestrator, disk cache & triage
│   ├── scripts/
│   │   ├── seed_data.py           # One-command 1,500-complaint synthetic generator
│   │   └── precompute.py          # Precomputes embeddings, clusters & cache
│   ├── data/                      # Seed CSV, active CSV & cache artifacts
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── api/client.js          # Fetch wrapper for FastAPI endpoints
│   │   ├── components/            # Badges, StateBox, WardLeafletMap
│   │   ├── pages/                 # Overview, Hotspots, IssueExplorer, Alerts, Triage, Departments
│   │   ├── theme.css              # ALL colors as CSS variables (ready for your palette)
│   │   ├── index.css              # Layout & component styles using var(--*) only
│   │   └── App.jsx
│   ├── index.html
│   ├── package.json
│   └── vite.config.js             # Proxies /api -> http://127.0.0.1:8000
├── DEMO_SCRIPT.md                 # 3-minute hackathon pitch & click-by-click walkthrough
└── README.md
```

---

## Setup & Run Steps

### 1. Backend Setup

```bash
cd backend
python -m venv .venv

# Windows (PowerShell or CMD):
.venv\Scripts\activate
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
```

*(Optional)* Configure Gemini API key:
```bash
copy .env.example .env
# Edit backend/.env and set GEMINI_API_KEY=your_key_here
```
> **Note:** Leaving `GEMINI_API_KEY` blank automatically uses the built-in deterministic root-cause synthesizer so the full demo works offline and never breaks.

### 2. One-Command Seed & Precompute

Generate the ~1,500-complaint realistic dataset (English + Hinglish variation, hidden recurring patterns, shallow remarks, and recent rising surge) and precompute embeddings/clusters:

```bash
# From backend/
python scripts/seed_data.py
python scripts/precompute.py
```

### 3. Start the Backend Server

```bash
# From backend/
uvicorn app.main:app --reload --port 8000
```

API docs available at `http://127.0.0.1:8000/docs`.

### 4. Start the Frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

---

## Deploy on Render (Single-Service Blueprint)

A [render.yaml](render.yaml) Blueprint and lightweight [backend/requirements-render.txt](backend/requirements-render.txt) are included so FastAPI serves both `/api/*` and the built React app from a single Render URL (free-tier 512 MB RAM friendly):

1. Push to GitHub (`raajveer20/PakkaSamadhan`).
2. In Render Dashboard -> **New +** -> **Blueprint** -> connect `raajveer20/PakkaSamadhan`.
3. Optionally enter `GEMINI_API_KEY` when prompted (leave blank to use the built-in rule-based analyzer).
4. Click **Apply** — Render builds `frontend/dist`, precomputes the cache, and boots the app at `https://pakkasamadhan.onrender.com`.

---

## Security Notes

- **CORS & Security Headers**: CORS is restricted to `ALLOWED_ORIGINS` (plus `RENDER_EXTERNAL_URL`), with `Content-Security-Policy`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, and `Permissions-Policy` applied to all responses.
- **Input & Upload Hardening**: Strict Pydantic `TriageRequest` validation, `.csv` extension/MIME checks, 5 MB / 10,000-row upload limits, CSV formula-injection neutralization, and sanitized server error responses.
- **Rate Limiting**: In-memory sliding-window rate limiter on `/api/upload`, `/api/reanalyze` (10/min), `/api/triage` (30/min), and read routes (120/min).
- **Citizen Privacy & XSS Protection**: Citizen IDs are deterministically anonymized (`ANON-<hash>`) via `mask_citizen_id()`, Leaflet markers are built using safe DOM `textContent` APIs (no raw HTML interpolation), and the Gemini API key is passed via `x-goog-api-key` headers rather than URL query strings.

---

## Accessibility Statement (WCAG 2.1 AA)

- Semantic landmarks (`<header>`, `<nav>`, `<main>`, `<aside>`, `<section>`, `<article>`, `<footer>`), single `<h1>` per view, skip-to-main-content link, and dynamic per-page `<title>` + `aria-current="page"`.
- Keyboard navigation and visible `:focus-visible` outlines across all buttons, navigation items, ward tiles, cluster list items, and Leaflet markers, plus `prefers-reduced-motion` support and 320px / 200% zoom responsiveness with ≥ 44×44px touch targets.
- Programmatic `<label>` / `aria-describedby` / `role="alert"` validation on forms, `aria-live="polite"` status regions, `role="progressbar"` metrics, `<caption>` + `<th scope>` on tables, and toggleable accessible data tables alongside every chart.

---

## Testing & Linting

```bash
# Backend unit/security tests & linter
cd backend
.venv\Scripts\pytest.exe tests
.venv\Scripts\ruff.exe check app services tests

# Frontend lint, axe-core accessibility tests & build
cd frontend
npm run lint
npm test
npm run build
```

---

## Customizing the Color Palette

All colors live exclusively in `frontend/src/theme.css` as CSS variables (`--bg-app`, `--accent-primary`, `--severity-high-*`, `--confidence-*`, `--heat-0..4`, `--chart-1..3`, etc.). Neutral grayscale placeholders are pre-filled so the UI is legible immediately; replace those values in `frontend/src/theme.css` to apply any custom brand palette across every card, chart, badge, and map marker.

---

## API Endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/api/summary` | Dashboard KPIs, top 5 recurring issues, and 12-month trend |
| `GET` | `/api/clusters` | List of detected complaint clusters with repeat/reopen/shallow rates |
| `GET` | `/api/clusters/{id}` | Full root-cause JSON, evidence, timeline, wards, and sample complaints |
| `GET` | `/api/hotspots` | Ward-level repeat metrics (grid + Leaflet lat/lng) and Ward × Category matrix |
| `GET` | `/api/alerts` | Early-warning surge alerts with z-scores and weekly series |
| `GET` | `/api/departments` | Department reopen rates, shallow closure rates, and quality scores |
| `POST` | `/api/triage` | Match a new complaint to nearest cluster, repeat risk, and proven fix |
| `POST` | `/api/upload` | Ingest a CSV file and rebuild embeddings/clusters/cache |
| `POST` | `/api/reanalyze` | Re-run analysis on current data or reset to seed (`{"use_seed": true}`) |

---

## 3-Minute Demo Script

See [DEMO_SCRIPT.md](DEMO_SCRIPT.md) for the full presenter walkthrough:
1. **0:00 – 0:35** Upload CSV / load 1,500 seeded grievances & show Overview KPIs
2. **0:35 – 1:25** Explore clusters -> open **Water Pressure / Pump Failures** -> show root cause, evidence, Hinglish+English clustering & shallow closures
3. **1:25 – 2:05** Open **Alerts** & **Hotspots** -> show the recent surge early-warning z-score alert and Ward × Category matrix
4. **2:05 – 2:45** Open **New Triage** -> type a fresh Hinglish/English complaint -> get repeat risk & source fix
5. **2:45 – 3:00** Show **Departments** closure quality scorecard & wrap up

