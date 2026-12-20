R3 Integration Kit — ReVive AI (based on GitHub phase2/r1-r2-demo)
1. Stop the existing py start.py process (Ctrl+C).
2. Back up your existing project or commit your current work (exclude .env, DB, node_modules).
3. Extract this kit OUTSIDE the project folder.
4. Open PowerShell in the extracted kit folder:
       py apply_r3.py "E:\projects\ReViveAI-Phase2-R1-R2"
   Substitute your actual project root path (the folder with start.py).
   Script checks known anchors BEFORE writing, and backs up the three modified files to a sibling folder.
5. Open that existing project in VS Code, run:
       py start.py
   No additional libraries are required by R3. Existing ReportLab is used for the PDF.
6. Log in as a household user, open Smart Revive, choose REUSE, save the item.
7. Open My Impact, enter the item's approximate weight and confirm the reuse.
8. See the points, estimates and leaderboard. Monthly Reports offers a month selector and PDF.
9. For repair/donation/recycling, request a demo partner pickup in Smart Revive, log in as the
   organization, Accept then Complete; log back in as the household. Points appear automatically.
   Enter the actual/approximate weight and material in My Impact to estimate environmental impact.
10. Run tests in project root (use the same venv used by start.py):
       .\.venv\Scripts\python.exe -m pytest -q tests/test_r3.py
    If your existing venv uses a different path, use its python executable.
11. Review changed files in GitHub Desktop. Commit with message "Add R3 impact and rewards".
    Do not commit .env, session DB or any real personal data.
12. Read R3_IMPACT_METHOD.md: factors, assumptions and limitations are documented.

The patch adds a table through the existing initialization function; never delete the old SQLite DB.
This is a local demo. It preserves the existing five recommendations and doesn't change map/Gemini.
