# Handwritten Solution Video — Automation Flow

## What this does

This takes a static question image plus the teacher's narration audio and automatically produces the annotation layer synced to the audio. The output is a video where the solution is written out as handwriting on top of the original question slide, synced word-by-word to the narration. The question slide, the voice and the answer are untouched — only the handwritten annotation layer is generated.

The video this flow produces: **"Find the distance between the points A (1, 2) and (4, 6)" — answer 5 units, Option (C).** 1920×1080, 30 fps, 70.9 seconds.

Demo video (Google Drive): https://drive.google.com/file/d/17xosBauazB6AycMbZWMBI1ug_96HzXVu/view?usp=drivesdk

## The flow

```mermaid
flowchart LR
    A[Question + voice note<br/>in Google Drive] --> B[Fetch both files]
    B --> C[Transcribe narration<br/>Whisper word timings]
    C --> D[Solve + verify<br/>the answer]
    D --> E[Build the question slide<br/>same font, logo, watermark]
    E --> F[Handwrite the solution<br/>real stroke engine, synced]
    F --> G[Finish + encode<br/>1080p, -16 LUFS]
    G --> H[Upload MP4 to the<br/>final-assets Drive folder]
```

1. **Fetch** — the question file and the narration MP3 are pulled from Google Drive.
2. **Transcribe** — the narration is decoded to raw 16 kHz mono audio and transcribed with faster-whisper (`base`, word timestamps, VAD) to get the exact start and end time of every spoken word. Output: `words.json`.
3. **Solve + verify** — the question is solved step by step and the final answer and correct option are verified before anything is rendered. For the demo: d = √[(4−1)² + (6−2)²] = √25 = 5 units, Option (C).
4. **Slide** — the question slide is rebuilt in the exact original look: same sans font, logo top-right, faded watermark, question + four options. The solution is written on this same slide (a second slide is used only if the first one fills).
5. **Write** — the solution is handwritten with a real stroke engine (see below), synced to the narration: each line starts being written exactly when the teacher starts speaking it, and the pen speed follows the words.
6. **Finish + encode** — the correct option is circled in red with a green check, "Thank you!" fades in, and the video is encoded as 1080p MP4 at 30 fps with the audio normalised to −16 LUFS.
7. **Upload** — the finished MP4 is uploaded to the final-assets Google Drive folder.

## The prompt behind the writing

The first version revealed the text with a horizontal wipe, which looked like a bot moment — a pointer sliding horizontally while text appeared automatically. The fix that was asked for was to write the way a human writes:

> "If I want to write a letter M, first I draw the vertical line upwards, then downwards, then upwards, then downwards, and my M is completed. Similarly, H: I will draw a small vertical line, then from the middle of that line I will draw a horizontal line, and then join the vertical line. The pointer should move exactly in that way."

That is what this builds. The pen follows the real strokes of each letter — M is drawn up-down-up-down, H is stem, crossbar, stem, the dot on an i comes last, a √ is drawn tick first, then its bar, then the contents under it — and it lifts and moves fast between strokes instead of sliding through them.

## The stroke engine

`engine/strokes.py` turns a font glyph into real pen strokes:

- Each Kalam Light glyph is rendered at 4× scale, then thinned to its centreline (Zhang–Suen thinning, numpy only).
- A direction-aware walk traces the centreline into strokes — a naive split shatters letters, so diagonal steps consume the staircase corner pixel. Short spurs are pruned, nearby stroke endpoints are merged, and tiny strokes are dropped.
- Dot strokes (like the dot on an i) are drawn last. Pen width comes from ink area ÷ skeleton length.
- The result is visually indistinguishable from printed Kalam text — except it is drawn stroke by stroke, the way a hand writes it.

`engine/build_video_v3.py` drives the pen along those strokes, lifting it fast with no ink between strokes, and keys every line of the solution to the Whisper word timings so the writing and the voice stay in sync.

## Files in this repo

| File | What it does |
| --- | --- |
| `engine/strokes.py` | The stroke engine: glyph → centreline → real pen strokes |
| `engine/build_video_v3.py` | The renderer: question slide + handwritten solution + sync + encode |
| `engine/transcribe.py` | Whisper transcription with word timestamps → `words.json` |
| `fonts/Kalam-Light.ttf`, `fonts/Kalam-Regular.ttf` | The handwriting font (Kalam, Google Fonts) |

## How to run it

```bash
# 1. Put the inputs in place
#    inputs/question-slide-1.png  — the question slide
#    inputs/Audio.mp3             — the teacher's narration

# 2. Decode the audio and transcribe it (word timings)
ffmpeg -i inputs/Audio.mp3 -ar 16000 -ac 1 -f f32le /tmp/pw_new.raw
python3 engine/transcribe.py        # writes words.json

# 3. Render the full video (change PROJ at the top of the script to your folder)
python3 engine/build_video_v3.py full

# 4. Upload the finished MP4 to the final-assets Google Drive folder
```

Dependencies: Python 3.12, Pillow, numpy, scipy, faster-whisper, ffmpeg. No scikit-image, no OpenCV.

One honest note: the stroke engine and the transcription are generic and work for any question. The line layout inside `build_video_v3.py` (which lines are written, and at which word times) is written per question.

## Tools used

Google Drive · faster-whisper · Pillow + Kalam · ffmpeg · Python + numpy
