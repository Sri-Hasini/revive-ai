# ReVive AI — HackWithAditya Phase 2 (R1–R5 integrated)

**Iron Minds · HWA26-D8NH · Based directly on the team's uploaded Round-1 `main` ZIP.**

Original project source: https://github.com/Sri-Hasini/revive-ai  
Round-1 frontend: https://revive-ai-round1.vercel.app/  
Note: **The old Vercel deployment will not automatically run this upgraded backend.** Run both modules locally with the instructions below before deploying them.

**Map restoration:** This merged build restores the older numbered shop pins, blue YOUR-LOCATION marker, selectable cards and directions while keeping R1–R5 code. See `MAP-MERGE-README.md` for testing and API requirements.

## What this build provides

- Existing React/Vite landing-page design and dashboard visual system retained.
- Category drop-down: Electronics, Furniture, Clothing, Books, Plastic, Glass, Metal, Paper, Home Essentials, Other.
- Choose **single item** or **group photo** (Gemini may list multiple visible objects and estimated quantities).
- Select a photo. With a real `GEMINI_API_KEY`, Gemini returns identified item(s), category, visible condition and model confidence estimate. **No fake result is returned if Gemini is unavailable**. Manual description/recommendation is available.
- **Instant dynamic mandatory questions**: electronics (working/fault), furniture (stability/damage), clothing (wearability), books (readability), home essentials (safety). Plastic, paper, glass and metal have no extra mandatory questions. Condition is mandatory for electronics/furniture/clothing/books/home essentials, optional elsewhere.
- Optional natural-language preference and optional selection among **Reuse, Repair, Donate, Recycle, Resale**. Rules consider suitability; an unsafe/ineligible preferred action is refused with a reason. A suitable free-text preference can influence the action.
- Reuse guidance and linked category-appropriate repair resources.
- Only after clicking **Use my location**, browser requests user permission. Manual latitude/longitude input also available. Radius can be 5–100 km.
- Live **OpenStreetMap/Overpass** organizations plotted on Leaflet with individual OSM source links. Searches depend on real OSM coverage and network access. OSM categories do not guarantee that locations accept a particular item.
- User requests pickup; organization role accepts/completes requests in **explicit fictional demo-partner mode**. External OSM requests are saved locally but **not sent** to those organizations. Completed donation gets a generated **PDF receipt** (sandbox, not a tax receipt).
- A sandbox **resale listing** with product-specific attribute fields, asking price, city, image upload, searchable browse, in-app enquiries and seller inbox. **No payments or real-money transfers**.
- R3 household impact dashboard: confirmed reuse and completed pickups earn points; material-specific CO₂e and waste estimates; badges, anonymized community leaderboard, monthly PDF reports and documented assumptions.
- R4 role-based access: user, organisation and admin roles; PBKDF2 password hashing; opaque 12-hour sessions; endpoint role checks; login/registration and API rate limits; admin-only audit history; and reduced internal fields in the organisation pickup inbox.
- R5 English, Telugu and Hindi interface, selected-locale recommendation speech, first-run five-step guide with replay, mobile and accessibility fixes.
- Automated backend tests and real-data evidence scripts.

## One-command local setup (Windows / VS Code)

Prerequisites: **Python 3.10+**, **Node.js 22+**, npm and working internet for first-time dependency installation and live services.

1. Extract this ZIP. Open **the folder containing `start.py`** in VS Code (not the old Round-1 folder).
2. Open **Terminal → New Terminal** and run:

   ```powershell
   py start.py
   ```

   This creates `.env` if missing, installs backend/frontend dependencies on the first run, seeds **fictional sandbox accounts**, starts FastAPI on port 8000 and Vite on port 5173.

3. Open **http://localhost:5173** and click **Login** or **Dashboard Demo**.
4. Open **http://127.0.0.1:8000/docs** for API documentation.
5. Open the repo-root `.env` and set `GEMINI_API_KEY=YOUR_OWN_KEY` (do not commit or share it). **Restart the launcher** for real photo analysis. Without it, the UI shows an honest error and lets you enter item details manually.
6. Press **Ctrl+C** in the terminal to stop the servers.

**Demo accounts — sandbox only; not for deployment with these passwords:**

| Role | Email | Password |
|---|---|---|
| Household | `user@example.com` | `DemoPass123!` |
| Fictional organization | `partner@example.com` | `DemoPass123!` |
| Admin | `admin@example.com` | `DemoPass123!` |

You may also register your own `user` account; organization/admin accounts are seeded separately to prevent self-elevation.

### Manual two-terminal setup (if the launcher gives an error)

From the repository root:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m backend.seed_demo
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --port 8000
```

In another terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Frontend API environment variable is `VITE_API_BASE_URL=http://127.0.0.1:8000` (see `frontend/.env.example`). If deployed, use an actual public HTTPS FastAPI URL; localhost will **not** work from the public Vercel website. For deployments, update the backend CORS allowlist for your exact frontend URL and protect uploaded images and authentication appropriately.

## MC-2 demonstration (R1 + R2)

1. **User login** → Smart Revive.
2. Choose `Electronics`, `single`, and upload a phone photo (Gemini configured). It identifies item, category and *visually estimated* condition. Answer working/fault questions.
3. Add optional preference such as `Resale`, click **Get my best options**, and see the recommendation and explanation. If the item has a battery fault, repair/recycling may be safer than resale.
4. Repeat with a group photo. Select each identified object to evaluate it separately.
5. For a `Repair`/`Donate`/`Recycle` action, click **Ask permission to use my location**, set radius, click **Search nearby organizations** and select OSM places on the real map. For no location permission, manually enter GPS coordinates.
6. Click **Run full pickup demo with test partner** with a city/area. Log out.
7. **Organization login** `partner@example.com` → **Organization Inbox** → Accept → Complete. Log out.
8. **User login** → **My Pickups** → Download receipt PDF for completed donations.
9. For **Resale**, list a usable product with category-specific fields; open **Browse Items** and send in-app enquiry using a *different* demo household account.

## Requirements evidence — don't overclaim

| Requirement | Status in this ZIP | Still required for verified marks |
|---|---|---|
| R1 photo finds category and visible condition | **Implemented through real Gemini API when configured** | Check in your environment with actual images. Visual condition isn't internal working status. |
| R1 four choices with reasons, guides | **Implemented as explainable rules with extra Resale** | Verify recommendation quality with real test examples. |
| R1 ≥80% on 100 images | **Evaluation script supplied** | Supply **100 actual labeled images**, run script, report measured result. No accuracy number is invented. |
| R2 ≥30 repair/NGO/recycler map locations curated with sources | **Live OSM map and source links implemented** | Export candidates and *verify at least 30*; some locations may have fewer than 30 results. |
| R2 request + organization acceptance | **Functional for fictional sandbox organization** | Onboard any real organizations before calling it a live real-world partnership. |
| R2 completed-donation PDF | **Implemented + backend-tested** | Demonstrate PDF download in browser. |
| R2 ≥80% of test pickups accepted within 2 h | **Simulated API test script supplied** | Run, retain CSV, label as simulation; does not prove real partner responsiveness. |
| R3 impact and rewards | **Integrated: per-record waste/CO₂e estimates, completion-based points, leaderboard, monthly PDF** | Demonstrate reuse confirmation and partner completion; estimates and partner events are illustrative/simulated. See [methodology](R3_IMPACT_METHOD.md). |
| R4 roles, validation, rate limiting, password hashing, secrets and audit API | **Integrated; backend regression tests included** | Demonstrate role denials, trigger 429, and open the admin audit endpoint. In-process rate limits are for a single-process demo; use Redis-backed limits and production session controls before public deployment. |
| R5 accessibility/multilingual | **Implemented in the household UI:** language switch, speech, 360px responsive layout, replayable five-step onboarding | See [R5 guide and test evidence](R5_DEMO.md). Telugu uses bundled Indian Telugu neural audio for key messages, with an offline TTS fallback; English and Hindi use browser/OS voices. See [clear Telugu voice upgrade](TELUGU_VOICE_UPGRADE.md). |
| NFR latency <3 seconds, 60% coverage, E2E | **Tests and latency script included** | Benchmark actual Gemini latency; meet full coverage and frontend E2E by MC-4. |

### MC-3 R3 impact and rewards demonstration

1. Log in as a household user. Open **Smart Revive**, enter or identify an item, choose REUSE and save the item.
2. Open **My Impact**, confirm the reuse, enter the approximate mass and material. View CO₂e, waste diverted, and 30 points; incomplete or duplicate confirmations do not give extra points.
3. Request a simulated DONATE/REPAIR/RECYCLE pickup. Sign in as the demo organization, accept and complete it, then return to the household. Points appear automatically (40/50/20 respectively). Record the approximate mass and material to add environmental estimates.
4. Open **Leaderboard** for community rankings and badges, then **Monthly Reports** to choose a month and download a personal PDF.
5. R3 confirmations are authenticated, owner-checked, transactionally unique, rate-limited, and audited by the shared R4 mechanism. Read [R3_IMPACT_METHOD.md](R3_IMPACT_METHOD.md) for source factors and limitations. No real-world offset or monetary reward is promised.

### MC-4 R5 household accessibility demonstration

See [R5_DEMO.md](R5_DEMO.md) for the full walkthrough, testing methodology, results and limitations.

### R4 security demonstration

1. Log in as `user@example.com` and open `http://127.0.0.1:8000/docs`. Try `GET /api/pickups/inbox` or `GET /api/admin/audit` with the household token: the API returns **403**.
2. Log in as `partner@example.com`. The organization can open its pickup inbox and update only pickups assigned to its account; it cannot access the admin audit endpoint.
3. Log in as `admin@example.com`. Open `GET /api/admin/audit`; the response shows actor, role, timestamp, action and target.
4. Trigger the rate limit by sending more than **8 login requests in 60 seconds** from the same client IP to `POST /api/auth/login`. The next request returns **429** and a `Retry-After` header.
5. Critical actions such as registration, login/logout, item save, pickup request/status changes, resale listing/enquiry/closure and media upload create audit rows. Password hashes and bearer tokens are never returned by the audit endpoint.

The included limiter is in-memory and suitable for the single-process local demo only. A multi-worker or public deployment needs a shared Redis-backed limiter, HTTPS, secure cookie/session handling, and production secret management.

### Evidence commands

```powershell
# From root, with installed backend dependencies:
py -m pytest -q tests
py -m backend.scripts.simulate_pickups
py -m backend.scripts.export_organizations 16.989 82.247 50000
# Put 100 real photos under evidence/photos and complete labels before running:
py -m backend.scripts.evaluate_images evidence/100_images.csv
```

Copy `evidence/100_images_TEMPLATE.csv` to `evidence/100_images.csv`, then replace the example with **100 or more** file paths and correct labels. The export tool writes OSM **candidates**, not verified partners; verify names, category suitability and source URLs yourselves.

## Code architecture

See [ARCHITECTURE.md](ARCHITECTURE.md). Main folders:

- `frontend/src/pages/Home.jsx` – preserved team landing page; `Dashboard.jsx` – improved unified dashboard.
- `frontend/src/components/ReviveWorkbench.jsx` – category / group photo / questions / recommendation / locator / resale flow.
- `frontend/src/components/Marketplace.jsx`, `PickupPanel.jsx` – resale browsing and sandbox acceptance UI.
- `frontend/src/lib/api.js` – shared API helper and session handling.
- `backend/services/vision.py` – real Gemini photo recognition.
- `backend/services/phase2_recommender.py` – dynamic questions and transparent action rules.
- `backend/services/organization_service.py` – actual OSM locations with attribution.
- `backend/routes/` – auth, items, AI, decisions, organizations, pickups, marketplace, media.
- `backend/db.py`, `backend/security.py`, `backend/seed_demo.py` – local accounts and persistence.
- `backend/routes/impact.py` and `backend/services/impact.py` – R3 lifecycle rewards, estimates, reporting.
- `frontend/src/components/ImpactPanel.jsx` – R3 impact, leaderboard, reports.
- `backend/rate_limit.py` and `backend/routes/admin.py` – rate limits and admin-only audit trail.
- `tests/test_phase2.py`, `tests/test_r3.py`, `tests/test_integration.py` – original feature tests and merged R3/R4 checks.

## Important limitations & safe use

- The hackathon rules prohibit real payments and real personal data. **All listings, locations and partner transactions in the demonstration must use fictional account information and simulated prices; do not expose real people's contact details.**
- Images uploaded for marketplace listings are served as public local static files in this demo. Before a public deployment, add privacy/security measures, file cleanup and proper auth, plus production-grade session cookies, HTTPS and rate limiting.
- Real-world organizations from OSM are potential locations only. No pickup message has been sent to them.
- Gemini requires an API key, internet, free-tier availability and can return uncertain or incorrect results. The 80% and <3s benchmarks must be **measured**, not assumed.
- Do not upload `.env`, session databases, `node_modules`, `.venv` or real test users' private photos to GitHub.

## Team credit

This Phase-2 source reuses the team-owned Round-1 React layout and existing Python FastAPI, rule-based recommender and OSM modules, with integrated R1–R5 extensions. Each team member should review and be able to explain the code they present, as required by the HackWithAditya rules.
