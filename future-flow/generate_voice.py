#!/usr/bin/env python3
"""Generate narration for the quadratic-roots video with the locked ElevenLabs voice.
Key is loaded from ~/workspace/pw-new-video/.env (never printed).
Falls back to eleven_multilingual_v2 if eleven_v4 rejects the voice.
"""
import json, os, sys

PROJ = "/home/hatch/workspace/pw-quadratic-roots"
CFG = json.load(open("/home/hatch/workspace/pw-new-video/elevenlabs.json"))

# load key from .env without printing it
for line in open(CFG["api_key_env_file"]):
    line = line.strip()
    if line.startswith("ELEVENLABS_API_KEY="):
        os.environ["ELEVENLABS_API_KEY"] = line.split("=", 1)[1].strip()
        break
assert os.environ.get("ELEVENLABS_API_KEY"), "no key in .env"

from elevenlabs import ElevenLabs, VoiceSettings

# The runtime's NO_PROXY holds bare IPv6 literals (::1, [::1]) that httpx
# chokes on while parsing env ("Invalid port: ':1]'"). The HTTP(S)_PROXY
# vars themselves are a normal proxy URL and MUST stay: this VM has no
# direct egress (direct connect fails with an SSL error). Drop only NO_PROXY.
for _k in ("NO_PROXY", "no_proxy"):
    os.environ.pop(_k, None)

text = open(f"{PROJ}/narration.txt").read().strip()
VOICE = sys.argv[1] if len(sys.argv) > 1 else CFG["voice_id"]
print("chars:", len(text), "voice:", VOICE)

client = ElevenLabs()
out = f"{PROJ}/narration-elevenlabs.mp3"
for model in (CFG["model_id"], "eleven_multilingual_v2"):
    try:
        audio = client.text_to_speech.convert(
            text=text,
            voice_id=VOICE,
            model_id=model,
            voice_settings=VoiceSettings(
                stability=CFG["stability"],
                similarity_boost=CFG["similarity_boost"],
            ),
        )
        with open(out, "wb") as f:
            for chunk in audio:
                f.write(chunk)
        print("OK model:", model, "bytes:", os.path.getsize(out))
        break
    except Exception as e:
        print("FAILED model:", model, "->", type(e).__name__, str(e)[:300])
        if model == "eleven_multilingual_v2":
            sys.exit(1)
