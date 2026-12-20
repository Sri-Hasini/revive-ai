> Historical R5 audio fix. The latest version upgrades the primary clips to a clearer Indian Telugu neural voice; see [TELUGU_VOICE_UPGRADE.md](TELUGU_VOICE_UPGRADE.md). The offline worker remains a fallback.

# R5 Telugu audio fix

The previous R5 implementation used the browser Speech Synthesis API for all three languages. Many Windows and mobile devices have English/Hindi voices but no Telugu voice. This update keeps the original English/Hindi implementation and adds a dedicated Telugu synthesizer.

## Run and demonstrate
1. Extract this ZIP into a new folder. In that directory, run `py start.py` on Windows (or `python start.py` on Linux/macOS). Python and Node.js 22+ are required. The launcher uses the pinned frontend lockfile to install the new dependency.
2. Open http://localhost:5173. Select **తెలుగు** in the language switch; finish/skip the guide if needed.
3. Press **తెలుగు ఆడియో పరీక్ష** (Test Telugu audio). A native audio player appears, playing a Telugu greeting. If autoplay is restricted, press Play on the player.
4. Run Smart Revive using manual item entry or photo recognition. The recommendation is spoken automatically when Voice is on. Press the result's read-aloud button to repeat it.
5. Use the stop control to cancel current speech, or switch back to English/Hindi. You can also listen to the onboarding guide in Telugu.

## Implementation
- `frontend/src/lib/teluguSpeech.worker.js` synthesizes Telugu with eSpeak NG's `te` voice in a browser Web Worker. It emits a PCM WAV; the interface uses a Blob URL and an HTML audio player.
- No Telugu OS voice, paid speech service or additional API key is required. Speech text stays in the browser. The first project setup downloads dependencies; the voice engine is then served as an app asset, not an external speech service.
- English and Hindi remain on Web Speech. Voice preferences, read-aloud buttons, and all previous R1–R5 screens and functionality remain.
- The synthetic Telugu voice may sound robotic. Audio requires a modern browser with WebAssembly, Web Workers and WAV playback. Physical device volume and autoplay policy still matter.
- Third-party dependency: `espeak-ng@1.0.2` (GPL-3.0-or-later), installed through npm with its upstream licensing. The ZIP contains project source and lockfile, not copied `node_modules` or built artifacts. Review third-party licensing requirements before distributing compiled assets. Upstream project: https://github.com/espeak-ng/espeak-ng.

## Verification
Run the browser test in `evidence/r5/browser_check.py` as described in R5_DEMO.md. It intentionally mocks a device with only English and Hindi system voices; Telugu is produced by the real offline engine and decoded in Chromium. The test checks the actual WAV signature, nonzero audio data, duration and advancing playback time. It does not listen through a physical speaker.

Latest test results: 23 backend tests passed; production build passed; development and compiled production web apps both produced/played a Telugu WAV without a system Telugu voice. The test button output was 8.30 seconds and the Smart Revive recommendation was 16.47 seconds. All 20 scanned screen states at 360 px passed the axe WCAG checks (no reported violations or horizontal overflow). See evidence/r5/scan_results.json and evidence/r5/scan_transcript.txt.
