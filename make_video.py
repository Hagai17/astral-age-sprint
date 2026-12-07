#!/usr/bin/env python3
"""ASTRAL AGE - One Minute of Star Magic.
Original procedural pilot for an 80s New Age space-magic fantasy series.
Every visual is drawn in code (PIL + numpy) and every sound is synthesised
in code (numpy) - no borrowed art, music, logos or characters.
Output: video.mp4 (720x1280, 40 s, H.264 + AAC) via ffmpeg.
Deterministic: fixed seed.
"""
import math, os, random, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

W, H = 1080, 1920          # master canvas, downscaled to 720x1280
OW, OH = 720, 1280
FPS, SHOT_S, N_SHOTS = 24, 5, 8
DUR = SHOT_S * N_SHOTS     # 40 s
rng = random.Random(1987)
HERE = os.path.dirname(os.path.abspath(__file__))

INDIGO = (16, 10, 54); DEEP = (6, 4, 30); MAGENTA = (255, 43, 214)
CYAN = (64, 224, 255); GOLD = (255, 196, 64); VIOLET = (124, 58, 237)
PINK = (255, 110, 199); WHITE = (255, 250, 240)

def font(size, bold=True):
    p = "/usr/share/fonts/truetype/dejavu/DejaVuSerif%s.ttf" % ("-Bold" if bold else "")
    return ImageFont.truetype(p, size)

# ---------- colour / gradient helpers ----------
def lerp(a, b, t): return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def vgrad(stops):
    """stops: [(pos0..1, colour), ...] -> HxWx3 uint8 array"""
    ys = np.linspace(0, 1, H)
    out = np.zeros((H, 3))
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        m = (ys >= p0) & (ys <= p1)
        t = (ys[m] - p0) / max(p1 - p0, 1e-6)
        for i in range(3):
            out[m, i] = c0[i] + (c1[i] - c0[i]) * t
    out[ys < stops[0][0]] = stops[0][1]; out[ys > stops[-1][0]] = stops[-1][1]
    return np.repeat(out[:, None, :], W, axis=1).astype(np.uint8)

def nebula(stops, blobs):
    """Gradient sky + soft airbrushed nebula clouds + stars."""
    img = Image.fromarray(vgrad(stops), "RGB")
    glow = Image.new("RGB", (W, H), (0, 0, 0)); gd = ImageDraw.Draw(glow)
    for (x, y, r, col) in blobs:
        gd.ellipse([x - r, y - r * 0.62, x + r, y + r * 0.62], fill=col)
    glow = glow.filter(ImageFilter.GaussianBlur(150))
    img = ImageChops.screen(img, glow)
    d = ImageDraw.Draw(img, "RGBA")
    for _ in range(700):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        r = rng.choice([1, 1, 1, 2, 2, 3]); a = rng.randint(90, 255)
        col = rng.choice([WHITE, CYAN, PINK, GOLD])
        d.ellipse([x - r, y - r, x + r, y + r], fill=col + (a,))
        if r == 3:  # sparkle cross on the brightest stars
            d.line([x - 11, y, x + 11, y], fill=col + (110,), width=2)
            d.line([x, y - 11, x, y + 11], fill=col + (110,), width=2)
    return img

def glow_disc(img, cx, cy, r, col, blur=90, alpha=255):
    layer = Image.new("RGB", (W, H), (0, 0, 0)); d = ImageDraw.Draw(layer)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=tuple(int(c * alpha / 255) for c in col))
    img.paste(ImageChops.screen(img, layer.filter(ImageFilter.GaussianBlur(blur))), (0, 0))
    return img

def sigil(d, cx, cy, R, col=GOLD, col2=CYAN, width=7, runes=24):
    """Glowing magic circle: rings, tick marks, rune diamonds, inner star."""
    for rr, c, wd in [(R, col, width), (R * 0.92, col2, 3), (R * 0.68, col, 4), (R * 0.34, col2, 3)]:
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=c + (235,), width=wd)
    for i in range(runes):
        a = 2 * math.pi * i / runes
        x1, y1 = cx + R * 0.92 * math.cos(a), cy + R * 0.92 * math.sin(a)
        x2, y2 = cx + R * 0.80 * math.cos(a), cy + R * 0.80 * math.sin(a)
        d.line([x1, y1, x2, y2], fill=col + (230,), width=5)
        mx, my = cx + R * 0.74 * math.cos(a + 0.13), cy + R * 0.74 * math.sin(a + 0.13)
        s = R * 0.022
        d.polygon([(mx, my - s), (mx + s, my), (mx, my + s), (mx - s, my)], fill=col2 + (240,))
    pts = []
    for i in range(6):  # hexagram
        a = -math.pi / 2 + i * math.pi / 3
        pts.append((cx + R * 0.64 * math.cos(a), cy + R * 0.64 * math.sin(a)))
    for tri in [(0, 2, 4), (1, 3, 5)]:
        d.line([pts[i] for i in tri] + [pts[tri[0]]], fill=col + (200,), width=4, joint="curve")

def traveller(img, cx, feet_y, s, rim=CYAN, scarf=MAGENTA, staff_side=1):
    """Hooded traveller silhouette (back view) with staff + glowing crystal.
    s = height in px. Rim light drawn as offset copies."""
    def shape(dx, dy):
        # cloak: hood top at feet_y-s, flaring to a wide hem
        pts = []
        for t in np.linspace(0, 1, 26):          # left edge, hood -> hem
            y = feet_y - s + t * s
            half = s * (0.085 + 0.20 * t ** 1.7 + (0.055 if 0.16 < t < 0.30 else 0)) * (1 + 0.07 * math.sin(t * 9))
            pts.append((cx - half + dx, y + dy))
        for t in np.linspace(1, 0, 26):          # right edge back up
            y = feet_y - s + t * s
            half = s * (0.085 + 0.20 * t ** 1.7 + (0.055 if 0.16 < t < 0.30 else 0)) * (1 + 0.07 * math.sin(t * 9 + 1.3))
            pts.append((cx + half + dx, y + dy))
        return pts
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    # flowing scarf behind
    sx, sy = cx, feet_y - s * 0.86
    scarf_pts = [(sx, sy)]
    for i in range(1, 9):
        t = i / 8
        scarf_pts.append((sx - staff_side * s * 0.62 * t, sy + s * 0.10 * math.sin(t * 5) + s * 0.16 * t))
    for i in range(8, 0, -1):
        t = i / 8
        scarf_pts.append((sx - staff_side * s * 0.62 * t, sy + s * 0.10 * math.sin(t * 5) + s * 0.16 * t + s * 0.07))
    d.polygon(scarf_pts, fill=scarf + (235,))
    # staff
    tx = cx + staff_side * s * 0.34
    d.line([tx, feet_y - s * 1.06, tx + staff_side * s * 0.05, feet_y], fill=(30, 18, 46, 255), width=max(5, int(s * 0.022)))
    # rim-light copies then dark body
    d.polygon(shape(-s * 0.016, 0), fill=rim + (255,))
    d.polygon(shape(s * 0.016, 0), fill=MAGENTA + (255,))
    d.polygon(shape(0, 0), fill=(10, 6, 34, 255))
    # hood shadow + two faint eyes glinting under the hood rim (3/4 back view)
    hy = feet_y - s * 0.93
    d.ellipse([cx - s * 0.105, hy - s * 0.10, cx + s * 0.105, hy + s * 0.13], fill=(4, 2, 18, 255))
    d.arc([cx - s * 0.115, hy - s * 0.11, cx + s * 0.115, hy + s * 0.14], 200, 340, fill=rim + (255,), width=max(3, int(s * 0.012)))
    # pointed hood peak leaning back + small gold clasp at the chest
    d.polygon([(cx - s * 0.09, feet_y - s * 0.97), (cx + s * 0.02, feet_y - s * 1.10), (cx + s * 0.10, feet_y - s * 0.95)], fill=(10, 6, 34, 255))
    d.line([(cx - s * 0.09, feet_y - s * 0.97), (cx + s * 0.02, feet_y - s * 1.10)], fill=rim + (255,), width=max(3, int(s * 0.010)))
    d.polygon([(cx, feet_y - s * 0.76), (cx + s * 0.028, feet_y - s * 0.72), (cx, feet_y - s * 0.68), (cx - s * 0.028, feet_y - s * 0.72)], fill=GOLD + (255,))
    d.line([cx - s * 0.20, feet_y - s * 0.52, cx + s * 0.20, feet_y - s * 0.52], fill=GOLD + (200,), width=max(3, int(s * 0.014)))
    img.paste(Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB"), (0, 0))
    # staff crystal glow on top
    glow_disc(img, tx, feet_y - s * 1.10, s * 0.10, CYAN, blur=45)
    d2 = ImageDraw.Draw(img, "RGBA"); cxx, cyy, cs = tx, feet_y - s * 1.10, s * 0.055
    d2.polygon([(cxx, cyy - cs * 1.7), (cxx + cs, cyy), (cxx, cyy + cs * 1.7), (cxx - cs, cyy)], fill=(220, 252, 255, 255))
    return img

def crystal(d, cx, base_y, h, wdt, col_a, col_b):
    tip = (cx, base_y - h)
    d.polygon([tip, (cx + wdt, base_y), (cx, base_y)], fill=col_a + (255,))
    d.polygon([tip, (cx, base_y), (cx - wdt, base_y)], fill=col_b + (255,))
    d.line([tip, (cx, base_y)], fill=WHITE + (220,), width=3)

def chrome_pyramid(img, cx, base_y, half_w, h):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    apex = (cx, base_y - h)
    # left face: indigo->cyan bands; right face: magenta->gold bands (airbrush chrome)
    for i in range(28):
        t0, t1 = i / 28, (i + 1) / 28
        y0, y1 = base_y - h * t0, base_y - h * t1
        xl0, xl1 = cx - half_w * (1 - t0), cx - half_w * (1 - t1)
        xr0, xr1 = cx + half_w * (1 - t0), cx + half_w * (1 - t1)
        d.polygon([(xl0, y0), (cx, y0), (cx, y1), (xl1, y1)], fill=lerp((24, 16, 90), CYAN, t0 ** 1.4) + (255,))
        d.polygon([(cx, y0), (xr0, y0), (xr1, y1), (cx, y1)], fill=lerp((90, 10, 80), GOLD, t0 ** 1.6) + (255,))
    d.line([apex, (cx - half_w, base_y)], fill=CYAN + (255,), width=5)
    d.line([apex, (cx + half_w, base_y)], fill=GOLD + (255,), width=5)
    d.line([apex, (cx, base_y)], fill=WHITE + (200,), width=3)
    img.paste(Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB"), (0, 0))
    return img

def grid_floor(img, horizon, col=MAGENTA):
    d = ImageDraw.Draw(img, "RGBA")
    for i in range(13):  # perspective rays
        x_bot = W / 2 + (i - 6) * W * 0.34
        d.line([W / 2 + (i - 6) * 26, horizon, x_bot, H], fill=col + (170,), width=3)
    y, gap = horizon, 14
    while y < H:
        d.line([0, y, W, y], fill=col + (170,), width=3)
        gap *= 1.42; y += gap
    return img

def spaced_text(d, cx, y, text, fnt, fill, spacing=18, stroke=0):
    widths = [d.textlength(ch, font=fnt) for ch in text]
    total = sum(widths) + spacing * (len(text) - 1)
    x = cx - total / 2
    for ch, wd in zip(text, widths):
        d.text((x, y), ch, font=fnt, fill=fill, stroke_width=stroke, stroke_fill=(10, 4, 40))
        x += wd + spacing
    return total

def title(img, y, main="ASTRAL AGE", sub="ONE MINUTE OF STAR MAGIC"):
    glow_disc(img, W // 2, y + 90, 330, VIOLET, blur=130, alpha=170)
    d = ImageDraw.Draw(img, "RGBA")
    spaced_text(d, W // 2, y, main, font(96), GOLD + (255,), spacing=12, stroke=2)
    d.line([W // 2 - 300, y + 150, W // 2 + 300, y + 150], fill=CYAN + (255,), width=4)
    d.polygon([(W // 2, y + 134), (W // 2 + 16, y + 150), (W // 2, y + 166), (W // 2 - 16, y + 150)], fill=MAGENTA + (255,))
    spaced_text(d, W // 2, y + 178, sub, font(38), WHITE + (255,), spacing=10)
    return img

def ridge(img, base_y, amp, col, seed):
    r = random.Random(seed); d = ImageDraw.Draw(img, "RGBA"); pts = [(0, H)]
    x = 0
    while x <= W:
        pts.append((x, base_y + r.uniform(-amp, amp))); x += r.uniform(70, 170)
    pts.append((W, H)); d.polygon(pts, fill=col + (255,))
    return img

# ---------- the eight shots ----------
def shot1():
    img = nebula([(0, DEEP), (0.45, INDIGO), (0.78, (58, 12, 96)), (1, (24, 6, 52))],
                 [(300, 520, 420, (70, 20, 130)), (800, 900, 380, (120, 16, 110)), (540, 760, 300, (10, 70, 110))])
    glow_disc(img, 540, 800, 430, VIOLET, blur=150, alpha=200)
    d = ImageDraw.Draw(img, "RGBA"); sigil(d, 540, 800, 400)
    glow_disc(img, 540, 800, 130, GOLD, blur=80, alpha=220)
    img = ridge(img, 1560, 60, (12, 6, 40), 11)
    img = traveller(img, 540, 1720, 560)
    return title(img, 150)

def shot2():
    img = nebula([(0, (8, 4, 38)), (0.5, (30, 10, 80)), (0.72, (96, 20, 110)), (1, (20, 6, 48))],
                 [(200, 420, 360, (16, 80, 120)), (880, 620, 340, (130, 20, 90))])
    glow_disc(img, 540, 700, 300, PINK, blur=140, alpha=190)
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([540 - 215, 700 - 215, 540 + 215, 700 + 215], fill=(255, 150, 90, 255))  # low sun
    for i in range(6):  # 80s slit bands across the sun, clipped to the disc
        y = 700 + 40 + i * 34
        hw = math.sqrt(max(215 ** 2 - (y - 700) ** 2, 0))
        d.rectangle([540 - hw, y, 540 + hw, y + 7 + i * 3], fill=(40, 10, 70, 255))
    img = grid_floor(img, 1280)
    img = chrome_pyramid(img, 540, 1300, 430, 640)
    d = ImageDraw.Draw(img, "RGBA")
    crystal(d, 150, 1420, 300, 62, CYAN, (30, 90, 170)); crystal(d, 930, 1440, 360, 70, PINK, (120, 30, 140))
    crystal(d, 250, 1500, 190, 44, GOLD, (150, 90, 20)); crystal(d, 840, 1520, 170, 40, CYAN, (30, 90, 170))
    glow_disc(img, 540, 660, 70, WHITE, blur=50)
    return img

def shot3():
    img = nebula([(0, DEEP), (0.5, (18, 16, 74)), (1, (44, 8, 84))],
                 [(540, 960, 520, (20, 60, 130)), (180, 1500, 320, (110, 18, 100)), (900, 380, 300, (70, 24, 140))])
    # river of stars: a glowing sine band sweeping down the frame
    layer = Image.new("RGB", (W, H), (0, 0, 0)); ld = ImageDraw.Draw(layer)
    for i in range(90):
        t = i / 89; x = 140 + 800 * t; y = 240 + 1440 * t + 190 * math.sin(t * 5.2)
        r = 95 * (1 - 0.35 * abs(t - 0.5) * 2)
        ld.ellipse([x - r, y - r * 0.55, x + r, y + r * 0.55], fill=(26, 52, 96))
    img = ImageChops.screen(img, layer.filter(ImageFilter.GaussianBlur(55)))
    d = ImageDraw.Draw(img, "RGBA")
    for _ in range(1500):
        t = rng.random(); x = 140 + 800 * t + rng.gauss(0, 85)
        y = 240 + 1440 * t + 190 * math.sin(t * 5.2) + rng.gauss(0, 62)
        r = rng.choice([1, 2, 2, 3, 4]); col = rng.choice([WHITE, CYAN, GOLD, PINK])
        d.ellipse([x - r, y - r, x + r, y + r], fill=col + (rng.randint(150, 255),))
    # little boat of light riding the river, traveller aboard (small)
    bx, by = 560, 980
    glow_disc(img, bx, by, 190, GOLD, blur=90, alpha=210)
    d = ImageDraw.Draw(img, "RGBA")
    d.polygon([(bx - 215, by + 55), (bx + 215, by + 55), (bx + 135, by + 135), (bx - 135, by + 135)], fill=(16, 8, 44, 255))
    d.line([bx - 215, by + 55, bx + 215, by + 55], fill=GOLD + (255,), width=7)
    d.line([bx, by + 55, bx, by - 300], fill=(16, 8, 44, 255), width=8)
    d.polygon([(bx, by - 300), (bx, by + 42), (bx + 175, by + 42)], fill=(255, 240, 210, 235))
    d.polygon([(bx, by - 255), (bx, by + 42), (bx - 140, by + 42)], fill=(255, 170, 220, 220))
    img = traveller(img, bx - 80, by + 58, 265)
    return img

def shot4():
    img = nebula([(0, (10, 6, 44)), (0.55, (40, 14, 92)), (1, (70, 14, 84))],
                 [(250, 500, 380, (120, 24, 110)), (850, 1100, 400, (16, 84, 120))])
    glow_disc(img, 790, 430, 210, CYAN, blur=120, alpha=180)
    d = ImageDraw.Draw(img, "RGBA")
    # ringed chrome moon
    d.ellipse([790 - 150, 430 - 150, 790 + 150, 430 + 150], fill=(200, 226, 255, 255))
    d.ellipse([790 - 150, 430 - 150, 790 + 60, 430 + 150], fill=(120, 160, 230, 255))
    for (mx, my, mr) in [(740, 380, 30), (830, 480, 22), (770, 500, 16)]:
        d.ellipse([mx - mr, my - mr, mx + mr, my + mr], fill=(150, 185, 240, 255))
    d.ellipse([790 - 300, 430 - 62, 790 + 300, 430 + 62], outline=GOLD + (255,), width=12)
    d.ellipse([790 - 345, 430 - 76, 790 + 345, 430 + 76], outline=MAGENTA + (200,), width=5)
    # floating islands with light waterfalls
    for (ix, iy, iw) in [(300, 820, 250), (760, 1180, 300), (330, 1470, 210)]:
        d.polygon([(ix - iw, iy), (ix + iw, iy), (ix + iw * 0.35, iy + iw * 0.95), (ix, iy + iw * 1.45), (ix - iw * 0.35, iy + iw * 0.95)], fill=(26, 14, 66, 255))
        d.polygon([(ix - iw, iy), (ix + iw, iy), (ix + iw * 0.8, iy - 34), (ix - iw * 0.8, iy - 34)], fill=(52, 28, 110, 255))
        d.line([ix - iw, iy, ix + iw, iy], fill=CYAN + (255,), width=5)
        for k in range(-2, 3):  # waterfall threads
            x = ix + k * iw * 0.28
            d.line([x, iy + 6, x + rng.uniform(-14, 14), iy + iw * rng.uniform(1.2, 1.7)], fill=CYAN + (130,), width=4)
        crystal(d, ix - iw * 0.45, iy - 30, iw * 0.85, iw * 0.19, PINK, (110, 26, 130))
        crystal(d, ix + iw * 0.4, iy - 30, iw * 0.45, iw * 0.12, CYAN, (26, 90, 170))
    img = traveller(img, 760, 1152, 300)
    return img

def shot5():
    img = nebula([(0, DEEP), (0.5, (34, 8, 78)), (1, (12, 4, 40))],
                 [(540, 820, 560, (90, 18, 120)), (540, 820, 320, (14, 70, 110))])
    glow_disc(img, 540, 820, 470, MAGENTA, blur=170, alpha=170)
    glow_disc(img, 540, 820, 250, CYAN, blur=130, alpha=170)
    d = ImageDraw.Draw(img, "RGBA"); sigil(d, 540, 820, 470, col=CYAN, col2=GOLD, width=9, runes=36)
    sigil(d, 540, 820, 250, col=MAGENTA, col2=WHITE, width=5, runes=18)
    glow_disc(img, 540, 820, 95, WHITE, blur=60)
    d = ImageDraw.Draw(img, "RGBA")
    for i in range(10):  # orbiting crystals
        a = 2 * math.pi * i / 10 + 0.3
        x, y = 540 + 560 * math.cos(a), 820 + 560 * math.sin(a)
        crystal(d, x, y + 55, 120, 30, GOLD if i % 2 else PINK, (90, 40, 120))
    img = ridge(img, 1700, 40, (8, 4, 30), 23)
    img = traveller(img, 540, 1830, 430)
    return img

def shot6():
    img = nebula([(0, (8, 6, 40)), (0.6, (26, 12, 80)), (1, (56, 10, 76))],
                 [(200, 1300, 420, (110, 20, 100)), (900, 500, 360, (18, 80, 120))])
    glow_disc(img, 540, 1050, 420, VIOLET, blur=160, alpha=180)
    d = ImageDraw.Draw(img, "RGBA")
    # twin gate pillars with mini sigils
    for px in (175, 905):
        d.rectangle([px - 52, 620, px + 52, 1560], fill=(18, 10, 52, 255))
        d.line([px - 52, 620, px - 52, 1560], fill=CYAN + (255,), width=5)
        d.line([px + 52, 620, px + 52, 1560], fill=MAGENTA + (255,), width=5)
        sigil(d, px, 520, 105, width=5, runes=12)
    # arc of light bridge
    pts = [(175 + 730 * t, 1180 - 330 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 60)]
    for wd, col, a in [(46, MAGENTA, 70), (26, CYAN, 120), (10, WHITE, 255)]:
        d.line(pts, fill=col + (a,), width=wd, joint="curve")
    for t in np.linspace(0.06, 0.94, 12):  # hanging light threads
        x, y = 175 + 730 * t, 1180 - 330 * math.sin(math.pi * t)
        d.line([x, y + 14, x, y + 150 + 60 * math.sin(math.pi * t)], fill=GOLD + (150,), width=4)
        d.ellipse([x - 7, y + 150 + 60 * math.sin(math.pi * t), x + 7, y + 164 + 60 * math.sin(math.pi * t)], fill=GOLD + (255,))
    img = traveller(img, 540, 858, 360)
    return img

def shot7():
    img = nebula([(0, DEEP), (0.5, (20, 14, 72)), (1, (48, 10, 80))],
                 [(300, 600, 420, (16, 76, 124)), (820, 1350, 400, (116, 20, 104))])
    # chrome crescent moon
    glow_disc(img, 830, 360, 190, GOLD, blur=110, alpha=190)
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([830 - 145, 360 - 145, 830 + 145, 360 + 145], fill=(255, 214, 110, 255))
    d.ellipse([830 - 70, 360 - 160, 830 + 190, 360 + 130], fill=(24, 14, 66, 255))
    # cosmic whale of stars swimming across
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); wd = ImageDraw.Draw(layer)
    body = []
    for t in np.linspace(0, 1, 40):   # back, nose (right) -> tail (left)
        x = 950 - 760 * t; y = 980 - 300 * math.sin(math.pi * (0.15 + 0.7 * t)) + 130 * t
        body.append((x, y))
    for t in np.linspace(1, 0, 40):   # belly back to nose
        x = 950 - 760 * t; y = 980 - 300 * math.sin(math.pi * (0.15 + 0.7 * t)) + 130 * t
        depth = 230 * math.sin(math.pi * min(max(t, 0.02), 0.98)) ** 0.7
        body.append((x, y + depth))
    wd.polygon(body, fill=(44, 52, 140, 255))
    # tail fluke + fin
    wd.polygon([(205, 1010), (60, 880), (110, 1030), (55, 1160)], fill=(52, 62, 155, 255))
    wd.polygon([(560, 1010), (470, 1180), (640, 1120)], fill=(52, 62, 155, 255))
    img.paste(Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB"), (0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    d.line(body[:40], fill=CYAN + (255,), width=7, joint="curve")
    d.line(body[40:], fill=MAGENTA + (220,), width=5, joint="curve")
    for _ in range(420):  # stars inside the whale
        t = rng.random(); x = 950 - 760 * t
        ytop = 980 - 300 * math.sin(math.pi * (0.15 + 0.7 * t)) + 130 * t
        depth = 230 * math.sin(math.pi * min(max(t, 0.02), 0.98)) ** 0.7
        y = ytop + rng.random() * depth; r = rng.choice([1, 2, 2, 3])
        col = rng.choice([WHITE, CYAN, GOLD, PINK])
        d.ellipse([x - r, y - r, x + r, y + r], fill=col + (rng.randint(140, 255),))
    d.ellipse([868, 858, 892, 882], fill=WHITE + (255,))           # eye
    d.ellipse([876, 866, 886, 876], fill=(10, 6, 40, 255))
    for i in range(7):  # spout of starlight
        a = -math.pi / 2 + (i - 3) * 0.22
        x2, y2 = 830 + 190 * math.cos(a), 800 + 190 * math.sin(a)
        d.line([830, 800, x2, y2], fill=CYAN + (170,), width=4)
        d.ellipse([x2 - 6, y2 - 6, x2 + 6, y2 + 6], fill=WHITE + (255,))
    img = traveller(img, 560, 845, 270)  # riding on its back
    return img

def shot8():
    img = nebula([(0, (14, 8, 52)), (0.42, (64, 16, 96)), (0.68, (168, 44, 96)), (0.86, (240, 120, 70)), (1, (90, 26, 70))],
                 [(540, 1050, 480, (150, 50, 60)), (200, 420, 340, (60, 20, 120))])
    glow_disc(img, 540, 1080, 380, GOLD, blur=150, alpha=220)
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([540 - 300, 1080 - 300, 540 + 300, 1080 + 300], fill=(255, 190, 90, 255))
    for i in range(7):
        y = 1080 + 30 + i * 40
        hw = math.sqrt(max(300 ** 2 - (y - 1080) ** 2, 0))
        d.rectangle([540 - hw, y, 540 + hw, y + 8 + i * 4], fill=(120, 34, 84, 255))
    sigil(d, 540, 1080, 392, col=WHITE, col2=GOLD, width=5, runes=28)
    img = ridge(img, 1500, 70, (16, 8, 44), 37)
    img = ridge(img, 1640, 50, (8, 4, 30), 41)
    img = traveller(img, 540, 1760, 500)
    img = title(img, 130, sub="THE JOURNEY BEGINS")
    return img

SHOTS = [shot1, shot2, shot3, shot4, shot5, shot6, shot7, shot8]
FOCAL = [(540, 800), (540, 680), (620, 1000), (790, 430), (540, 820), (540, 900), (600, 900), (540, 1080)]

# ---------- audio: original synth pad + bells ----------
def make_audio(path):
    sr = 44100; t = np.arange(sr * DUR) / sr
    chords = [[220.0, 261.63, 329.63], [174.61, 220.0, 261.63],
              [130.81, 196.0, 261.63], [196.0, 246.94, 293.66]]  # Am F C G
    audio = np.zeros_like(t)
    for bar in range(8):
        seg = slice(bar * 5 * sr, (bar + 1) * 5 * sr); tt = t[seg] - bar * 5
        env = np.minimum(tt / 1.2, 1) * np.minimum((5 - tt) / 1.2, 1)
        for f in chords[bar % 4]:
            audio[seg] += 0.16 * env * (np.sin(2 * np.pi * f * tt) + 0.4 * np.sin(2 * np.pi * f * 2 * tt + 0.7))
        scale = [440, 523.25, 587.33, 659.25, 783.99, 880]
        for k in range(5):  # bell arpeggio, deterministic pattern
            f = scale[(bar * 2 + k * 2) % len(scale)]; start = k * 1.0 + 0.25
            bt = tt - start; m = bt >= 0
            audio[seg] += np.where(m, 0.10 * np.exp(-bt * 2.2) * np.sin(2 * np.pi * f * np.maximum(bt, 0)), 0)
    audio *= np.minimum(t / 2, 1) * np.minimum((DUR - t) / 3, 1)
    audio = np.clip(audio / max(np.abs(audio).max(), 1e-9) * 0.8, -1, 1)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes((audio * 32767).astype("<i2").tobytes())

# ---------- render ----------
def main():
    bases = [fn() for fn in SHOTS]
    print("shots rendered", flush=True)
    wav = os.path.join(HERE, "_audio.wav"); make_audio(wav)
    out = os.path.join(HERE, "video.mp4")
    ff = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{OW}x{OH}", "-r", str(FPS), "-i", "-", "-i", wav,
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19", "-preset", "medium",
         "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", out],
        stdin=subprocess.PIPE)
    twinkles = [(rng.uniform(0, OW), rng.uniform(0, OH), rng.uniform(0, 6.28)) for _ in range(90)]
    total = FPS * DUR
    for n in range(total):
        tsec = n / FPS; shot = min(int(tsec // SHOT_S), 7); lt = (tsec - shot * SHOT_S) / SHOT_S
        zoom = 1.0 + 0.09 * (lt if shot % 2 == 0 else 1 - lt)   # slow push / pull
        cw, ch = int(W / zoom), int(H / zoom)
        cx = W // 2 + int(26 * math.sin(lt * math.pi) * (1 if shot % 2 else -1)); cy = H // 2
        frame = bases[shot].crop((cx - cw // 2, cy - ch // 2, cx + cw // 2, cy + ch // 2)).resize((OW, OH), Image.LANCZOS)
        # crossfade into next shot over the last 0.5 s
        if lt > 0.9 and shot < 7:
            nxt = bases[shot + 1].resize((OW, OH), Image.LANCZOS)
            frame = Image.blend(frame, nxt, (lt - 0.9) / 0.1)
        d = ImageDraw.Draw(frame, "RGBA")
        for (x, y, ph) in twinkles:  # star twinkle
            a = int(70 + 160 * (0.5 + 0.5 * math.sin(tsec * 2.4 + ph)))
            d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=WHITE + (a,))
        fx, fy = FOCAL[shot][0] * OW / W, FOCAL[shot][1] * OH / H  # glow pulse
        pr = 90 + 26 * math.sin(tsec * 1.8)
        d.ellipse([fx - pr, fy - pr, fx + pr, fy + pr], fill=(255, 230, 180, 26))
        ff.stdin.write(frame.tobytes())
        if n % 240 == 0: print(f"frame {n}/{total}", flush=True)
    ff.stdin.close(); ff.wait(); os.remove(wav)
    print("wrote", out, os.path.getsize(out), "bytes")

if __name__ == "__main__":
    main()
