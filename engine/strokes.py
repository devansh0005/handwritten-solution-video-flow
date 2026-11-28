"""Stroke engine: turn Kalam outline glyphs into human-like pen strokes.

Why: a horizontal clip-reveal looks like a sliding pointer. Real writing
moves the pen along each letter's strokes (M = up, down, up, down).
Method: render each glyph big, thin it to its centreline skeleton
(Zhang-Suen, numpy only), trace the skeleton into strokes with a
direction-aware walk, order the strokes the way a hand would write them,
and animate a round pen along them. The glyphs themselves stay exactly
Kalam, so the look of the finished writing is unchanged - only the
motion is real.
"""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont


# ---------------------------------------------------------------- thinning
def zhang_suen(binary):
    """binary: 2D uint8 0/1. Returns skeleton uint8 0/1."""
    P = binary.copy()
    changing = True
    while changing:
        changing = False
        for step in (1, 2):
            P2 = np.roll(P, 1, axis=0)   # N
            P3 = np.roll(np.roll(P, 1, axis=0), -1, axis=1)  # NE
            P4 = np.roll(P, -1, axis=1)  # E
            P5 = np.roll(np.roll(P, -1, axis=0), -1, axis=1)  # SE
            P6 = np.roll(P, -1, axis=0)  # S
            P7 = np.roll(np.roll(P, -1, axis=0), 1, axis=1)   # SW
            P8 = np.roll(P, 1, axis=1)   # W
            P9 = np.roll(np.roll(P, 1, axis=0), 1, axis=1)    # NW
            # zero the wrapped borders (rolls wrap around)
            for a in (P2, P3, P4, P5, P6, P7, P8, P9):
                a[0, :] = 0; a[-1, :] = 0; a[:, 0] = 0; a[:, -1] = 0
            B = P2 + P3 + P4 + P5 + P6 + P7 + P8 + P9
            # A: 0->1 transitions in P2,P3,...,P9,P2
            seq = [P2, P3, P4, P5, P6, P7, P8, P9, P2]
            A = np.zeros_like(P)
            for i in range(8):
                A += ((seq[i] == 0) & (seq[i + 1] == 1)).astype(np.uint8)
            if step == 1:
                cond = (P2 * P4 * P6 == 0) & (P4 * P6 * P8 == 0)
            else:
                cond = (P2 * P4 * P8 == 0) & (P2 * P6 * P8 == 0)
            deletable = (P == 1) & (B >= 2) & (B <= 6) & (A == 1) & cond
            deletable[0, :] = False; deletable[-1, :] = False
            deletable[:, 0] = False; deletable[:, -1] = False
            if np.any(deletable):
                P[deletable] = 0
                changing = True
    return P


# ---------------------------------------------------------------- tracing
_NB8 = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]

def prune_skeleton(skel, min_len):
    """Remove short spur branches (thinning artifacts from wobbly glyph
    edges). A spur is a chain from an endpoint to a junction; if it is
    shorter than min_len pixels, delete it. Repeat until stable."""
    skel = skel.copy()
    while True:
        pts = set(map(tuple, np.argwhere(skel)))
        if not pts:
            return skel

        def nbrs(p):
            y, x = p
            return [(y + dy, x + dx) for dy, dx in _NB8
                    if (y + dy, x + dx) in pts]

        removed = False
        for p in sorted(pts):
            if skel[p] == 0:
                continue
            if len(nbrs(p)) != 1:
                continue
            # walk the branch from endpoint p
            branch = [p]
            prev, cur = None, p
            while True:
                ns = [q for q in nbrs(cur) if q != prev]
                if len(ns) != 1:
                    break
                prev, cur = cur, ns[0]
                branch.append(cur)
                if len(nbrs(cur)) != 2:
                    break
            # branch ends at a junction (deg>=3) or another endpoint
            if len(branch) - 1 < min_len and len(nbrs(branch[-1])) >= 3:
                for (y, x) in branch[:-1]:
                    skel[y, x] = 0
                    pts.discard((y, x))
                removed = True
        if not removed:
            return skel


def trace_skeleton(skel):
    """skel: 2D bool array. Returns list of strokes; each stroke is a list
    of (x, y) pixel coords in skeleton-image space.

    Direction-aware walk (not node splitting): pixel skeletons of diagonal
    strokes are staircases, so nearly every pixel looks like a junction
    (degree 3) to a naive tracer and the letter shatters into hundreds of
    fragments. Instead, start at an endpoint and keep walking in the
    straightest available direction. At a real junction (H crossbar, +,
    the bowl of 'd') the walker takes one branch; the other branches stay
    unvisited and become their own strokes later - which is exactly how a
    hand writes them (H = left stem, right stem, crossbar)."""
    pts = set(map(tuple, np.argwhere(skel)))  # (y, x)

    def nbrs(p):
        y, x = p
        return [(y + dy, x + dx) for dy, dx in _NB8 if (y + dy, x + dx) in pts]

    deg = {p: len(nbrs(p)) for p in pts}
    unvisited = set(pts)
    strokes = []
    while unvisited:
        starts = sorted(p for p in unvisited if deg[p] == 1)
        start = starts[0] if starts else sorted(unvisited)[0]
        stroke = [start]
        unvisited.discard(start)
        cur = start
        direction = None
        while True:
            cands = [q for q in nbrs(cur) if q in unvisited]
            if not cands:
                break
            if direction is None:
                nxt = sorted(cands)[0]
            else:
                def score(q):
                    vy, vx = q[0] - cur[0], q[1] - cur[1]
                    L = math.hypot(vy, vx)
                    return (vy * direction[0] + vx * direction[1]) / L
                nxt = max(cands, key=score)
            step = (nxt[0] - cur[0], nxt[1] - cur[1])
            # A diagonal step cuts the corner of a staircase: the pen
            # passes through the corner pixel, so consume it into this
            # stroke instead of stranding it as a 1-pixel fragment.
            if step[0] != 0 and step[1] != 0:
                corners = [(cur[0] + step[0], cur[1]),
                           (cur[0], cur[1] + step[1])]
                for c in corners:
                    if c in unvisited and c in pts:
                        stroke.append(c)
                        unvisited.discard(c)
                        cur = c
                        break
            L = math.hypot(nxt[0] - cur[0], nxt[1] - cur[1])
            direction = ((nxt[0] - cur[0]) / L, (nxt[1] - cur[1]) / L)
            stroke.append(nxt)
            unvisited.discard(nxt)
            cur = nxt
        strokes.append(stroke)
    # to (x, y) coords
    return [[(x, y) for (y, x) in s] for s in strokes]


def path_length(pts):
    return sum(math.hypot(b[0] - a[0], b[1] - a[1])
               for a, b in zip(pts, pts[1:]))


def merge_strokes(strokes, thresh):
    """Join strokes whose ends touch (within thresh px): the walker stops
    when it takes a wrong turn at a junction, so one real pen stroke often
    comes out as two pieces sharing a split point. Joining them restores
    the single human stroke (M becomes one stroke again). Strokes that
    merely cross (x, +) don't touch end-to-end, so they stay separate."""
    strokes = [list(s) for s in strokes if len(s) >= 2]
    changed = True
    while changed:
        changed = False
        for i in range(len(strokes)):
            for j in range(len(strokes)):
                if i == j:
                    continue
                a, b = strokes[i], strokes[j]
                combos = [(a[-1], b[0], False, False),
                          (a[-1], b[-1], False, True),
                          (a[0], b[0], True, False),
                          (a[0], b[-1], True, True)]
                for pa, pb, rev_a, rev_b in combos:
                    if math.hypot(pa[0] - pb[0], pa[1] - pb[1]) < thresh:
                        aa = a[::-1] if rev_a else a
                        bb = b[::-1] if rev_b else b
                        merged = aa + bb[1:] if aa[-1] == bb[0] else aa + bb
                        strokes[i] = merged
                        del strokes[j]
                        changed = True
                        break
                if changed:
                    break
            if changed:
                break
    return strokes


def order_paths(paths, dot_len=6.0):
    """Greedy human-like order: start at the topmost-leftmost stroke end,
    then always continue from the nearest unvisited stroke end. Tiny dot
    strokes (i, :, !) go last, the way a hand dots them last."""
    rem = []
    for p in paths:
        q = [(float(x), float(y)) for (x, y) in p]
        q = [q[0]] + [b for a, b in zip(q, q[1:]) if b != a]
        if q:
            rem.append(q)
    if not rem:
        return []
    dots = [p for p in rem if path_length(p) < dot_len]
    main = [p for p in rem if path_length(p) >= dot_len]

    def run(pool):
        if not pool:
            return []
        def start_key(p):
            return min((p[0][1], p[0][0]), (p[-1][1], p[-1][0]))
        pool = sorted(pool, key=start_key)
        ordered = [pool.pop(0)]
        cur_end = ordered[0][-1]
        while pool:
            best, bestd, bestrev = None, None, False
            for i, p in enumerate(pool):
                for rev in (False, True):
                    ep = p[-1] if not rev else p[0]
                    d = (ep[0] - cur_end[0]) ** 2 + (ep[1] - cur_end[1]) ** 2
                    if bestd is None or d < bestd:
                        bestd, best, bestrev = d, i, rev
            p = pool.pop(best)
            if bestrev:
                p = p[::-1]
            ordered.append(p)
            cur_end = p[-1]
        return ordered

    return run(main) + run(dots)


def smooth_path(pts, passes=2):
    if len(pts) < 5:
        return pts
    arr = np.array(pts, dtype=float)
    for _ in range(passes):
        sm = arr.copy()
        sm[1:-1] = (arr[:-2] + arr[1:-1] * 2 + arr[2:]) / 4.0
        arr = sm
    return [tuple(p) for p in arr]


# ---------------------------------------------------------------- glyphs
_glyph_cache = {}

def glyph_strokes(char, font_path, size, scale=4):
    """Strokes for one glyph, in anchor-relative coords at target `size`.
    Anchor = PIL 'la' origin (ascender top). Returns dict with:
    strokes: list of point-lists, advance, width (avg pen width), ascent."""
    key = (char, font_path, size)
    if key in _glyph_cache:
        return _glyph_cache[key]
    f = ImageFont.truetype(font_path, int(round(size * scale)))
    adv = f.getlength(char) / scale
    asc, desc = f.getmetrics()
    asc, desc = asc / scale, desc / scale
    if char == " ":
        out = {"strokes": [], "advance": adv, "width": 3.0, "ascent": asc}
        _glyph_cache[key] = out
        return out
    W = int(f.getlength(char)) + 40
    H = int((asc + desc) * scale) + 40
    img = Image.new("L", (W, H), 0)
    ImageDraw.Draw(img).text((20, 20), char, font=f, fill=255)
    bbox = img.getbbox()
    if bbox is None:
        out = {"strokes": [], "advance": adv, "width": 3.0, "ascent": asc}
        _glyph_cache[key] = out
        return out
    crop = np.array(img.crop(bbox))
    arr = (crop > 128).astype(np.uint8)
    skel = prune_skeleton(zhang_suen(arr), 12)
    ink_area = float(arr.sum())
    skel_len = float(skel.sum())
    width = ink_area / max(1.0, skel_len) / scale
    paths = trace_skeleton(skel.astype(bool))
    l, t, _, _ = bbox
    strokes = []
    # NB: paths here are still in 4x skeleton coords, so thresholds scale up
    for p in merge_strokes(order_paths(paths, dot_len=0.12 * size * scale),
                           thresh=0.04 * size * scale):
        pts = [((l + x - 20) / scale, (t + y - 20) / scale) for (x, y) in p]
        strokes.append(smooth_path(pts))
    # drop invisible specks (thinning dust <= ~2px); a real dot
    # (i, :, !) is several px long and survives
    strokes = [s for s in strokes if path_length(s) >= 0.04 * size]
    out = {"strokes": strokes, "advance": adv, "width": float(width),
           "ascent": asc}
    _glyph_cache[key] = out
    return out


# ---------------------------------------------------------------- test
if __name__ == "__main__":
    KALAM = "/home/hatch/workspace/pw-new-video/fonts/Kalam-Light.ttf"
    chars = "MHdx29=+iC()[]y5"
    print(f"{'ch':>2} {'strokes':>7} {'width':>5} {'len':>6}")
    for ch in chars:
        g = glyph_strokes(ch, KALAM, 60)
        total = sum(path_length(s) for s in g["strokes"])
        print(f"{ch:>2} {len(g['strokes']):>7} {g['width']:>5.2f} {total:>6.1f}")

    # Row 1: PIL reference. Row 2: stroke order in colours. Row 3: ink render.
    size = 60
    f = ImageFont.truetype(KALAM, size)
    lab = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf", 26)
    asc, _ = f.getmetrics()
    W = 1500
    H = 3 * 160 + 20
    sheet = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(sheet)
    rows = [(10, "PIL reference"), (170, "stroke order (colours)"),
            (330, "stroke render (ink)")]
    for y0, txt in rows:
        d.text((20, y0), txt, font=lab, fill=(150, 150, 150))
    d.text((20, 40), chars, font=f, fill=(35, 35, 35))
    colors = [(200, 40, 40), (40, 120, 40), (40, 40, 200), (200, 140, 0),
              (140, 0, 140), (0, 150, 150)]

    def draw_strokes(x0, base_y, ink):
        x = x0
        for ch in chars:
            g = glyph_strokes(ch, KALAM, size)
            for si, s in enumerate(g["strokes"]):
                pts = [(x + px, base_y - g["ascent"] + py) for (px, py) in s]
                col = (35, 35, 35) if ink else colors[si % len(colors)]
                if len(pts) == 1:
                    r = max(2, g["width"] / 2)
                    d.ellipse([pts[0][0] - r, pts[0][1] - r,
                               pts[0][0] + r, pts[0][1] + r], fill=col)
                elif len(pts) >= 2:
                    d.line(pts, fill=col, width=max(2, int(round(g["width"]))),
                           joint="curve")
            x += g["advance"]

    draw_strokes(20, 200 + asc, ink=False)
    draw_strokes(20, 360 + asc, ink=True)
    sheet.save("/home/hatch/workspace/pw-new-video/stroke_test.png")
    print("saved stroke_test.png")
