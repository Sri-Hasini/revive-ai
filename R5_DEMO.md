# R5 – Telugu, Hindi and accessible household web app

## Start

The R5 update extends the previously integrated R1–R4 code. No separate patch is required.

1. Extract the ZIP; open the directory containing `start.py` in VS Code.
2. Run `py start.py` (Windows) or `python start.py`.
3. Use **http://localhost:5173** for the React app. Port 8000 is the API, not the website.
4. For live photo recognition, put your own `GEMINI_API_KEY` in the root `.env` file and restart. Manual item entry works without the API key.

### R5 demonstration (MC-4)

1. Start on the home screen. The five-step onboarding opens on the first visit. Choose **తెలుగు**, then follow the steps or skip. Use the top-bar **Replay guide** control to reopen it in the selected language. Language and guide preferences survive reloads.
2. Log in as `user@example.com` with password `DemoPass123!` (fictional local test account). Open **Smart Revive**.
3. Select **Plastic**, enter a name (e.g. ప్లాస్టిక్ సీసా), choose a good condition, and choose reuse. Alternatively upload an actual photo with Gemini configured. Required questions adapt to the selected category.
4. Select the recommendation button. The result, explanation, available actions and key alerts display in the chosen language. With voice enabled, the app plays a short bundled Indian Telugu neural voice summary, even if the device has no Telugu voice. Unmatched dynamic text falls back to local speech. Use **Read result aloud** to repeat the result, or **Test Telugu audio** in the top bar to check audio immediately. A player appears; press Play if autoplay is blocked. The top bar can turn voice off or stop speech.
5. Switch to **हिन्दी** and repeat speech; the current recommendation remains visible and readable, with a **hi-IN** speech request. Switch back to English without losing your form state.
6. Save a reuse item and confirm it in **My Impact** to earn points. The dashboard, listings, pickups, profile, leaderboard and monthly reporting interface are translated.
7. In Chrome/Edge DevTools use mobile emulation, width **360 px**. The UI wraps naturally; the menu opens as a drawer. Use keyboard Tab and Escape to demonstrate focus indicators and guide dismissal.

### What is included

| R5 rubric | Implementation |
|---|---|
| 1 – Three languages | Translation catalog covering active screens and known system messages; language switch available on every active route. The selected language is persisted. API categories, statuses and action codes remain canonical. AI vision requests localized item descriptions; rules also recognize common Hindi/Telugu optional preference keywords. |
| 2 – Read aloud | Automatic recommendation and error-alert speech when enabled, using Web Speech API for `en-IN` and `hi-IN`, and bundled Indian Telugu neural audio and offline synthesis fallback for `te-IN`; repeat button, on/off and stop controls. No microphone permission or paid speech service needed. |
| 3 – 360 px / accessibility | Responsive grids, wrapping, readable contrast, focus indicators, labeled forms, semantic landmarks, keyboard-accessible native dialog and reduced-motion support. See the automated scan evidence below. |
| 4 – First-run guide | Five steps: choose language, add item, get recommendation, take action, track impact. Can skip, go back, proceed, finish and replay at any time. |

### Verification and evidence

- Original R1–R4 backend tests remain included; six additional R5 language tests cover the photo-language argument and multilingual note preference.
- Backend suite: **23 tests passed**.
- React production build: passed; the larger translation bundle produces a nonfatal Vite chunk-size warning.
- The browser check uses a **real local React frontend and FastAPI backend** for the manual recommendation, authenticated items/impact and simulated pickup. English and Hindi speech API calls are instrumented with a mock voice list to verify locale and text. The updated check deliberately omits Telugu from that list and checks real bundled Indian Telugu WAV decoding and playback. Physical speaker output is not tested.
- **20 tested screen/interaction states at 360 px: all had 360 px document/body width and zero reported WCAG violations.** See `evidence/r5/scan_results.json` for the WCAG 2A/2AA and 2.1A/AA axe-core scan at 360 pixels, plus the console transcript.
- No claimed Lighthouse numeric score: axe-core is the accessibility scanner used.

To reproduce the browser check on a fresh **sandbox database** (the test creates a reuse record, points, and pickup), start both servers with demo accounts. Install Python Playwright and Chromium, then add axe-core temporarily in the frontend:

```powershell
py -m pip install playwright
py -m playwright install chromium
cd frontend
npm install --no-save --package-lock=false axe-core
cd ..
py evidence/r5/browser_check.py
```

Use `CHROME_PATH` if you prefer an installed Chromium and `AXE_JS` if axe-core is stored elsewhere. The test must use a disposable database, not any production data. The browser check instruments only the native English/Hindi speech synthesis API, not Telugu WAV playback or the backend recommendation/action APIs.

### Honest limitations

- English/Hindi spoken voice quality depends on device support. Telugu uses bundled Indian Telugu neural synthetic speech for key messages, not a human recording. The eSpeak fallback remains robotic. The first dependency installation requires internet; Telugu speech itself does not call an external API. Browser autoplay policy can require pressing Play in the visible player. Physical speaker output was not tested in the headless environment.
- User-supplied names, listings, organization names/addresses from OpenStreetMap, email addresses, and original external resources are preserved as supplied; they are not automatically machine-translated. System labels and rules are localized. Existing PDF receipts/monthly reports and the developer Swagger API documentation remain in English; the web reporting screens are translated.
- Live Gemini recognition and OSM lookup need the key/network and real data. The R5 regression checks do not establish accuracy on 100 test photos, real partner coverage, or NFR latency/coverage claims.
- This is a sandbox. No production credentials, local database, downloaded dependencies or real personal data belong in the GitHub repo.
