#!/usr/bin/env python3
"""Full-color weather icons, condition-aware widget backgrounds, 9-patch tiles, and mock renders."""
import math, os, random
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DRAW = os.path.join(ROOT, "app/src/main/res/drawable")
REND = os.environ.get("FBXW_REND", os.path.join(os.path.dirname(ROOT), "renders"))
os.makedirs(DRAW, exist_ok=True)
os.makedirs(REND, exist_ok=True)

def font(size, bold=False):
    cands = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for p in cands:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def lerp(a, b, t):
    return int(a + (b - a) * t)

def grad(w, h, c1, c2, vertical=True):
    im = Image.new("RGBA", (w, h))
    px = im.load()
    for i in range(h if vertical else w):
        t = i / max((h if vertical else w) - 1, 1)
        c = tuple(lerp(c1[j], c2[j], t) for j in range(4 if len(c1) == 4 else 3))
        if len(c) == 3: c = c + (255,)
        if vertical:
            for x in range(w): px[x, i] = c
        else:
            for y in range(h): px[i, y] = c
    return im

def glow(im, xy, r, color, steps=8):
    d = ImageDraw.Draw(im)
    cr, cg, cb, ca = color if len(color) == 4 else color + (180,)
    for i in range(steps, 0, -1):
        t = i / steps
        a = int(ca * (t ** 1.6))
        rr = r * (1.2 + 1.6 * t)
        d.ellipse((xy[0]-rr, xy[1]-rr, xy[0]+rr, xy[1]+rr), fill=(cr, cg, cb, a))

def circle(d, xy, r, fill, outline=None, width=1):
    x, y = xy
    d.ellipse((x-r, y-r, x+r, y+r), fill=fill, outline=outline, width=width)

def sun(im, cx, cy, r, core=(255, 214, 70, 255), ray=(255, 196, 64, 255)):
    d = ImageDraw.Draw(im)
    for i in range(8):
        a = math.radians(i * 45)
        inner, outer = r * 1.25, r * 1.85
        x1, y1 = cx + inner * math.cos(a), cy + inner * math.sin(a)
        x2, y2 = cx + outer * math.cos(a), cy + outer * math.sin(a)
        d.line((x1, y1, x2, y2), fill=ray, width=max(3, r // 6))
    circle(d, (cx, cy), r, core, outline=(255, 236, 150, 255), width=2)

def moon(im, cx, cy, r, fill=(245, 236, 196, 255)):
    glow(im, (cx, cy), r, (220, 220, 255, 80), 6)
    d = ImageDraw.Draw(im)
    circle(d, (cx, cy), r, fill)
    # crescent cut
    cut = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(cut).ellipse((cx-r*0.15, cy-r*0.95, cx+r*1.55, cy+r*0.95), fill=(0, 0, 0, 255))
    # punch using destination-out
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).ellipse((cx-r, cy-r, cx+r, cy+r), fill=fill)
    ImageDraw.Draw(layer).ellipse((cx-r*0.15, cy-r*0.95, cx+r*1.55, cy+r*0.95), fill=(0, 0, 0, 0))
    # simpler crescent: draw moon, then subtract offset circle of bg later — composite
    im.alpha_composite(layer)

def crescent(im, cx, cy, r, fill=(245, 236, 196, 255)):
    moon_im = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(moon_im)
    circle(d, (cx, cy), r, fill)
    # cut with a slightly shifted circle (destination-out)
    mask = Image.new("L", im.size, 0)
    md = ImageDraw.Draw(mask)
    md.ellipse((cx-r, cy-r, cx+r, cy+r), fill=255)
    md.ellipse((cx - r * 0.15, cy - r * 0.9, cx + r * 1.5, cy + r * 0.9), fill=0)
    colored = Image.new("RGBA", im.size, fill)
    im.paste(colored, (0, 0), mask)

def cloud(im, cx, cy, s, color=(245, 248, 252, 255), shadow=(160, 175, 195, 80)):
    # s is overall width
    d = ImageDraw.Draw(im)
    # shadow
    bumps = [(-0.28, 0.08, 0.28), (0.0, -0.12, 0.34), (0.28, 0.02, 0.30), (0.0, 0.14, 0.42)]
    for dx, dy, r in bumps:
        circle(d, (cx + dx * s + 2, cy + dy * s + 4), r * s, shadow)
    for dx, dy, r in bumps:
        circle(d, (cx + dx * s, cy + dy * s), r * s, color)

def flake(d, x, y, r, color=(230, 245, 255, 255)):
    for a in range(0, 180, 60):
        rad = math.radians(a)
        d.line((x - r * math.cos(rad), y - r * math.sin(rad),
                x + r * math.cos(rad), y + r * math.sin(rad)), fill=color, width=max(2, r // 4))
    circle(d, (x, y), max(1, r // 4), color)

def drop(d, x, y, s, color=(70, 150, 230, 255)):
    # teardrop: circle + triangle
    d.ellipse((x - s * 0.45, y - s * 0.15, x + s * 0.45, y + s * 0.85), fill=color)
    d.polygon([(x, y - s * 0.7), (x - s * 0.45, y + s * 0.2), (x + s * 0.45, y + s * 0.2)], fill=color)

def bolt(d, x, y, s, color=(255, 210, 50, 255)):
    pts = [
        (x, y - s), (x + s * 0.25, y - s * 0.15), (x - s * 0.05, y - s * 0.15),
        (x + s * 0.15, y + s), (x - s * 0.1, y + s * 0.05), (x + s * 0.2, y + s * 0.05),
    ]
    # simpler zigzag
    path = [
        (x + s * 0.15, y - s), (x - s * 0.25, y + s * 0.05), (x + s * 0.05, y + s * 0.05),
        (x - s * 0.15, y + s), (x + s * 0.35, y - s * 0.05), (x + s * 0.05, y - s * 0.05),
    ]
    d.polygon(path, fill=color)

def ice(d, x, y, s, color=(180, 220, 255, 255)):
    d.regular_polygon = None
    pts = [(x + s * math.cos(math.radians(a)), y + s * math.sin(math.radians(a))) for a in range(0, 360, 60)]
    d.polygon(pts, fill=color, outline=(230, 245, 255, 255))

def fog_bands(im, cy, w, color=(210, 218, 226, 220)):
    d = ImageDraw.Draw(im)
    for i, (y, ww, ox) in enumerate([(cy - 18, 0.7, -8), (cy, 0.85, 10), (cy + 18, 0.7, -4)]):
        x0, x1 = im.size[0] * (0.5 - ww / 2) + ox, im.size[0] * (0.5 + ww / 2) + ox
        d.rounded_rectangle((x0, y - 7, x1, y + 7), radius=8, fill=color)

def base(sz=192):
    return Image.new("RGBA", (sz, sz), (0, 0, 0, 0))

def icon_skc(night=False):
    im = base()
    if night:
        crescent(im, 100, 92, 48)
        d = ImageDraw.Draw(im)
        for x, y, r in [(40, 40, 3), (150, 50, 2), (48, 140, 2), (155, 130, 3), (70, 55, 2)]:
            circle(d, (x, y), r, (255, 255, 230, 230))
    else:
        sun(im, 96, 96, 36)
    return im

def icon_few(night=False):
    im = base()
    if night:
        crescent(im, 78, 70, 32)
    else:
        sun(im, 70, 70, 28)
    cloud(im, 110, 120, 100, color=(250, 252, 255, 255))
    return im

def icon_sct(night=False):
    im = base()
    if night:
        crescent(im, 70, 64, 30)
    else:
        sun(im, 64, 64, 26)
    cloud(im, 108, 118, 115, color=(236, 242, 248, 255))
    return im

def icon_bkn(night=False):
    im = base()
    if night:
        crescent(im, 58, 52, 22)
    else:
        sun(im, 54, 50, 20)
    cloud(im, 96, 100, 130, color=(200, 210, 222, 255), shadow=(130, 145, 165, 90))
    cloud(im, 120, 124, 90, color=(230, 236, 244, 255))
    return im

def icon_ovc(night=False):
    im = base()
    c1 = (150, 162, 178, 255) if night else (176, 186, 198, 255)
    c2 = (200, 208, 218, 255) if night else (220, 226, 234, 255)
    cloud(im, 96, 88, 140, color=c1, shadow=(110, 120, 140, 80))
    cloud(im, 108, 118, 120, color=c2)
    return im

def icon_fog(night=False):
    im = base()
    cloud(im, 96, 78, 110, color=(200, 208, 216, 230))
    fog_bands(im, 130, 192, (210, 218, 226, 230) if not night else (170, 180, 195, 230))
    return im

def icon_rain(night=False, sunn=False, heavy=False):
    im = base()
    if sunn:
        if night: crescent(im, 58, 50, 22)
        else: sun(im, 52, 48, 20)
    cloud(im, 96, 78, 125, color=(150, 168, 190, 255) if heavy else (176, 190, 210, 255))
    d = ImageDraw.Draw(im)
    cols = [(70, 150, 230, 255), (90, 170, 240, 255), (60, 130, 210, 255)]
    xs = [55, 80, 105, 130, 150] if heavy else [70, 96, 126]
    for i, x in enumerate(xs):
        drop(d, x, 145 + (i % 2) * 6, 14, cols[i % 3])
    return im

def icon_snow(night=False, mixed=False, blizzard=False):
    im = base()
    cloud(im, 96, 70, 125, color=(230, 238, 248, 255) if not blizzard else (200, 214, 230, 255))
    d = ImageDraw.Draw(im)
    flakes = [(58, 130, 8), (96, 148, 10), (134, 128, 8), (78, 158, 6), (118, 160, 7)]
    if blizzard:
        flakes += [(46, 150, 6), (150, 150, 6), (96, 125, 5)]
        for i in range(6):
            y = 100 + i * 10
            d.line((30, y, 70, y + 8), fill=(230, 245, 255, 140), width=2)
    for x, y, r in flakes:
        flake(d, x, y, r, (235, 248, 255, 255))
    if mixed:
        drop(d, 70, 150, 11, (90, 160, 230, 255))
        ice(d, 128, 152, 7)
    return im

def icon_sleet(night=False):
    im = base()
    cloud(im, 96, 72, 125, color=(186, 198, 214, 255))
    d = ImageDraw.Draw(im)
    drop(d, 70, 140, 11)
    ice(d, 98, 150, 8)
    ice(d, 128, 138, 6)
    flake(d, 145, 155, 6)
    return im

def icon_fzra(night=False, with_snow=False, with_rain=True):
    im = base()
    cloud(im, 96, 72, 125, color=(176, 190, 210, 255))
    d = ImageDraw.Draw(im)
    if with_rain:
        drop(d, 72, 140, 11, (120, 180, 230, 255))
        # icy glaze on drop
        d.ellipse((64, 148, 80, 162), outline=(230, 245, 255, 255), width=2)
    ice(d, 104, 148, 8)
    ice(d, 132, 138, 6)
    if with_snow:
        flake(d, 140, 158, 7)
    return im

def icon_tsra(night=False, sct=False, hi=False):
    im = base()
    if sct:
        if night: crescent(im, 52, 46, 20)
        else: sun(im, 50, 44, 18)
    cloud(im, 96, 80, 130, color=(90, 100, 120, 255), shadow=(50, 55, 70, 90))
    d = ImageDraw.Draw(im)
    bolt(d, 100, 130, 36)
    if not hi:
        drop(d, 60, 150, 11)
        drop(d, 140, 148, 11)
    return im

def icon_blizzard(night=False):
    return icon_snow(night, blizzard=True)

def icon_default():
    im = base()
    sun(im, 70, 70, 24)
    cloud(im, 114, 120, 100)
    return im

ICONS = {
    "wx_day_skc": lambda: icon_skc(False),
    "wx_day_few": lambda: icon_few(False),
    "wx_day_sct": lambda: icon_sct(False),
    "wx_day_bkn": lambda: icon_bkn(False),
    "wx_day_ovc": lambda: icon_ovc(False),
    "wx_day_fog": lambda: icon_fog(False),
    "wx_day_rain": lambda: icon_rain(False),
    "wx_day_rain_showers": lambda: icon_rain(False, sunn=True),
    "wx_day_hi_shwrs": lambda: icon_rain(False, sunn=True),
    "wx_day_snow": lambda: icon_snow(False),
    "wx_day_rain_snow": lambda: icon_snow(False, mixed=True),
    "wx_day_sleet": lambda: icon_sleet(False),
    "wx_day_rain_sleet": lambda: icon_sleet(False),
    "wx_day_snow_sleet": lambda: icon_sleet(False),
    "wx_day_fzra": lambda: icon_fzra(False),
    "wx_day_rain_fzra": lambda: icon_fzra(False),
    "wx_day_snow_fzra": lambda: icon_fzra(False, with_snow=True),
    "wx_day_tsra": lambda: icon_tsra(False),
    "wx_day_tsra_sct": lambda: icon_tsra(False, sct=True),
    "wx_day_tsra_hi": lambda: icon_tsra(False, hi=True),
    "wx_day_blizzard": lambda: icon_blizzard(False),
    "wx_night_skc": lambda: icon_skc(True),
    "wx_night_few": lambda: icon_few(True),
    "wx_night_sct": lambda: icon_sct(True),
    "wx_night_bkn": lambda: icon_bkn(True),
    "wx_night_ovc": lambda: icon_ovc(True),
    "wx_night_fog": lambda: icon_fog(True),
    "wx_night_rain": lambda: icon_rain(True),
    "wx_night_rain_showers": lambda: icon_rain(True, sunn=True),
    "wx_night_hi_shwrs": lambda: icon_rain(True, sunn=True),
    "wx_night_snow": lambda: icon_snow(True),
    "wx_night_rain_snow": lambda: icon_snow(True, mixed=True),
    "wx_night_sleet": lambda: icon_sleet(True),
    "wx_night_rain_sleet": lambda: icon_sleet(True),
    "wx_night_snow_sleet": lambda: icon_sleet(True),
    "wx_night_fzra": lambda: icon_fzra(True),
    "wx_night_rain_fzra": lambda: icon_fzra(True),
    "wx_night_snow_fzra": lambda: icon_fzra(True, with_snow=True),
    "wx_night_tsra": lambda: icon_tsra(True),
    "wx_night_tsra_sct": lambda: icon_tsra(True, sct=True),
    "wx_night_tsra_hi": lambda: icon_tsra(True, hi=True),
    "wx_night_blizzard": lambda: icon_blizzard(True),
    "wx_default": icon_default,
}

def save_icon(name, im, size=192):
    if im.size != (size, size):
        im = im.resize((size, size), Image.Resampling.LANCZOS)
    path = os.path.join(DRAW, name + ".png")
    im.save(path, "PNG")
    return path

def stars(im, n=80, seed=7):
    rnd = random.Random(seed)
    d = ImageDraw.Draw(im)
    w, h = im.size
    for _ in range(n):
        x, y = rnd.randint(0, w - 1), rnd.randint(0, int(h * 0.75))
        r = rnd.choice([1, 1, 1, 2, 2, 3])
        a = rnd.randint(160, 255)
        circle(d, (x, y), r, (255, 255, 240, a))

def sun_glow_bg(im, x, y, r):
    overlay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    px = overlay.load()
    w, h = im.size
    cr, cg, cb = 255, 214, 90
    r2 = r * r
    for yy in range(max(0, int(y - r)), min(h, int(y + r) + 1)):
        for xx in range(max(0, int(x - r)), min(w, int(x + r) + 1)):
            d2 = (xx - x) ** 2 + (yy - y) ** 2
            if d2 <= r2:
                t = 1 - (d2 ** 0.5) / r
                a = int(200 * (t ** 2))
                if d2 ** 0.5 < r * 0.28:
                    a = 230
                    px[xx, yy] = (255, 220, 110, a)
                else:
                    px[xx, yy] = (cr, cg, cb, a)
    im.alpha_composite(overlay)

def bg_clear_day(w=800, h=500):
    im = grad(w, h, (40, 130, 210, 255), (110, 190, 240, 255))
    sun_glow_bg(im, int(w * 0.82), int(h * 0.22), 90)
    return im

def bg_clear_night(w=800, h=500):
    im = grad(w, h, (8, 10, 36, 255), (28, 24, 72, 255))
    stars(im, 90, 11)
    glow(im, (int(w * 0.82), int(h * 0.16)), 22, (200, 210, 255, 40), 4)
    return im

def bg_cloudy(w=800, h=500, night=False):
    if night:
        im = grad(w, h, (28, 34, 46, 255), (52, 62, 76, 255))
    else:
        im = grad(w, h, (70, 88, 110, 255), (120, 138, 158, 255))
    # soft cloud bands
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    col = (200, 210, 220, 40) if not night else (160, 170, 185, 35)
    for y, ox in ((int(h * 0.15), 40), (int(h * 0.4), -60), (int(h * 0.7), 20)):
        d.ellipse((-80 + ox, y, w * 0.7 + ox, y + 140), fill=col)
        d.ellipse((w * 0.3 + ox, y - 20, w + 80 + ox, y + 130), fill=col)
    im.alpha_composite(overlay)
    return im

def bg_snow(w=800, h=500):
    im = grad(w, h, (70, 110, 145, 255), (170, 200, 220, 255))
    d = ImageDraw.Draw(im)
    rnd = random.Random(19)
    for _ in range(70):
        x, y = rnd.randint(0, w - 1), rnd.randint(0, h - 1)
        r = rnd.choice([2, 2, 3, 4, 5])
        flake(d, x, y, r, (240, 250, 255, rnd.randint(140, 230)))
    return im

def bg_aurora(w=800, h=500, strength="good"):
    """strength: fair (subtle green), good (vivid green curtains), great (green + magenta/violet)."""
    if strength == "fair":
        im = grad(w, h, (6, 10, 22, 255), (10, 18, 32, 255))
        stars(im, 70, 22)
        layers = [((0.12, 70, 40, 28), (40, 180, 90, 70), 0.0)]
        blur = 10
    elif strength == "great":
        im = grad(w, h, (8, 4, 18, 255), (28, 8, 40, 255))
        stars(im, 90, 26)
        layers = [
            ((0.22, 70, 48, 36), (20, 255, 110, 210), 0.0),
            ((0.38, 95, 36, 22), (40, 255, 140, 180), 1.2),
            ((0.28, 130, 30, 18), (255, 40, 200, 170), 2.1),
            ((0.50, 160, 24, 16), (160, 40, 255, 150), 3.4),
        ]
        blur = 4
    else:
        im = grad(w, h, (4, 12, 16, 255), (8, 28, 24, 255))
        stars(im, 80, 24)
        layers = [
            ((0.22, 80, 50, 32), (30, 255, 120, 200), 0.0),
            ((0.40, 110, 38, 24), (20, 230, 90, 160), 1.6),
            ((0.18, 150, 20, 14), (180, 70, 255, 70), 2.8),
        ]
        blur = 5
    band = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = band.load()
    for x in range(w):
        for (yfrac, period, amp, thick), color, phase in layers:
            wave = math.sin(x / period + phase) * amp + math.sin(x / (period * 0.45) + phase * 1.7) * (amp * 0.4)
            cy = h * yfrac + wave
            cr, cg, cb, ca = color
            for y in range(h):
                dist = abs(y - cy)
                if dist < thick * 2.2:
                    t = 1 - dist / (thick * 2.2)
                    a = int(ca * (t ** 1.15))
                    r0, g0, b0, a0 = px[x, y]
                    if a0 == 0:
                        px[x, y] = (cr, cg, cb, a)
                    else:
                        na = min(255, a + a0 - a * a0 // 255)
                        px[x, y] = (
                            (cr * a + r0 * (255 - a) // 255),
                            (cg * a + g0 * (255 - a) // 255),
                            (cb * a + b0 * (255 - a) // 255),
                            na,
                        )
    band = band.filter(ImageFilter.GaussianBlur(blur))
    im.alpha_composite(band)
    return im

def kp_band_color(kp):
    if kp is None: return (107, 124, 138, 255)
    if kp < 2: return (34, 197, 94, 255)
    if kp < 3: return (74, 222, 128, 255)
    if kp < 3.5: return (163, 230, 53, 255)
    if kp < 4: return (250, 204, 21, 255)
    if kp < 5: return (245, 158, 11, 255)
    if kp < 6: return (249, 115, 22, 255)
    if kp < 7: return (239, 68, 68, 255)
    if kp < 8: return (220, 38, 38, 255)
    return (192, 38, 211, 255)

def kp_dial(kp=None, size=192):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx, cy = size / 2, size * 0.58
    stroke = size * 0.11
    r = size * 0.38
    start, sweep = 150, 240  # PIL: 0 is 3 o'clock, clockwise
    # track
    bbox = (cx - r, cy - r, cx + r, cy + r)
    d.arc(bbox, start=start, end=start + sweep, fill=(32, 42, 54, 60), width=int(stroke))
    stops = [0, 2, 3, 3.5, 4, 5, 6, 7, 8, 9]
    for i in range(len(stops) - 1):
        a0 = start + sweep * (stops[i] / 9)
        a1 = start + sweep * (stops[i + 1] / 9)
        d.arc(bbox, start=a0, end=a1, fill=kp_band_color(stops[i + 1]), width=int(stroke))
    if kp is not None:
        value = max(0, min(9, float(kp)))
        ang = math.radians(start + sweep * (value / 9))
        inner, outer = r - stroke * 1.15, r + stroke * 0.85
        x1, y1 = cx + inner * math.cos(ang), cy + inner * math.sin(ang)
        x2, y2 = cx + outer * math.cos(ang), cy + outer * math.sin(ang)
        d.line((x1, y1, x2, y2), fill=(255, 255, 255, 255), width=max(3, int(size * 0.035)))
        rad = max(3, int(size * 0.03))
        d.ellipse((x2 - rad, y2 - rad, x2 + rad, y2 + rad), fill=(255, 255, 255, 255))
    num = "—" if kp is None else (str(int(round(kp))) if abs(kp - round(kp)) < 0.05 else f"{kp:.1f}")
    f = font(int(size * 0.28), True)
    tw, th = text_size(d, num, f)
    d.text((cx - tw / 2, cy - th * 0.75), num, font=f, fill=(255, 255, 255, 255))
    fs = font(int(size * 0.11), True)
    tw, th = text_size(d, "Kp", fs)
    d.text((cx - tw / 2, cy + size * 0.08), "Kp", font=fs, fill=(216, 232, 242, 255))
    return im

def aurora_bar():
    w, h = 240, 64
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=18, fill=(6, 12, 20, 120))
    return nine_patch(im, pad=10, stretch_inset=20)

def nine_patch(src, pad=18, stretch_inset=24):
    """Add 1px 9-patch border. Corners of size stretch_inset don't stretch."""
    w, h = src.size
    out = Image.new("RGBA", (w + 2, h + 2), (0, 0, 0, 0))
    out.paste(src, (1, 1))
    d = ImageDraw.Draw(out)
    black = (0, 0, 0, 255)
    # stretch: top and left
    d.line((1 + stretch_inset, 0, w - stretch_inset, 0), fill=black)
    d.line((0, 1 + stretch_inset, 0, h - stretch_inset), fill=black)
    # content padding: right and bottom
    d.line((w + 1, 1 + pad, w + 1, h - pad), fill=black)
    d.line((1 + pad, h + 1, w - pad, h + 1), fill=black)
    return out

def hour_tile():
    w, h, r = 120, 160, 28
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=r, fill=(8, 16, 28, 90), outline=(255, 255, 255, 50), width=2)
    return nine_patch(im, pad=10, stretch_inset=30)

def chip_snow():
    w, h = 80, 36
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=h // 2, fill=(220, 240, 255, 230))
    return nine_patch(im, pad=8, stretch_inset=16)

def ic_refresh():
    im = base()
    d = ImageDraw.Draw(im)
    cx, cy, r, w = 96, 96, 46, 14
    d.arc((cx - r, cy - r, cx + r, cy + r), start=50, end=310, fill=(255, 255, 255, 255), width=w)
    # arrowhead at 50 degrees (PIL: 0 is 3 o'clock, clockwise)
    ang = math.radians(50)
    ax = cx + r * math.cos(ang)
    ay = cy + r * math.sin(ang)
    tx, ty = math.cos(ang), math.sin(ang)
    px, py = -ty, tx
    tip = (ax + 16 * tx, ay + 16 * ty)
    p1 = (ax - 14 * px, ay - 14 * py)
    p2 = (ax + 14 * px, ay + 14 * py)
    d.polygon([tip, p1, p2], fill=(255, 255, 255, 255))
    return im

def write_bgs():
    mapping = {
        "wx_bg_clear_day": bg_clear_day(),
        "wx_bg_clear_night": bg_clear_night(),
        "wx_bg_cloudy": bg_cloudy(night=False),
        "wx_bg_cloudy_night": bg_cloudy(night=True),
        "wx_bg_snow": bg_snow(),
        "wx_bg_aurora": bg_aurora(strength="good"),
        "wx_bg_aurora_fair": bg_aurora(strength="fair"),
        "wx_bg_aurora_good": bg_aurora(strength="good"),
        "wx_bg_aurora_great": bg_aurora(strength="great"),
    }
    for name, im in mapping.items():
        im.save(os.path.join(DRAW, name + ".png"), "PNG")
        print("bg", name, im.size)
    hour_tile().save(os.path.join(DRAW, "hour_tile.9.png"), "PNG")
    chip_snow().save(os.path.join(DRAW, "chip_snow.9.png"), "PNG")
    aurora_bar().save(os.path.join(DRAW, "aurora_bar.9.png"), "PNG")
    kp_dial(None, 192).save(os.path.join(DRAW, "kp_dial.png"), "PNG")
    save_icon("ic_refresh", ic_refresh())

def rounded(im, r):
    w, h = im.size
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w, h), radius=r, fill=255)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.paste(im, (0, 0), mask)
    return out

def load_icon(name, size):
    p = os.path.join(DRAW, name + ".png")
    im = Image.open(p).convert("RGBA")
    return im.resize((size, size), Image.Resampling.LANCZOS)

def text_size(draw, s, f):
    b = draw.textbbox((0, 0), s, font=f)
    return b[2] - b[0], b[3] - b[1]

def blit_center(dst, src, xy):
    x, y = xy
    dst.alpha_composite(src, (int(x - src.size[0] / 2), int(y - src.size[1] / 2)))

def draw_widget(kind, bg_name, temp="3°", cond="Partly Cloudy", place="Fairbanks, AK",
                hours=None, hilo="H:11°  L:0°", updated="8:55 PM", cold=False,
                coldest="Coldest: Creamer's Field −2°", out=None, size=None, icon="wx_night_sct",
                aurora=None):
    hours = hours or [("9pm", "wx_night_bkn", "8°", "", False),
                      ("10pm", "wx_night_bkn", "6°", "", False),
                      ("11pm", "wx_night_bkn", "5°", "", False),
                      ("12am", "wx_night_bkn", "4°", "", False)]
    sizes = {
        "small": (512, 512),
        "medium": (1024, 512),
        "large": (1024, 1024),
        "thin": (1024, 256),
    }
    W, H = size or sizes[kind]
    bg = Image.open(os.path.join(DRAW, bg_name + ".png")).convert("RGBA")
    # cover
    scale = max(W / bg.size[0], H / bg.size[1])
    bg = bg.resize((int(bg.size[0] * scale) + 1, int(bg.size[1] * scale) + 1), Image.Resampling.LANCZOS)
    left = (bg.size[0] - W) // 2
    top = (bg.size[1] - H) // 2
    canvas = bg.crop((left, top, left + W, top + H))
    d = ImageDraw.Draw(canvas)
    white = (255, 255, 255, 255)
    muted = (230, 240, 250, 230)
    temp_c = (126, 200, 255, 255) if cold else white
    pad = 28 if kind != "thin" else 18

    if kind == "thin":
        ico = load_icon(icon, 110)
        canvas.alpha_composite(ico, (pad, (H - 110) // 2))
        ftemp = font(84 if len(temp) > 3 else 96, True)
        d.text((pad + 120, H // 2 - 58), temp, font=ftemp, fill=temp_c)
        fplace = font(26, True)
        fcond = font(32, True)
        fhilo = font(30, True)
        d.text((pad + 340, 48), place, font=fplace, fill=muted)
        d.text((pad + 340, 90), cond, font=fcond, fill=white)
        ref = load_icon("ic_refresh", 48)
        canvas.alpha_composite(ref, (W - pad - 52, (H - 48) // 2))
        if aurora:
            short = aurora.get("outlook_short") or aurora.get("outlook") or ""
            if len(short) > 22:
                short = short.split(" · ")[0].replace("Tonight peak", "Peak")
            dial = kp_dial(aurora.get("kp"), 100)
            dx = W - pad - 52 - 300
            canvas.alpha_composite(dial, (dx, (H - 100) // 2))
            fch = font(26, True)
            fout = font(20, True)
            ch = aurora.get("chance_line") or aurora.get("chance") or "Aurora"
            d.text((dx + 108, H // 2 - 28), ch, font=fch, fill=aurora.get("chance_color") or (212, 255, 106, 255))
            if short:
                d.text((dx + 108, H // 2 + 6), short, font=fout, fill=muted)
        else:
            tw, _ = text_size(d, hilo, fhilo)
            d.text((W - pad - 70 - tw, H // 2 - 18), hilo, font=fhilo, fill=white)
    elif kind == "small":
        fplace = font(28, True)
        ftemp = font(110 if len(temp) > 3 else 140, True)
        fcond = font(32, True)
        fsub = font(24)
        d.text((pad, pad), place, font=fplace, fill=muted)
        ico = load_icon(icon, 120)
        canvas.alpha_composite(ico, (pad, 90))
        d.text((pad + 130, 90), temp, font=ftemp, fill=temp_c)
        d.text((pad, 250), cond, font=fcond, fill=white)
        d.text((pad, 300), hilo, font=font(28, True), fill=white)
        d.text((pad, H - pad - 36), updated, font=fsub, fill=muted)
    elif kind == "medium":
        fplace = font(28, True)
        ftemp = font(110 if len(temp) > 3 else 140, True)
        fcond = font(32, True)
        fsub = font(24)
        d.text((pad, pad), place, font=fplace, fill=muted)
        ico = load_icon(icon, 130)
        canvas.alpha_composite(ico, (pad, 70))
        d.text((pad + 140, 70), temp, font=ftemp, fill=temp_c)
        d.text((pad, 220), cond, font=fcond, fill=white)
        d.text((pad, 268 if aurora else 265), updated, font=fsub, fill=muted)
        # hour tiles
        tile = Image.open(os.path.join(DRAW, "hour_tile.9.png")).convert("RGBA")
        # strip 9-patch border
        th = 230 if aurora else 280
        y0 = 70 if aurora else 80
        tile = tile.crop((1, 1, tile.size[0] - 1, tile.size[1] - 1)).resize((140, th), Image.Resampling.LANCZOS)
        x0 = 430
        for i, (lab, ic, tv, pop, snow) in enumerate(hours[:4]):
            x = x0 + i * 148
            canvas.alpha_composite(tile, (x, y0))
            ft = font(22)
            fv = font(32, True)
            tw, _ = text_size(d, lab, ft)
            d.text((x + (140 - tw) / 2, y0 + 16), lab, font=ft, fill=muted)
            ii = load_icon(ic, 64)
            canvas.alpha_composite(ii, (x + 38, y0 + 52))
            tw, _ = text_size(d, tv, fv)
            d.text((x + (140 - tw) / 2, y0 + 128), tv, font=fv, fill=white)
            if pop:
                tw, _ = text_size(d, pop, font(20))
                d.text((x + (140 - tw) / 2, y0 + 175), pop, font=font(20), fill=(180, 230, 255, 255))
            if snow:
                chip = Image.open(os.path.join(DRAW, "chip_snow.9.png")).convert("RGBA")
                chip = chip.crop((1, 1, chip.size[0] - 1, chip.size[1] - 1)).resize((70, 26), Image.Resampling.LANCZOS)
                canvas.alpha_composite(chip, (x + 35, y0 + 210))
                d.text((x + 44, y0 + 212), "Snow", font=font(16, True), fill=(10, 50, 80, 255))
        ref = load_icon("ic_refresh", 48)
        canvas.alpha_composite(ref, (W - pad - 52, pad))
        if aurora:
            bar = Image.new("RGBA", (W - 2 * pad, 100), (0, 0, 0, 0))
            bd = ImageDraw.Draw(bar)
            bd.rounded_rectangle((0, 0, bar.size[0] - 1, 99), radius=20, fill=(6, 12, 20, 130))
            canvas.alpha_composite(bar, (pad, H - pad - 100))
            dial = kp_dial(aurora.get("kp"), 96)
            canvas.alpha_composite(dial, (pad + 4, H - pad - 98))
            fch = font(28, True)
            fout = font(22, True)
            ch = aurora.get("chance_line") or aurora.get("chance") or "Aurora"
            outl = aurora.get("outlook") or ""
            d.text((pad + 110, H - pad - 78), ch, font=fch, fill=aurora.get("chance_color") or (212, 255, 106, 255))
            if outl:
                d.text((pad + 110, H - pad - 44), outl, font=fout, fill=muted)
    else:  # large
        fplace = font(32, True)
        ftemp = font(120 if len(temp) > 3 else 160, True)
        fcond = font(36, True)
        fsub = font(26)
        d.text((pad, pad), place, font=fplace, fill=muted)
        ico = load_icon(icon, 150)
        canvas.alpha_composite(ico, (pad, 80))
        d.text((pad + 160, 80), temp, font=ftemp, fill=temp_c)
        d.text((pad, 260), cond, font=fcond, fill=white)
        d.text((pad, 315), hilo + "   ·   " + updated, font=fsub, fill=muted)
        ref = load_icon("ic_refresh", 52)
        canvas.alpha_composite(ref, (W - pad - 56, pad))
        tile = Image.open(os.path.join(DRAW, "hour_tile.9.png")).convert("RGBA")
        tile = tile.crop((1, 1, tile.size[0] - 1, tile.size[1] - 1)).resize((140, 300), Image.Resampling.LANCZOS)
        hrs = hours + [("1am", "wx_night_bkn", "2°", "", False), ("2am", "wx_night_bkn", "1°", "", False)]
        y0 = 400
        gap = (W - 2 * pad - 6 * 140) // 5
        for i, (lab, ic, tv, pop, snow) in enumerate(hrs[:6]):
            x = pad + i * (140 + gap)
            canvas.alpha_composite(tile, (x, y0))
            ft = font(22); fv = font(32, True)
            tw, _ = text_size(d, lab, ft)
            d.text((x + (140 - tw) / 2, y0 + 16), lab, font=ft, fill=muted)
            ii = load_icon(ic, 64)
            canvas.alpha_composite(ii, (x + 38, y0 + 55))
            tw, _ = text_size(d, tv, fv)
            d.text((x + (140 - tw) / 2, y0 + 135), tv, font=fv, fill=white)
            if pop:
                tw, _ = text_size(d, pop, font(20))
                d.text((x + (140 - tw) / 2, y0 + 185), pop, font=font(20), fill=(180, 230, 255, 255))
        if aurora:
            bar = Image.new("RGBA", (W - 2 * pad, 150), (0, 0, 0, 0))
            bd = ImageDraw.Draw(bar)
            bd.rounded_rectangle((0, 0, bar.size[0] - 1, 149), radius=22, fill=(6, 12, 20, 130))
            canvas.alpha_composite(bar, (pad, H - pad - 200))
            dial = kp_dial(aurora.get("kp"), 140)
            canvas.alpha_composite(dial, (pad + 8, H - pad - 198))
            fch = font(36, True)
            fout = font(26, True)
            ch = aurora.get("chance_line") or aurora.get("chance") or "Aurora"
            outl = aurora.get("outlook") or ""
            d.text((pad + 160, H - pad - 175), ch, font=fch, fill=aurora.get("chance_color") or (212, 255, 106, 255))
            if outl:
                d.text((pad + 160, H - pad - 128), outl, font=fout, fill=muted)
            pers = aurora.get("periods") or []
            fp = font(22, True)
            for i, (lab, val) in enumerate(pers[:5]):
                txt = f"{lab} {val}"
                d.text((pad + 160 + i * 150, H - pad - 88), txt, font=fp, fill=kp_band_color(float(val) if val else 0))
        d.text((pad, H - pad - 40), coldest, font=font(28), fill=muted)

    canvas = rounded(canvas, 48 if kind != "thin" else 40)
    # drop shadow on a slightly larger canvas for the share renders
    shadow = Image.new("RGBA", (canvas.size[0] + 40, canvas.size[1] + 40), (0, 0, 0, 0))
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 60))
    sh = rounded(sh, 48 if kind != "thin" else 40).filter(ImageFilter.GaussianBlur(8))
    shadow.alpha_composite(sh, (14, 16))
    shadow.alpha_composite(canvas, (10, 8))
    if out:
        shadow.save(out, "PNG")
        # also a tight version without extra margin for previewImage
        return canvas, shadow
    return canvas, shadow

def previews():
    # picker preview images (no extra shadow margin, standard sizes)
    specs = {
        "widget_preview_small.png": ("small", (512, 512)),
        "widget_preview_medium.png": ("medium", (512, 256)),
        "widget_preview_large.png": ("large", (512, 512)),
        "widget_preview_thin.png": ("thin", (512, 128)),
    }
    # medium preview at 512x256 is half of our 1024x512 mock — draw at 2x then scale
    for name, (kind, sz) in specs.items():
        src_sz = {"small": (512, 512), "medium": (1024, 512), "large": (1024, 1024), "thin": (1024, 256)}[kind]
        au = None if kind == "small" else {
            "kp": 4.7, "chance": "Good", "chance_line": "Tonight: Good",
            "outlook": "Tonight peak 4.7 at 6 PM · now 1.0",
            "chance_color": (212, 255, 106, 255),
            "periods": [("6 PM", "4.7"), ("9 PM", "3.3"), ("12 AM", "2.7"), ("3 AM", "2.3"), ("6 AM", "2.0")],
        }
        bg = "wx_bg_aurora_good" if kind != "small" else "wx_bg_cloudy_night"
        # preview is a picker thumbnail — use night sky with the new aurora bar
        canvas, _ = draw_widget(kind, bg, size=src_sz, aurora=au, temp="1°", cond="Mostly Clear")
        canvas = canvas.resize(sz, Image.Resampling.LANCZOS)
        canvas.save(os.path.join(DRAW, name), "PNG")
        print("preview", name, sz)

def renders():
    hours = [("9pm", "wx_night_bkn", "8°", "", False),
             ("10pm", "wx_night_bkn", "6°", "", False),
             ("11pm", "wx_night_bkn", "5°", "", False),
             ("12am", "wx_night_bkn", "4°", "", False)]
    strong = {
        "kp": 5.3, "chance": "Great", "chance_line": "Great now",
        "outlook": "Tonight peak 5.3 at 9 PM · now 5.3",
        "chance_color": (255, 154, 227, 255),
        "periods": [("9 PM", "5.3"), ("12 AM", "4.7"), ("3 AM", "3.7"), ("6 AM", "3.0"), ("9 AM", "2.3")],
    }
    quiet = {
        "kp": 1.0, "chance": "Good", "chance_line": "Tonight: Good",
        "outlook": "Tonight peak 4.7 at 6 PM · now 1.0",
        "chance_color": (212, 255, 106, 255),
        "periods": [("9 AM", "4.0"), ("12 PM", "4.7"), ("3 PM", "3.3"), ("6 PM", "4.7"), ("9 PM", "3.0")],
    }
    hours_q = [("9am", "wx_night_few", "1°", "", False),
               ("10am", "wx_day_few", "3°", "", False),
               ("11am", "wx_day_sct", "6°", "", False),
               ("12pm", "wx_day_sct", "8°", "", False)]
    # after: strong-aurora night, quiet night, and 4x1
    _, sh = draw_widget("medium", "wx_bg_aurora_great", temp="3°", cond="Partly Cloudy",
                        hours=hours, updated="9:10 PM", aurora=strong,
                        out=os.path.join(REND, "widget-aurora-strong.png"))
    print("render widget-aurora-strong.png", sh.size)
    _, sh = draw_widget("medium", "wx_bg_cloudy_night", temp="1°", cond="Mostly Clear",
                        hours=hours_q, updated="8:28 AM", aurora=quiet, icon="wx_night_few",
                        out=os.path.join(REND, "widget-aurora-quiet.png"))
    print("render widget-aurora-quiet.png", sh.size)
    _, sh = draw_widget("thin", "wx_bg_aurora_great", temp="3°", cond="Partly Cloudy",
                        updated="9:10 PM", aurora=strong,
                        out=os.path.join(REND, "widget-4x1.png"))
    print("render widget-4x1.png", sh.size)
    _, sh = draw_widget("thin", "wx_bg_aurora_great", temp="3°", cond="Partly Cloudy",
                        updated="9:10 PM", aurora=strong,
                        out=os.path.join(REND, "widget-4x1-aurora-strong.png"))
    _, sh = draw_widget("thin", "wx_bg_cloudy_night", temp="1°", cond="Mostly Clear",
                        updated="8:28 AM", aurora=quiet, icon="wx_night_few",
                        out=os.path.join(REND, "widget-4x1-aurora-quiet.png"))
    _, sh = draw_widget("large", "wx_bg_aurora_great", temp="3°", cond="Partly Cloudy",
                        hours=hours, updated="9:10 PM", aurora=strong,
                        out=os.path.join(REND, "widget-large.png"))
    print("render widget-large.png", sh.size)
    _, sh = draw_widget("medium", "wx_bg_aurora_great", temp="3°", cond="Partly Cloudy",
                        hours=hours, updated="9:10 PM", aurora=strong,
                        out=os.path.join(REND, "widget-medium.png"))
    # keep other condition variants current
    _, sh = draw_widget("small", "wx_bg_cloudy_night", temp="3°", cond="Partly Cloudy",
                        hours=hours, updated="8:55 PM", out=os.path.join(REND, "widget-small.png"))
    _, sh = draw_widget("medium", "wx_bg_aurora_good", temp="3°", cond="Partly Cloudy",
                        hours=hours, updated="8:55 PM", aurora=quiet,
                        out=os.path.join(REND, "widget-medium-aurora.png"))
    _, sh = draw_widget("medium", "wx_bg_snow", temp="−11°", cond="Light Snow", icon="wx_night_snow",
                        hours=[("9pm", "wx_night_snow", "−10°", "40%", True),
                               ("10pm", "wx_night_snow", "−12°", "50%", True),
                               ("11pm", "wx_night_snow", "−13°", "40%", True),
                               ("12am", "wx_night_bkn", "−14°", "", False)],
                        cold=True, updated="8:55 PM",
                        out=os.path.join(REND, "widget-medium-snow.png"))
    _, sh = draw_widget("medium", "wx_bg_clear_day", temp="18°", cond="Sunny", icon="wx_day_skc",
                        hours=[("10am", "wx_day_skc", "16°", "", False),
                               ("11am", "wx_day_skc", "18°", "", False),
                               ("12pm", "wx_day_few", "20°", "", False),
                               ("1pm", "wx_day_few", "21°", "", False)],
                        updated="10:04 AM",
                        out=os.path.join(REND, "widget-medium-clear-day.png"))

def main():
    for name, fn in ICONS.items():
        save_icon(name, fn())
    print("icons", len(ICONS))
    write_bgs()
    previews()
    renders()
    print("done")

if __name__ == "__main__":
    main()
