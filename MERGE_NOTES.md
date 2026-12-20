# R1–R4 merged repository

## Inputs

- `revive-ai-phase2-r4-ready(1).zip`: full R1/R2 project with R4 security.
- `ReViveAI-R3-Integration-Kit-zip(1).zip`: R3 impact and rewards integration payload.

The R4 full project was used as the base. The R3 kit was applied directly to that base.
All original R4 files are present. All six R3 payload files are integrated into their
intended project paths. The R3 patch instructions and installer source are retained
as historical text in `docs/integration-reference/`; the installation step is already done.

## Preserved functionality

| Area | Features |
|---|---|
| R1 | Gemini photo recognition (with key), single/group modes, manual input, category questions, rule-based reuse/repair/donate/recycle/resale recommendations, repair resources |
| R2 | OSM/Leaflet nearby discovery, location consent or manual coordinates, pickup requests, sandbox organization acceptance and completion, donation receipt PDF, resale listings and in-app enquiries |
| R3 | My Impact, per-record estimated CO₂e/waste, points (reuse 30 / repair 50 / donate 40 / recycle 20), badges, pseudonymous leaderboard, monthly personal report PDF, factor documentation |
| R4 | Household/organization/admin roles, hashed passwords and 12-hour bearer sessions, input validation and ownership checks, rate limits, restricted organization inbox, admin audit API, shared audit records for impact confirmations |

The original screenshots, requirements document, evidence templates/sample CSV, scripts,
and batch launchers remain included.

## Adjustments made while merging

- Additive SQLite `impact_details` migration, impact router registration, and dashboard menu/view integration.
- Update health metadata/README/architecture and add a shortcut to My Impact; no redesign.
- Reset rate-limit state between test cases; add four cross-module regression tests.
- Repair two missing optional npm lockfile entries so `npm ci` works. Direct package requirements remain unchanged.
- Exclude local environments, dependency folders, caches, databases and real secrets from the ZIP.

## Verified on the merge environment

- Python 3.12 / Node.js 24: dependency installation succeeded.
- `python -m pytest -q tests`: **17 passed** (13 original tests, 4 added cross-module tests).
- `npm ci` and `npm run build` from `frontend/`: passed.
- Existing R4 project paths and R3 payload paths checked against the merged repository.
- The actual Gemini API, live OSM search and full browser E2E were not tested here;
  they require live-service configuration and separate evidence.
- R5 multilingual/accessibility completion and full NFR evidence are outside this merge.
- This application remains a local hackathon sandbox, not a production security certification.
  Real organization enrolment, measured accuracy, verified map coverage and production-grade
  session/upload/rate-limit hardening are not supplied by the integration.

## Subsequent R5 extension

The original R1–R4 files and integration notes above remain as historical provenance. R5 is now added to the same source tree; see R5_DEMO.md for the new implementation and verification. NFR accuracy/coverage/latency evidence remains separate.
