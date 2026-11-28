import json
import numpy as np
from faster_whisper import WhisperModel
audio = np.fromfile("/tmp/pw_new.raw", dtype=np.float32)
model = WhisperModel("base", device="cpu", compute_type="int8")
segments, info = model.transcribe(
    audio, language="en", word_timestamps=True, vad_filter=True,
)
out = {"duration": info.duration, "language": info.language, "words": []}
for seg in segments:
    for w in (seg.words or []):
        out["words"].append({"w": w.word, "s": round(w.start, 2), "e": round(w.end, 2)})
with open("/home/hatch/workspace/pw-new-video/words.json", "w") as f:
    json.dump(out, f, indent=1)
print("duration", info.duration, "words", len(out["words"]))
print(" ".join(w["w"] for w in out["words"]))
for w in out["words"]:
    print(f"{w['s']:6.2f}-{w['e']:6.2f}  {w['w']}")
