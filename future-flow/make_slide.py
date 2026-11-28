#!/usr/bin/env python3
"""Build the PW-look question slide for the quadratic-roots video.
Reuses the algebra project's proven layout: white bg, faded PW watermark
centred, real PW logo top-right, question + options in Noto Sans.
"""
import shutil, os
from PIL import Image, ImageDraw, ImageFont

PROJ = "/home/hatch/workspace/pw-quadratic-roots"
ALG = "/home/hatch/workspace/video-production/projects/pw-algebra-identity"
NOTO = "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"

W, H = 1920, 1080
QTEXT = (26, 26, 26, 255)
WHITE = (255, 255, 255, 255)

for f in ("pw_logo.png", "pw_watermark.png"):
    shutil.copy(f"{ALG}/{f}", f"{PROJ}/{f}")

qslide = Image.new("RGB", (W, H), WHITE[:3])
wm = Image.open(f"{PROJ}/pw_watermark.png")
# Devansh 28 Nov: watermark must be clearly visible. The extracted
# watermark is very faint (alpha max 66/255, mean 27), so boost its
# alpha x3 (max ~198) before pasting. Re-check visually if still faint.
_wm_alpha = wm.split()[3].point(lambda p: min(255, int(p * 3.0)))
wm.putalpha(_wm_alpha)
qslide.paste(wm, ((W - wm.width) // 2, (H - wm.height) // 2 - 40), wm)
logo = Image.open(f"{PROJ}/pw_logo.png")
print("logo size:", logo.size)
qslide.paste(logo, (W - logo.width, 0))
qd = ImageDraw.Draw(qslide)
q_font = ImageFont.truetype(NOTO, 58)
opt_font = ImageFont.truetype(NOTO, 54)
q_text = "Find the roots of the quadratic equation 2x\u00b2 + x - 6 = 0."
print("question width:", q_font.getlength(q_text), "ends at x:", 90 + q_font.getlength(q_text))
qd.text((90, 80), q_text, font=q_font, fill=QTEXT)
opts = ["(A) 3/2 and -2", "(B) -3/2 and 2", "(C) 3/2 and 2", "(D) -3/2 and -2"]
for i, opt in enumerate(opts):
    print(f"option {i} width:", opt_font.getlength(opt))
    qd.text((90, 215 + i * 60), opt, font=opt_font, fill=QTEXT)

qslide.save(f"{PROJ}/question-slide.png")
print("saved", f"{PROJ}/question-slide.png")
