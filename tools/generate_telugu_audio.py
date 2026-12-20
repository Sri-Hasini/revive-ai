"""Optional maintainer tool; regular users do not need Piper or the model."""
import argparse, json, wave
from pathlib import Path
from piper_tts import PiperVoice, SynthesisConfig
parser=argparse.ArgumentParser()
parser.add_argument('model',help='Path to official te_IN-padmavathi-medium.onnx (config adjacent)')
args=parser.parse_args()
root=Path(__file__).resolve().parents[1]
phrases=json.loads((root/'frontend/src/lib/teluguPhrases.json').read_text(encoding='utf-8'))
out=root/'frontend/src/assets/telugu'
out.mkdir(parents=True,exist_ok=True)
voice=PiperVoice.load(args.model)
config=SynthesisConfig(length_scale=1.10,noise_scale=0.45,noise_w_scale=0.55,sentence_silence=0.22)
for key,text in phrases.items():
    with wave.open(str(out/(key+'.wav')),'wb') as f:
        voice.synthesize_wav(text,f,syn_config=config)
    print(key, (out/(key+'.wav')).stat().st_size,flush=True)
