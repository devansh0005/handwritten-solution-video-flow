# Handwritten Solution Video — Automation Flow

How a maths question becomes a finished handwritten-solution video — and how the same video gets made from just a text question.

## The video we lock

A 1080p MP4, about 60–70 seconds. The question slide looks exactly like the original: same sans font, logo top-right, faded watermark, question plus four options. The solution is handwritten ON that same slide, stroke by stroke, the way a hand writes — the pen traces each letter's centreline, lifts between strokes, never a horizontal wipe. The writing is synced word-by-word to the narration, the correct option gets circled with a green check, and it ends with "Thank you!".

## Current flow — Drive in, Drive out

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

1. **Input** — the question (PPT, PDF or image) and the voiceover (MP3) arrive in a Google Drive folder.
2. **Fetch** — both files are pulled from Drive.
3. **Transcribe** — the narration is transcribed with Whisper to get word-by-word timings.
4. **Solve + verify** — the question is solved step by step, and the final answer and correct option are verified before rendering.
5. **Slide** — the question slide is rebuilt in the same look: same sans font, logo top-right, faded watermark, question + options.
6. **Write** — the solution is handwritten on that same slide with a real stroke engine (Kalam Light): the pen follows each letter's actual strokes — M is drawn up-down-up-down, H is stem, crossbar, stem — lifting fast between strokes, synced to the narration as each step is spoken.
7. **Finish + encode** — the correct option is circled in red with a green check, "Thank you!" fades in, and the video is encoded as 1080p MP4 with the audio normalised to −16 LUFS.
8. **Upload** — the finished MP4 is uploaded to the final-assets Google Drive folder.

From the assets folder, the video can go straight to Instagram, YouTube, or anywhere else — that publishing automation can be built too.

## Alternate way — same automation, Claude instead of Muse

The exact same flow can be built with Claude instead of Muse: fetch from Drive, generate the video, upload to Drive.

## The best version — just a text question

Give only a text question to Claude or Muse. The references are given once: clone the voice once with ElevenLabs, use the ElevenLabs API, and hand it to Claude or Muse. Every time, the same video is created from just a text question — slide, solution, script, cloned voiceover and sync, all generated — then uploaded to the Google Drive asset folder.

```mermaid
flowchart LR
    A[Text question] --> B[Claude / Muse]
    B --> C[Create slide + solution + script]
    C --> D[ElevenLabs API<br/>cloned voice, once]
    D --> E[Render the video<br/>same locked style]
    E --> F[Upload to the<br/>Drive asset folder]
```

## Status

Today we run the Drive → video → Drive flow. The text-only flow is the next step.

## Tools

Google Drive · faster-whisper · Pillow + Kalam · ffmpeg · ElevenLabs API
