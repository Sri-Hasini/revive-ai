# ReVive AI Phase-2 architecture (R1–R5)

```mermaid
flowchart TD
  U[Household browser / React + Vite] --> A[FastAPI REST backend]
  U --> G[Geolocation permission - optional]
  A --> V[Google Gemini photo analysis - key needed]
  A --> R[Explainable decision rules: 5 actions]
  A --> D[(SQLite: users, sessions, items, listings, pickups, impact_details, audit)]
  A --> O[OpenStreetMap Overpass - live sourced organizations]
  R --> C{Choose action}
  C --> RE[Reuse / repair instructions]
  C --> MP[Resale listing + in-app enquiries]
  C --> P[Pickup or drop-off request]
  P --> DP[Demo organization role accepts / completes]
  DP --> PDF[Donation PDF receipt on completion]
  RE --> I[Household confirms reuse]
  DP --> I
  I --> S[Points, CO2e and waste estimates]
  S --> L[Leaderboard and monthly PDF]
  A --> B[R4 role checks, rate limit and audit]
  B --> D
```

**Design boundaries:** Existing React home/dashboard styling retained. FastAPI remains the only backend. Passwords are PBKDF2-hashed; opaque bearer sessions expire after 12 hours. This implementation is a *local hackathon sandbox*, not a production marketplace. Live OSM POIs are not enrolled partners. The fictional demo organization is the only role enabled to accept requests. R3 rewards share the existing authentication and audit trail. The R5 language context translates rendered UI strings and requests localized vision descriptions, while API codes and the underlying database schema remain unchanged. English and Hindi use Web Speech with the selected locale. Telugu uses locally bundled Padmavathi Indian Telugu neural WAV clips for common results, alerts and guide steps; a local device Telugu voice or eSpeak NG WebAssembly worker handles unmatched text. Text remains on the device, and the player offers replay, pause and stop. A first-run guide persists locally.
