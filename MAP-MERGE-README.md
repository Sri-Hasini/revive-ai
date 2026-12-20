# ReVive AI – R1–R5 with original nearby map restored

**Base:** uploaded `ReViveAI-R1-R5-Clear-Indian-Telugu(1).zip`.
**Merged:** only the organization API, location service, original map marker/card experience and related CSS from `ReViveAI-Final-Integrated-R1-R4(1).zip`.
R3 impact, R4 roles, R5 Telugu/Hindi language/voice, AI recommendations and resale are retained from the R1–R5 original.

## Start (Windows PowerShell)
1. Extract the ZIP to a new folder and open the folder with `start.py`.
2. Install Python 3.10+ and Node 22+ if not already installed.
3. Run `Copy-Item .env.example .env` (only if .env does not exist). Add your own `GEMINI_API_KEY` and optional `GEOAPIFY_API_KEY` inside `.env`. Do **not** share the keys or commit `.env`.
4. Run `py start.py`, then open http://localhost:5173 and http://127.0.0.1:8000/api/health.
5. Select Smart Item Journey → identify or enter item → choose Repair/Donate/Recycle → Allow location. The map appears immediately, with a blue YOU pin; results appear as numbered pins and cards if the location API returns places.

## Location data caveat
- Actual businesses come from configured Geoapify / public OSM or team-curated sourced records in `backend/data/verified_organizations.json`. There are deliberately **no fabricated business locations**.
- An API returning zero places still displays the map and a useful external map search link. A Geoapify API key is strongly recommended when OSM searches are unreliable; the API must respond and have coverage.
- URL for backend diagnostic: http://127.0.0.1:8000/api/organizations/config. Check `geoapify_configured`.
- The source file `backend/data/verified_organizations.json` starts empty. You may add sourced organizations after verifying real coordinates, category, and contact details.
- Maps tiles need internet. Browser geolocation requires browser permission; manual latitude/longitude remains supported.

## Code changed
- backend/services/organization_service.py
- backend/routes/organizations.py
- backend/data/verified_organizations.json (empty but optional)
- frontend/src/components/ReviveWorkbench.jsx (only location-related UI/state; R5 language features kept)
- frontend/src/components/Phase2.css (appended location styles)
- .env.example (optional GEOAPIFY_API_KEY)

Run automated tests: `py -m pytest -q` (after installing backend requirements).
