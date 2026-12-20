# Clear, simple Indian Telugu voice (R5)

## Start and demo

1. Extract this ZIP into a fresh folder and open it in VS Code.
2. Run `py start.py` on Windows (or `python start.py` elsewhere).
3. Open http://localhost:5173, select **తెలుగు**, and press **తెలుగు ఆడియో పరీక్ష**.
4. Use Smart Revive, enter an item, choose its condition and get a recommendation. The app speaks a short Telugu message about the selected action. Use **సూచన వినండి** to repeat, and **ఆడియో ఆపండి** to stop.
5. Replay the five-step guide for more spoken Telugu instructions. English and Hindi retain their existing speech behavior.

## What changed
- The main Telugu result actions, important known alerts, sample and all five onboarding steps now have 50 bundled WAV clips. They were synthesized in advance using the public Piper **Padmavathi** medium Indian Telugu (`te_IN`) neural voice, with a slightly slower speaking rate and sentence gaps. There is no new runtime dependency, model download, API key or OS voice requirement.
- The recommendation clip is selected from the backend's actual canonical action. Unsafe material and rejected preferences have separate messages. Full detailed reasoning, names, IDs, and original status text remain visible, while the spoken summary is shorter and uses everyday Telugu.
- Common alerts have tailored simple messages. Unknown errors use a short instruction to read the displayed details and try again. Dynamic information outside the bundled clips uses a matching local device Telugu voice if available; otherwise the previous offline eSpeak-NG worker synthesizes it (now slower). If a bundled WAV fails to load, it falls back to the same local paths.
- The translated result, onboarding, controls and common action labels use simpler words, while English/Hindi translations, backend action codes, data, security, rewards and impact calculations are unchanged.
- All audio files are generated synthetic speech, not human recordings. The primary clips use Indian Telugu training and are designed for clarity, but natural pronunciation and speaker volume should be checked by a Telugu-speaking person on the actual demo device. Unmatched dynamic phrases using eSpeak can still sound robotic. Autoplay policies may require pressing Play on the visible player.

## Voice model and attribution
- Voice: **Padmavathi**, official Piper Telugu (India), medium, single speaker, 22,050 Hz. Model card: https://huggingface.co/rhasspy/piper-voices/blob/main/te/te_IN/padmavathi/medium/MODEL_CARD
- Model repository: https://huggingface.co/rhasspy/piper-voices (repository metadata lists MIT).
- Voice training credit: https://github.com/PravalX
- Dataset credit: AI4Bharat IndicVoices-R, https://huggingface.co/datasets/ai4bharat/indicvoices_r ; CC BY 4.0, https://creativecommons.org/licenses/by/4.0/ . See the supplied original model card in `docs/voice-model/PADMAVATHI_MODEL_CARD.md`.
- Generated audio is distributed with this project; the ONNX model and Piper dependencies are *not* included or required for use. The optional maintainer script `tools/generate_telugu_audio.py` can regenerate the clips using Piper TTS 1.9.2 and the model/config downloaded from the official repository. Phrase source: `frontend/src/lib/teluguPhrases.json`.
- The original npm eSpeak NG dependency remains the fallback and retains its upstream GPL-3.0-or-later license.

## Verification

`evidence/r5/browser_check.py` uses a Chromium browser with no system Telugu voice. It verifies actual bundled WAV response and advancing audio playback, English/Hindi API calls, the recommendation flow, 360 px layout and other R1–R5 interactions. All clips were separately checked for valid mono 22,050 Hz PCM WAV with nonzero audio samples. See the included test evidence.

Test results: 23 backend tests passed; production build passed; 20 states at 360 px had no horizontal overflow and no axe WCAG violations. The main recommendation and greeting were actually decoded and played in Chromium without a Telugu system voice. A compiled-build smoke test demonstrated guide playback, repeated playback, stopping and forced failure fallback to eSpeak. The 50 WAV files and checksums are listed in `evidence/r5/telugu_audio_manifest.json`. The test does not measure subjective pronunciation or intelligibility.
