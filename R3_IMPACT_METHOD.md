# ReVive AI — R3 impact and rewards methodology

## Workflow

- A saved REUSE item is not a completed action. The household must confirm that it was actually reused, supply an approximate mass in kg, and choose a material in My Impact.
- Completed DONATE, REPAIR and RECYCLE pickups come from the existing pickup workflow. Points appear immediately after the assigned demo organization marks the request completed. Until the household records its weight/material, environmental totals omit that record and show the number of missing estimates.
- A single `impact_details` row is allowed for each (source, source_id). The server also checks ownership, action, completion and positive mass. Duplicate submissions cannot add points twice to the same record. This does not detect duplicate physical items submitted as separate saved records.
- RESALE is retained elsewhere in the app but is not awarded points because the current listing/inquiry module does not confirm a completed transaction.
- Points per completed record: reuse 30, repair 50, donate 40, recycle 20. Badges: Eco Beginner <100, Eco Warrior 100–299, Sustainability Champion ≥300. These are project design choices, not official hackathon scores or money.
- A group photo may contain multiple separate identified types. Save one record per item or a single batch with its total mass; points are counted per completed record, not per image-detected quantity.
- The leaderboard is derived from household activity, not static rankings. Pseudonyms protect account identity. Reports use the completion date in Asia/Kolkata, not the date a weight was added. Reuse is self-confirmed; pickup data in this prototype comes from simulated partner actions.

## Estimates

Waste diverted (kg) = user-supplied approximate item/batch mass kept out of the immediate waste stream. It does not mean that waste is permanently eliminated. It is not a weighbridge measurement.

Carbon avoided (kg CO2e) = recorded mass (kg) × material/action factor (kg CO2e per kg). No AI-generated factors.

**US EPA WARM version 16 (December 2023), Management Practices Chapters, Chapter 1 Exhibit 1-1, source reduction, recycling and landfill columns.** [Source PDF](https://www.epa.gov/system/files/documents/2024-01/warm_management_practices_v16_dec.pdf). WARM numbers are metric tonnes CO2e per US short ton (907.18474 kg). The raw values below are in those units; multiply difference by 1000/907.18474 to obtain kg CO2e/kg.

| Material | Source reduction/current mix | Recycling | Landfill |
|---|---:|---:|---:|
| Mixed electronics | -20.79 | -0.90 | 0.02 |
| Portable electronic devices | -29.83 | -1.06 | 0.02 |
| Mixed plastics | -1.87 | -0.93 | 0.02 |
| Glass | -0.53 | -0.28 | 0.02 |
| Mixed metals | -3.65 | -4.39 | 0.02 |
| Mixed paper (general) | -6.07 | -3.55 | 0.07 |
| Textbooks | -9.02 | -3.10 | 1.13 |
| Dimensional lumber (solid wood proxy) | -2.11 | not used because WARM models this as reuse | -0.92 |

- For recycling, the factor is (landfill − recycling) × 1000/907.18474. Wood recycling has no estimate in this implementation.
- For reuse, repair and donation, the factor is (landfill − source reduction) × 1000/907.18474 × 0.5. The 50% discount is an illustrative project assumption for uncertain displacement and additional impacts, not a validated EPA repair/donation coefficient. Example: 1 kg mixed plastics reused gives about 1.042 kg CO2e under this assumption.
- WARM §1.3.1 describes source reduction as a way of modeling reuse. Applying reuse to repair and donation assumes that a functional item replaces some new production. It does not guarantee that a donation is subsequently reused.
- Textiles: [WRAP Clothing Knowledge Hub — Metrics](https://ckh.wrap.org.uk/clothingKnowledgeHub/detail/143), citing McGill et al. (2010), reports 4 kg CO2e/kg UK reused clothing and household textiles and 0.7 kg CO2e/kg recycled. This app uses those reuse/recycling values and a 50% project discount for repair and donation proxies (2 kg CO2e/kg). This is separate from the WARM landfill comparison.
- Unknown materials are explicitly marked unknown: the carbon estimate is null, not an invented universal factor. Missing estimates are reported separately from known totals. A category-specific dropdown asks the user to select an applicable material proxy.
- These internationally sourced screening estimates are not India-specific, certified, actual emissions savings, or offsets. They do not model local energy, individual product lifecycle, actual repaired parts, actual displacement, downstream resale/donation or transport. Simulated pickup completion is not a real-world outcome.

## API

| Method | Path | Purpose |
|---|---|---|
| GET | /api/impact/mine?month=2026-12 | Own totals, month history, pending actions |
| POST | /api/impact/record | Confirm reuse or add weight/material to completed pickup |
| GET | /api/impact/leaderboard | Household community scores sorted by points |
| GET | /api/impact/report?month=2026-12 | Authenticated monthly PDF |

All four require a household bearer session and the user role. SQLite migration is additive; existing R1/R2 tables, records, map integrations, accounts and image recognition are retained. R4 security middleware, role checks and shared audit logging are integrated in this build. Full browser end-to-end evidence and local India-specific factors require further work.
