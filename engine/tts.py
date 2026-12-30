"""Voiceover: one narration line per scene -> wav + timings json.
usage: python3 -I tts.py spec.json out_dir
"""
import json, os, sys
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro

MODELS = os.environ.get("MODELS_DIR", os.path.expanduser("~/.cache/mdsgtavi-models"))
spec = json.load(open(sys.argv[1]))
out = sys.argv[2]
os.makedirs(out, exist_ok=True)
k = Kokoro(f"{MODELS}/kokoro.onnx", f"{MODELS}/voices.bin")
voice = spec.get("voice", "am_michael")
speed = spec.get("speed", 1.08)
sr = 24000
parts = [np.zeros(int(0.35 * sr), dtype=np.float32)]
t, meta = 0.35, []
for sc in spec["scenes"]:
    s, sr = k.create(sc.get("say", sc["text"]), voice=voice, speed=speed, lang="en-us")
    d = len(s) / sr
    meta.append({"text": sc["text"], "start": t, "end": t + d})
    parts += [s.astype(np.float32), np.zeros(int(0.28 * sr), dtype=np.float32)]
    t += d + 0.28
parts.append(np.zeros(int(0.6 * sr), dtype=np.float32)); t += 0.6
sf.write(f"{out}/vo.wav", np.concatenate(parts), sr)
json.dump({"lines": meta, "duration": t}, open(f"{out}/timings.json", "w"), indent=1)
print(f"voiceover {t:.1f}s")
