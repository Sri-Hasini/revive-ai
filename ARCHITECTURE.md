# ReVive AI Phase-2 architecture (R1 + R2)

```mermaid
flowchart TD
  U[Household browser / React + Vite] --> A[FastAPI REST backend]
  U --> G[Geolocation permission - optional]
  A --> V[Google Gemini photo analysis - key needed]
  A --> R[Explainable decision rules: 5 actions]
  A --> D[(SQLite: users, sessions, items, listings, pickups, audit)]
  A --> O[OpenStreetMap Overpass - live sourced organizations]
  R --> C{Choose action}
  C --> RE[Reuse / repair instructions]
  C --> MP[Resale listing + in-app enquiries]
  C --> P[Pickup or drop-off request]
  P --> DP[Demo organization role accepts / completes]
  DP --> PDF[Donation PDF receipt on completion]
```

**Design boundaries:** Existing React home/dashboard styling retained. FastAPI remains the only backend. Passwords are PBKDF2-hashed; opaque bearer sessions expire after 12 hours. This implementation is a *local hackathon sandbox*, not a production marketplace. Live OSM POIs are not enrolled partners. The fictional demo organization is the only role enabled to accept requests. Incomplete Phase-2 R3/R5 modules should not be described as finished.
