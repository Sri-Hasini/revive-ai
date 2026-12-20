# MC-2 demonstration — ReVive AI

**R1 (10 points), R2 (9 points)** — 19 December 2026, 11 AM.

## Demonstration order

1. From the repo root run `py start.py`. Confirm the backend API status is connected in the dashboard.
2. Log in as `user@example.com` / `DemoPass123!`.
3. Go to **Smart Revive**. Choose **Electronics**, **Single item**, and upload a real gadget photo. Add your `GEMINI_API_KEY` beforehand. Show AI item name, category and estimated visible condition. Answer the mandatory electronics questions.
4. Show the optional user preference and description fields. Explain how the five options remain distinct: **Reuse, Repair, Donate, Recycle**, plus **Resale (extra)**.
5. Demonstrate a repair recommendation with a real DIY resource. Explain that hazardous devices are directed away from unsafe resale.
6. Switch to **Group photo** and upload an image containing two or more distinct household items. Show how the team can select an item and answer its specific questionnaire.
7. Choose **Donate** or **Repair**, ask for location permission, set a radius and search real OpenStreetMap places. Select an OSM point; show its source link. Explain that an OSM point is not a verified partner. If no OSM results exist, increase radius or use manual coordinates.
8. Enter a general pickup area and press **Run full pickup demo with test partner**. Record the pickup ID.
9. Sign out, sign in as `partner@example.com` / `DemoPass123!`. Go to **Organization Inbox**; accept and complete the pickup.
10. Sign out, sign in as the user. In **My Pickups**, download the PDF for a **completed donation**.
11. Optional: Create and browse a sandbox resale listing for a usable item; send an enquiry from a different account.
12. Show automated tests: `py -m pytest -q tests`. Show simulated pickup evidence: `py -m backend.scripts.simulate_pickups`.

## What to disclose accurately

- No Gemini key → real photo identification is unavailable. Manual mode shows recommendations only; do not present it as AI vision.
- OSM results are real mapped locations with sources, **not** established accepting organizations. Verify 30 names and eligibility for the complete rubric.
- The partner pickup acceptance is a **simulated in-app transaction**, not actual NGO acceptance.
- The 100-image evaluation is provided as a reproducible script. Report 80% accuracy **only after actually evaluating 100 labeled photos**.
- The prior Vercel website still hosts Round 1 until both frontend and FastAPI backend are redeployed.
