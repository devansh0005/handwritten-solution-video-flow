#!/usr/bin/env python3
"""PW whiteboard explainer v3: distance between A(1,2) and (4,6).
Same question, audio, slide, layout and timings as v2 - but the writing
is REAL: the pen follows the actual strokes of each letter (traced from
the Kalam glyphs' centrelines in strokes.py) instead of a horizontal
clip-reveal. M draws up-down-up-down, H draws stem, stem, crossbar, the
i gets dotted last, + draws as two strokes. Lifts between strokes move
the pen fast with no ink, exactly like a hand moving across the page.
Output: 1920x1080, 30fps, ~71.8s.
Usage: build_video_v3.py stills | full | diff
"""
import math, os, subprocess, sys
sys.path.insert(0, "/home/hatch/workspace/pw-new-video")
from strokes import glyph_strokes, path_length
from PIL import Image, ImageDraw, ImageFont

PROJ = "/home/hatch/workspace/pw-new-video"
SLIDE = f"{PROJ}/inputs/question-slide-1.png"
AUDIO = f"{PROJ}/inputs/Audio.mp3"
OUTDIR = "/home/hatch/workspace/your_files/pw-distance-solution-v3"
KALAM = f"{PROJ}/fonts/Kalam-Light.ttf"

W, H, FPS = 1920, 1080, 30
DUR = 71.8
INK = (35, 35, 35, 255)
NOTE = (90, 107, 138, 255)
RED = (193, 39, 45, 255)
GREEN = (30, 125, 77, 255)

def font(size):
    return ImageFont.truetype(KALAM, size)

# ---------- line definitions (identical to v2) ----------
LINES = [
    dict(name="L1", x=110, y=600, size=60, spec=[
        {"items": [("t", "d = ")]},
        {"items": [("rad", [("t", "[(x"), ("sub", "2"), ("t", " − x"), ("sub", "1"), ("t", ")"), ("sup", "2")], True)]},
        {"items": [("rad", [("t", " + (y"), ("sub", "2"), ("t", " − y"), ("sub", "1"), ("t", ")"), ("sup", "2"), ("t", "]")], False)]},
    ], keys=[(13.5, 0), (16.8, 1), (20.6, 2), (21.4, 2), (24.5, 3)]),
    dict(name="L1b", x=110, y=685, size=38, spec=[
        {"items": [("t", "For 3D, also add:  + (z"), ("sub", "2"), ("t", " − z"), ("sub", "1"), ("t", ")"), ("sup", "2")], "color": NOTE},
    ], keys=[(25.1, 0), (29.5, 1)]),
    dict(name="L2", x=110, y=770, size=60, spec=[
        {"items": [("t", "d = ")]},
        {"items": [("rad", [("t", "[(4 − 1)"), ("sup", "2")], True)]},
        {"items": [("rad", [("t", " + (6 − 2)"), ("sup", "2"), ("t", "]")], False)]},
    ], keys=[(31.0, 0), (33.5, 1), (38.9, 2), (42.4, 2), (44.6, 3)]),
    dict(name="L3", x=110, y=855, size=60, spec=[
        {"items": [("t", "d = ")]},
        {"items": [("rad", [("t", "[3"), ("sup", "2"), ("t", " + 4"), ("sup", "2"), ("t", "]")], True)]},
        {"items": [("t", " = ")]},
        {"items": [("rad", [("t", "[9 + 16]")], True)]},
    ], keys=[(45.1, 0), (47.0, 1), (51.4, 2), (53.2, 3), (56.9, 4)]),
    dict(name="L4", x=110, y=940, size=64, spec=[
        {"items": [("t", "d = ")]},
        {"items": [("rad", [("t", "25")], True)]},
        {"items": [("t", " = "), ("t", "5 units")], "color": RED, "name": "answer"},
    ], keys=[(57.0, 0), (57.6, 1), (59.3, 2), (60.1, 2), (64.2, 3)]),
    dict(name="L5", x=110, y=1025, size=58, spec=[
        {"items": [("t", "Answer:  Option ")]},
        {"items": [("t", "(C)")], "name": "C"},
    ], keys=[(64.8, 0), (66.6, 1), (68.2, 2)]),
]

# ---------- build stroke moves for one segment ----------
def measure_items(items, size):
    w = 0.0
    for it in items:
        if it[0] == "t":
            w += sum(glyph_strokes(ch, KALAM, size)["advance"] for ch in it[1])
        elif it[0] in ("sub", "sup"):
            ss = int(size * 0.55)
            w += sum(glyph_strokes(ch, KALAM, ss)["advance"] for ch in it[1])
        elif it[0] == "rad":
            w += (int(size * 0.30) if it[2] else 0) + measure_items(it[1], size)
    return w

def build_segment_moves(spec, size, x0, baseline):
    """Returns (moves, span_boxes). moves: list of
    {kind: 'ink'|'lift', pts, width, color} in slide coords.
    span_boxes: {name: (x0, x1, baseline, ascent, descent)}."""
    moves = []
    span_boxes = {}
    x = float(x0)
    last_end = [None]

    def add_ink(pts, width, color):
        pts = [(float(px), float(py)) for (px, py) in pts]
        if len(pts) == 0:
            return
        if last_end[0] is not None:
            moves.append({"kind": "lift", "pts": [last_end[0], pts[0]],
                          "width": 0, "color": color})
        moves.append({"kind": "ink", "pts": pts, "width": width,
                      "color": color})
        last_end[0] = pts[-1]

    def add_text(text, sz, anchor_y, color):
        nonlocal x
        for ch in text:
            g = glyph_strokes(ch, KALAM, sz)
            for s in g["strokes"]:
                pts = [(x + px, anchor_y + py) for (px, py) in s]
                add_ink(pts, max(2.0, min(5.0, g["width"])), color)
            x += g["advance"]

    def process(items, color):
        nonlocal x
        f = font(size)
        asc, desc = f.getmetrics()
        for it in items:
            kind = it[0]
            if kind == "t":
                add_text(it[1], size, baseline - asc, color)
            elif kind in ("sub", "sup"):
                ss = int(size * 0.55)
                fs = font(ss)
                a_small, _ = fs.getmetrics()
                ay = (baseline + int(size * 0.20) - a_small if kind == "sub"
                      else baseline - int(size * 0.80))
                add_text(it[1], ss, ay, color)
            elif kind == "rad":
                inner, tick = it[1], it[2]
                iw = measure_items(inner, size)
                tick_w = int(size * 0.30) if tick else 0
                bar_y = baseline - int(size * 0.86)
                w = max(3, size // 22)
                if tick:
                    add_ink([(x + 2, bar_y + int(size * 0.42)),
                             (x + int(size * 0.14), bar_y + int(size * 0.62)),
                             (x + tick_w, bar_y)], w, color)
                add_ink([(x + tick_w, bar_y),
                         (x + tick_w + iw, bar_y)], w, color)
                x += tick_w
                process(inner, color)

    f = font(size)
    asc, desc = f.getmetrics()
    for span in spec:
        x_start = x
        process(span["items"], span.get("color", INK))
        if "name" in span:
            span_boxes[span["name"]] = (x_start, x, baseline, asc, desc)
    return moves, span_boxes, x

def segment_windows(keys):
    """keys: [(time, segments_completed), ...]. Returns {seg_index: (t0, t1)}."""
    wins = {}
    for (t0, c0), (t1, c1) in zip(keys, keys[1:]):
        if c1 == c0 + 1:
            wins[c0] = (t0, t1)
    return wins

def build_timeline(moves, t0, t1):
    """Assign each move a [start, end] inside [t0, t1]. Ink moves run at
    constant pen speed; lifts run 3x faster. Returns list of move dicts
    with start/end added."""
    LIFT_SPEED = 3.0
    ink_len = sum(path_length(m["pts"]) for m in moves if m["kind"] == "ink")
    lift_len = sum(path_length(m["pts"]) for m in moves if m["kind"] == "lift")
    T = max(0.05, t1 - t0)
    v = (ink_len + lift_len / LIFT_SPEED) / T
    v = max(v, 1.0)
    t = t0
    out = []
    for m in moves:
        L = path_length(m["pts"])
        dur = L / v if m["kind"] == "ink" else L / (v * LIFT_SPEED)
        dur = max(dur, 0.001)
        mm = dict(m)
        mm["start"] = t
        mm["end"] = t + dur
        out.append(mm)
        t += dur
    # stretch/shrink the last move so the segment ends exactly at t1
    if out:
        out[-1]["end"] = t1
    return out

# ---------- pre-render ----------
os.makedirs(OUTDIR, exist_ok=True)
qslide = Image.open(SLIDE).convert("RGB").resize((W, H), Image.LANCZOS)

prepared = []  # per line: list of segment timelines
span_info = {}
for ln in LINES:
    wins = segment_windows(ln["keys"])
    segs = []
    x_cursor = float(ln["x"])
    for si, span in enumerate(ln["spec"]):
        # spans lay out left-to-right with a running x cursor
        moves, boxes, x_cursor = build_segment_moves(
            [span], ln["size"], x_cursor, ln["y"])
        span_info.update({f"{ln['name']}:{k}": v for k, v in boxes.items()})
        t0, t1 = wins[si]
        segs.append(build_timeline(moves, t0, t1))
        print(ln["name"], "seg", si, f"[{t0}-{t1}]",
              "moves", len(moves),
              "ink", sum(1 for m in moves if m["kind"] == "ink"),
              flush=True)
    prepared.append(segs)

ty_font = font(48)
ty_img = Image.new("RGBA", (380, 80), (0, 0, 0, 0))
ImageDraw.Draw(ty_img).text((10, 10), "Thank you!", font=ty_font, fill=(90, 107, 138, 255))

L5 = next(l for l in LINES if l["name"] == "L5")
C_BOX = span_info["L5:C"]  # (x0, x1, baseline, ascent, descent)

def point_along(pts, frac):
    """Point at arc-length fraction frac along polyline pts."""
    if len(pts) == 1 or frac <= 0:
        return pts[0]
    if frac >= 1:
        return pts[-1]
    total = path_length(pts)
    target = frac * total
    acc = 0.0
    for a, b in zip(pts, pts[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if acc + L >= target:
            f = 0.0 if L == 0 else (target - acc) / L
            return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)
        acc += L
    return pts[-1]

def draw_move(draw, move, upto_frac=None):
    pts = move["pts"]
    if len(pts) == 1:
        r = max(2.0, move["width"] / 2)
        draw.ellipse([pts[0][0] - r, pts[0][1] - r,
                      pts[0][0] + r, pts[0][1] + r], fill=move["color"])
        return
    if upto_frac is not None:
        if upto_frac <= 0:
            return
        if upto_frac < 1:
            total = path_length(pts)
            target = upto_frac * total
            acc = 0.0
            shown = [pts[0]]
            for a, b in zip(pts, pts[1:]):
                L = math.hypot(b[0] - a[0], b[1] - a[1])
                if acc + L >= target:
                    f = 0.0 if L == 0 else (target - acc) / L
                    shown.append((a[0] + (b[0] - a[0]) * f,
                                  a[1] + (b[1] - a[1]) * f))
                    break
                shown.append(b)
                acc += L
            pts = shown
            if len(pts) < 2:
                return
    draw.line(pts, fill=move["color"], width=max(2, int(round(move["width"]))),
              joint="curve")

def compose(t):
    frame = qslide.copy()
    draw = ImageDraw.Draw(frame, "RGBA")
    pen = None
    for segs in prepared:
        for tl in segs:
            if not tl:
                continue
            t0, t1 = tl[0]["start"], tl[-1]["end"]
            if t < t0:
                continue
            if t >= t1:
                for m in tl:
                    if m["kind"] == "ink":
                        draw_move(draw, m)
                continue
            for m in tl:
                if t >= m["end"]:
                    if m["kind"] == "ink":
                        draw_move(draw, m)
                    continue
                if t >= m["start"]:
                    frac = (t - m["start"]) / max(0.001, m["end"] - m["start"])
                    if m["kind"] == "ink":
                        draw_move(draw, m, upto_frac=frac)
                    pen = (point_along(m["pts"], frac), m["color"])
                break
    # circle around (C) + check
    cx0, cx1, base_y, asc5, desc5 = C_BOX
    if t > 68.2:
        pad = 22
        box = [cx0 - pad, base_y - asc5 - 10, cx1 + pad, base_y + desc5 + 10]
        sweep = min(1.0, max(0.0, (t - 68.2) / 0.7)) * 360
        if sweep > 0:
            draw.arc(box, start=-90, end=-90 + sweep, fill=RED, width=5)
        if t >= 68.9:
            chk = min(1.0, (t - 68.9) / 0.4)
            x0 = box[2] + 16
            y0 = base_y - 26
            pts = [(x0, y0 + 7), (x0 + 14, y0 + 23), (x0 + 38, y0 - 10)]
            if chk < 1.0:
                segs = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])]
                dd = chk * sum(segs)
                cur = pts[0]
                for (a, b), L in zip(zip(pts, pts[1:]), segs):
                    if dd <= 0:
                        break
                    step = min(L, dd)
                    nx = a[0] + (b[0] - a[0]) * step / L
                    ny = a[1] + (b[1] - a[1]) * step / L
                    draw.line([cur, (nx, ny)], fill=GREEN, width=6)
                    cur = (nx, ny)
                    dd -= step
            else:
                draw.line(pts, fill=GREEN, width=6, joint="curve")
    if t > 69.4:
        a = min(1.0, (t - 69.4) / 0.8)
        ty = ty_img.copy()
        alpha = ty.split()[3].point(lambda p: int(p * a))
        ty.putalpha(alpha)
        frame.paste(ty, (1450, 960), ty)
    if pen is not None:
        (px, py), col = pen
        r = 8
        draw.ellipse([px - r, py - r, px + r, py + r], fill=col)
        draw.ellipse([px - 3, py - 3, px + 3, py + 3], fill=(255, 255, 255, 255))
    return frame

mode = sys.argv[1] if len(sys.argv) > 1 else "stills"
if mode == "stills":
    times = [2.0, 17.0, 18.5, 27.0, 40.0, 55.0, 62.0, 67.0, 70.5]
    thumbs = []
    for t in times:
        fr = compose(t)
        fr.thumbnail((640, 360))
        thumbs.append((t, fr))
    cols = 3
    rows = (len(thumbs) + cols - 1) // cols
    sheet = Image.new("RGB", (640 * cols + 40, 360 * rows + 50), (255, 255, 255))
    d = ImageDraw.Draw(sheet)
    for i, (t, th) in enumerate(thumbs):
        x = (i % cols) * 650 + 5
        y = (i // cols) * 365 + 5
        sheet.paste(th, (x, y))
        d.text((x + 4, y + 2), f"t={t}s", fill=(200, 0, 0))
    sheet.save(f"{PROJ}/qa_sheet_v3.jpg", quality=88)
    print("saved", f"{PROJ}/qa_sheet_v3.jpg")
    # final frame for diff vs v2
    compose(70.5).save(f"{PROJ}/final_frame_v3.png")
    print("saved final_frame_v3.png")
elif mode == "diff":
    import numpy as np
    a = np.array(Image.open(f"{PROJ}/final_frame_v3.png").convert("L"), dtype=float)
    b = np.array(Image.open(f"{PROJ}/check2_t705.png").convert("L"), dtype=float)
    # check2 is a crop (0,380)-(1100,1080); compare that region
    aa = a[380:1080, 0:1100]
    print("mean abs diff vs v2 final frame:", float(np.mean(np.abs(aa - b))))
    print("pct pixels differing by >30:", float(np.mean(np.abs(aa - b) > 30) * 100))
elif mode == "full":
    n_frames = int(DUR * FPS)
    cmd = ["ffmpeg", "-y", "-v", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "pipe:0",
           "-i", AUDIO,
           "-filter:a", "loudnorm=I=-16:TP=-1.5:LRA=11",
           "-map", "0:v", "-map", "1:a",
           "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k",
           "-movflags", "+faststart", "-shortest",
           f"{OUTDIR}/distance-between-points-solution-v3.mp4"]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for i in range(n_frames):
            t = i / FPS
            frame = compose(t)
            proc.stdin.write(frame.tobytes())
            if i % 300 == 0:
                print(f"frame {i}/{n_frames} t={t:.1f}s", flush=True)
    finally:
        proc.stdin.close()
        proc.wait()
    print("ffmpeg exit", proc.returncode)
    print("done", f"{OUTDIR}/distance-between-points-solution-v3.mp4")
