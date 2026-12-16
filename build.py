#!/usr/bin/env python3
"""X header banner builder.

Reads layout.json (what to draw) and zones.json (where the X app's UI covers
the banner), renders output/banner_3000x1200.png and output/banner_1500x600.png,
then writes previews and prints placement warnings. All coordinates are
1500x600 design units, X's 5:2 banner size.

Run:  python3 build.py            (uses layout.json)
      python3 build.py my.json    (uses another layout file)
"""
import json, math, os, re, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps, ImageEnhance

ROOT = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(ROOT, "art")
OUT = os.path.join(ROOT, "output")
FONTS = {
    "bold": os.path.join(ROOT, "fonts", "NimbusSans-Bold.otf"),
    "regular": os.path.join(ROOT, "fonts", "NimbusSans-Regular.otf"),
}
ID_RE = re.compile(r"^\d{2}_[a-z0-9]+_[a-z0-9-]+$")

# ---------------------------------------------------------------- helpers
def color(c, default="#000000"):
    """'#RRGGBB' or '#RRGGBBAA' -> RGBA tuple."""
    c = (c or default).lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    r, g, b = int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)
    a = int(c[6:8], 16) if len(c) == 8 else 255
    return (r, g, b, a)

def smooth(v):
    v = np.clip(v, 0, 1)
    return v * v * (3 - 2 * v)

def sides(v):
    """Number -> same on all sides; dict -> per side."""
    if isinstance(v, (int, float)):
        return {k: float(v) for k in ("left", "right", "top", "bottom")}
    v = v or {}
    return {k: float(v.get(k, 0)) for k in ("left", "right", "top", "bottom")}

def anchor_topleft(x, y, w, h, anchor):
    """Turn (x, y) + anchor ('tl','tc','tr','ml','mc','mr','bl','bc','br') into the box's top-left."""
    a = (anchor or "tl").lower()
    v, hz = (a[0], a[1]) if len(a) == 2 else ("t", "l")
    ox = {"l": 0, "c": w / 2, "r": w}.get(hz, 0)
    oy = {"t": 0, "m": h / 2, "b": h}.get(v, 0)
    return x - ox, y - oy

def feather_alpha(w, h, f):
    """Alpha array (h, w) that ramps from 0 at each edge to 1 over f[side] px."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    a = np.ones((h, w), np.float32)
    if f["left"] > 0:   a = np.minimum(a, smooth(xx / f["left"]))
    if f["right"] > 0:  a = np.minimum(a, smooth((w - 1 - xx) / f["right"]))
    if f["top"] > 0:    a = np.minimum(a, smooth(yy / f["top"]))
    if f["bottom"] > 0: a = np.minimum(a, smooth((h - 1 - yy) / f["bottom"]))
    return a

def mul_alpha(im, a):
    """Multiply an RGBA image's alpha by array a (0..1)."""
    al = np.asarray(im.split()[3], np.float32) / 255.0 * a
    im.putalpha(Image.fromarray(np.clip(al * 255, 0, 255).astype(np.uint8), "L"))
    return im

def cover(im, w, h, fx=0.5, fy=0.5):
    r = max(w / im.width, h / im.height)
    im = im.resize((max(1, math.ceil(im.width * r)), max(1, math.ceil(im.height * r))), Image.LANCZOS)
    x = int((im.width - w) * fx); y = int((im.height - h) * fy)
    return im.crop((x, y, x + w, y + h))

def contain(im, w, h, fx=0.5, fy=0.5):
    r = min(w / im.width, h / im.height)
    im = im.resize((max(1, round(im.width * r)), max(1, round(im.height * r))), Image.LANCZOS)
    t = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    t.paste(im, (int((w - im.width) * fx), int((h - im.height) * fy)))
    return t

# ---------------------------------------------------------------- renderer
class Banner:
    def __init__(self, layout, zones):
        self.L, self.Z = layout, zones
        cv = layout.get("canvas", {})
        self.DW, self.DH = cv.get("w", 1500), cv.get("h", 600)
        self.S = cv.get("scale", 2)
        self.W, self.H = int(self.DW * self.S), int(self.DH * self.S)
        self.text_boxes = []   # (id, x0, y0, x1, y1) in design units
        self.skipped = []
        self.warnings = []

    def font(self, kind, size):
        return ImageFont.truetype(FONTS.get(kind or "bold", FONTS["bold"]), max(1, int(round(size * self.S))))

    def paste(self, base, tile, x, y, L):
        """Rotate, fade by opacity, add shadow and composite a tile whose top-left is (x, y) in px."""
        rot = float(L.get("rotate", 0) or 0)
        if rot:
            cx, cy = x + tile.width / 2, y + tile.height / 2
            tile = tile.rotate(rot, resample=Image.BICUBIC, expand=True)
            x, y = cx - tile.width / 2, cy - tile.height / 2
        op = float(L.get("opacity", 1) if L.get("opacity") is not None else 1)
        if op < 1:
            tile = mul_alpha(tile, op)
        x, y = int(round(x)), int(round(y))
        sh = L.get("shadow")
        if sh:
            sh = {} if sh is True else sh
            off = sh.get("offset", [8, 8]); off = [off, off] if isinstance(off, (int, float)) else off
            blur = sh.get("blur", 10) * self.S; pad = int(blur * 3)
            a = tile.split()[3].point(lambda v, o=sh.get("opacity", 0.6): int(v * o))
            s = Image.new("RGBA", (tile.width + 2 * pad, tile.height + 2 * pad), color(sh.get("color", "#000000"))[:3] + (0,))
            m = Image.new("L", s.size, 0); m.paste(a, (pad, pad)); s.putalpha(m.filter(ImageFilter.GaussianBlur(blur)))
            self._composite(base, s, x - pad + int(off[0] * self.S), y - pad + int(off[1] * self.S))
        self._composite(base, tile, x, y)

    def _composite(self, base, tile, x, y):
        layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
        layer.paste(tile, (x, y))  # paste clips anything off-canvas
        base.alpha_composite(layer)

    # ---- background
    def background(self):
        bg = self.L.get("background", {})
        base = Image.new("RGBA", (self.W, self.H), color(bg.get("color", "#151418")))
        tx = bg.get("texture")
        if tx and tx.get("src"):
            p = os.path.join(ART, tx["src"])
            if os.path.exists(p):
                fx, fy = tx.get("focus", [0.5, 0.5])
                g = ImageOps.autocontrast(cover(Image.open(p).convert("L"), self.W, self.H, fx, fy), cutoff=1)
                t = ImageOps.colorize(g, color(bg.get("color", "#151418"))[:3], color(tx.get("tint", "#2E3446"))[:3]).convert("RGBA")
                t.putalpha(int(255 * float(tx.get("opacity", 0.4))))
                base.alpha_composite(t)
            else:
                self.skipped.append(("background.texture", tx["src"]))
        grain = float(bg.get("grain", 0) or 0)
        if grain or bg.get("scanlines"):
            arr = np.asarray(base).astype(np.int16)
            if grain:
                n = np.random.default_rng(7).normal(0, grain, (self.H, self.W)).astype(np.int16)
                arr[..., :3] += n[..., None]
            if bg.get("scanlines"):
                arr[:: 3 * self.S, :, :3] -= 6
            base = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
        return base

    # ---- layer types
    def box_px(self, L, w, h):
        x, y = anchor_topleft(float(L.get("x", 0)), float(L.get("y", 0)), w, h, L.get("anchor"))
        return x * self.S, y * self.S

    def image(self, base, L):
        src = L.get("src")
        p = os.path.join(ART, src) if src else None
        if not p or not os.path.exists(p):
            self.skipped.append((L.get("id"), src))
            return
        w, h = float(L.get("w", 300)), float(L.get("h", 300))
        pw, ph = max(1, int(round(w * self.S))), max(1, int(round(h * self.S)))
        im = Image.open(p)
        im = ImageOps.exif_transpose(im).convert("RGB")
        adj = L.get("adjust") or {}
        if adj.get("saturation", 1) != 1: im = ImageEnhance.Color(im).enhance(adj["saturation"])
        if adj.get("contrast", 1) != 1:   im = ImageEnhance.Contrast(im).enhance(adj["contrast"])
        if adj.get("brightness", 1) != 1: im = ImageEnhance.Brightness(im).enhance(adj["brightness"])
        fx, fy = L.get("focus", [0.5, 0.5])
        if L.get("fit", "cover") == "contain":
            tile = contain(im.convert("RGBA"), pw, ph, fx, fy)
        else:
            tile = cover(im, pw, ph, fx, fy).convert("RGBA")
        r = float(L.get("radius", 0) or 0) * self.S
        if r:
            m = Image.new("L", (pw, ph), 0)
            ImageDraw.Draw(m).rounded_rectangle([0, 0, pw - 1, ph - 1], r, fill=255)
            tile.putalpha(Image.fromarray(np.minimum(np.asarray(tile.split()[3]), np.asarray(m))))
        b = L.get("border")
        if b and float(b.get("width", 0)) > 0:
            ImageDraw.Draw(tile).rounded_rectangle([0, 0, pw - 1, ph - 1], r, outline=color(b.get("color", "#FFFFFF")),
                                                   width=max(1, int(b["width"] * self.S)))
        f = sides(L.get("fade"))
        if any(f.values()):
            tile = mul_alpha(tile, feather_alpha(pw, ph, {k: v * self.S for k, v in f.items()}))
        x, y = self.box_px(L, w, h)
        self.paste(base, tile, x, y, L)

    def shape(self, base, L):
        w, h = float(L.get("w", 20)), float(L.get("h", 20))
        pw, ph = max(1, int(round(w * self.S))), max(1, int(round(h * self.S)))
        M = 4  # supersample for smooth edges
        t = Image.new("RGBA", (pw * M, ph * M), (0, 0, 0, 0)); d = ImageDraw.Draw(t)
        fill = color(L["fill"]) if L.get("fill") else None
        ol = L.get("outline") or {}
        oc = color(ol["color"]) if ol.get("color") else None
        ow = int(float(ol.get("width", 0)) * self.S * M)
        box = [0, 0, pw * M - 1, ph * M - 1]
        kind = L.get("shape", "rect")
        if kind == "ellipse":
            d.ellipse(box, fill=fill, outline=oc, width=ow or 1)
        elif kind == "line":
            d.line([(0, ph * M / 2), (pw * M, ph * M / 2)], fill=fill or oc, width=ph * M)
        elif kind == "rounded" or L.get("radius"):
            d.rounded_rectangle(box, float(L.get("radius", 12)) * self.S * M, fill=fill, outline=oc, width=ow or 1)
        else:
            d.rectangle(box, fill=fill, outline=oc, width=ow or 1)
        if not oc and kind != "line":
            pass
        tile = t.resize((pw, ph), Image.LANCZOS)
        x, y = self.box_px(L, w, h)
        self.paste(base, tile, x, y, L)

    def scrim(self, base, L):
        w, h = float(L.get("w", 600)), float(L.get("h", 500))
        pw, ph = max(1, int(round(w * self.S))), max(1, int(round(h * self.S)))
        f = {k: v * self.S for k, v in sides(L.get("feather", 80)).items()}
        a = feather_alpha(pw, ph, f) * float(L.get("opacity", 0.75))
        tile = Image.new("RGBA", (pw, ph), color(L.get("color", "#000000"))[:3] + (0,))
        tile.putalpha(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), "L"))
        x, y = self.box_px(L, w, h)
        Lx = dict(L); Lx["opacity"] = 1  # opacity already applied
        self.paste(base, tile, x, y, Lx)

    def text(self, base, L):
        txt = str(L.get("text", ""))
        if not txt:
            return
        size = float(L.get("size", 32))
        sup = L.get("superscript") or ""
        maxw = float(L.get("w", 0) or 0)
        probe = ImageDraw.Draw(Image.new("L", (1, 1)))
        multiline = "\n" in txt
        spacing = float(L.get("line_spacing", 4))
        while True:
            f = self.font(L.get("font"), size)
            if multiline:
                bb = probe.multiline_textbbox((0, 0), txt, font=f, anchor="la", align=L.get("align", "center"),
                                              spacing=spacing * self.S)
                sb = None
            else:
                bb = probe.textbbox((0, 0), txt, font=f, anchor="ls")
                sb = None
                if sup:
                    fs = self.font(L.get("font"), size * float(L.get("superscript_scale", 0.33)))
                    cap = probe.textbbox((0, 0), "H", font=f, anchor="ls")[1]   # negative: cap height above baseline
                    gap = size * 0.05 * self.S
                    sx = bb[2] + gap
                    s_bb = probe.textbbox((sx, cap), sup, font=fs, anchor="lt")
                    sb = (sx, cap, fs, s_bb)
                    bb = (bb[0], min(bb[1], s_bb[1]), max(bb[2], s_bb[2]), bb[3])
            width = (bb[2] - bb[0]) / self.S
            if not maxw or width <= maxw or size <= 6:
                break
            size *= 0.97
        if maxw and size < float(L.get("size", 32)) - 0.01:
            print(f"  [fit]  {L.get('id')}: shrunk from {L.get('size')} to {size:.1f} pt to fit w={maxw:g}")
        pad = int(4 * self.S)
        tw, th = int(bb[2] - bb[0]) + 2 * pad, int(bb[3] - bb[1]) + 2 * pad
        tile = Image.new("RGBA", (tw, th), (0, 0, 0, 0)); d = ImageDraw.Draw(tile)
        ox, oy = pad - bb[0], pad - bb[1]
        fill = color(L.get("color", "#FFFFFF"))
        if multiline:
            d.multiline_text((ox, oy), txt, font=f, fill=fill, anchor="la", align=L.get("align", "center"),
                             spacing=spacing * self.S)
        else:
            d.text((ox, oy), txt, font=f, fill=fill, anchor="ls")
            if sb:
                d.text((ox + sb[0], oy + sb[1]), sup, font=sb[2], fill=fill, anchor="lt")
        # place by the ink box (bb), not the padded tile
        iw, ih = (bb[2] - bb[0]) / self.S, (bb[3] - bb[1]) / self.S
        x0, y0 = anchor_topleft(float(L.get("x", 0)), float(L.get("y", 0)), iw, ih, L.get("anchor", "tc"))
        self.text_boxes.append((L.get("id"), x0, y0, x0 + iw, y0 + ih))
        self.paste(base, tile, x0 * self.S - pad, y0 * self.S - pad, L)

    # ---- run
    def render(self):
        base = self.background()
        seen, last = set(), -1
        for L in self.L.get("layers", []):
            lid = L.get("id", "?")
            if lid in seen: self.warnings.append(f"duplicate layer id '{lid}'")
            seen.add(lid)
            if not ID_RE.match(lid):
                self.warnings.append(f"layer id '{lid}' doesn't follow NN_role_slot (e.g. 20_photo_left)")
            else:
                n = int(lid[:2])
                if n < last: self.warnings.append(f"layer '{lid}' is listed after a higher number; it still draws in list order")
                last = max(last, n)
            if L.get("visible", True) is False:
                continue
            t = L.get("type")
            fn = {"image": self.image, "text": self.text, "shape": self.shape, "scrim": self.scrim}.get(t)
            if not fn:
                self.warnings.append(f"layer '{lid}' has unknown type '{t}'")
                continue
            fn(base, L)
        return base.convert("RGB")

# ---------------------------------------------------------------- checks
def overlaps(a, b):
    return a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1]

def rect(z):
    return (z["x0"], z["y0"], z["x1"], z["y1"])

def box_hits(box, z):
    return overlaps(box, rect(z))


def rounded_hits(box, z):
    """Box overlap with a rounded rectangle (radius z['radius'])."""
    x0, y0, x1, y1 = rect(z)
    if not overlaps(box, (x0, y0, x1, y1)):
        return False
    r = float(z.get("radius", 0) or 0)
    if r <= 0:
        return True
    # corners: check the box against each corner circle's outside
    inner = [(x0 + r, y0, x1 - r, y1), (x0, y0 + r, x1, y1 - r)]
    if any(overlaps(box, b) for b in inner):
        return True
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
        nx, ny = min(max(cx, box[0]), box[2]), min(max(cy, box[1]), box[3])
        if (nx - cx) ** 2 + (ny - cy) ** 2 < r * r:
            return True
    return False


def inside(b, s):
    return b[0] >= s["x0"] and b[1] >= s["y0"] and b[2] <= s["x1"] and b[3] <= s["y1"]


def check_text(boxes, Z):
    """Returns (warnings, notes)."""
    sb, sl = Z["safe_box"], Z.get("safe_lower")
    ph = Z["phone"]; out, notes = [], []
    keepouts = [("status bar", rect(ph["status_bar"]))]
    keepouts += [(f"{k} button" + (" pill" if k == "right" else ""), rect(v)) for k, v in ph["buttons"].items()]
    for lid, x0, y0, x1, y1 in boxes:
        b = (x0, y0, x1, y1)
        if not inside(b, sb):
            if sl and inside(b, sl):
                notes.append(f"text '{lid}' is in the lower safe area (x {sl['x0']}-{sl['x1']}, y {sl['y0']}-{sl['y1']}), "
                             "outside the main safe box; fine for secondary text")
            else:
                out.append(f"text '{lid}' box x {x0:.0f}-{x1:.0f}, y {y0:.0f}-{y1:.0f} is outside the safe box "
                           f"x {sb['x0']}-{sb['x1']}, y {sb['y0']}-{sb['y1']}")
        for name, z in keepouts:
            if overlaps(b, z): out.append(f"text '{lid}' overlaps the {name}")
        if rounded_hits(b, ph["avatar"]): out.append(f"text '{lid}' sits under the profile picture")
    return out, notes


# ---------------------------------------------------------------- previews
def pfont(size):
    return ImageFont.truetype(FONTS["bold"], size)


def dashed(d, pts, fill, width=3, dash=12, gap=8, closed=False):
    """Dashed polyline through pts."""
    pts = list(pts) + ([pts[0]] if closed else [])
    segs = []
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        L = math.hypot(bx - ax, by - ay)
        segs.append((ax, ay, bx, by, L))
    t = 0.0  # distance along the whole path, so dashes continue around corners
    for ax, ay, bx, by, L in segs:
        if L == 0:
            continue
        s = 0.0
        while s < L:
            phase = (t + s) % (dash + gap)
            step = min(L - s, (dash - phase) if phase < dash else (dash + gap - phase))
            if phase < dash:
                e = s + step
                d.line([(ax + (bx - ax) * s / L, ay + (by - ay) * s / L),
                        (ax + (bx - ax) * e / L, ay + (by - ay) * e / L)], fill=fill, width=width)
            s += step
        t += L


def rrect_points(box, r, n=16):
    x0, y0, x1, y1 = box
    r = max(0, min(r, (x1 - x0) / 2, (y1 - y0) / 2))
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def draw_zones(base, Z, labels=True):
    """Overlay the 5:2 zones on an RGBA banner. Returns the composited RGBA image."""
    W, H = base.size
    o = Image.new("RGBA", base.size, (0, 0, 0, 0)); d = ImageDraw.Draw(o)
    ph, sb, sl = Z["phone"], Z["safe_box"], Z.get("safe_lower")
    st = ph["status_bar"]
    d.rectangle((0, 0, W, st["y1"]), fill=(255, 0, 255, 55))
    d.line((0, st["y1"], W, st["y1"]), fill=(255, 0, 255, 230), width=2)
    f = pfont(34)
    d.text(((ph["clock"]["x0"] + ph["clock"]["x1"]) / 2, (ph["clock"]["y0"] + ph["clock"]["y1"]) / 2), "9:41",
           font=pfont(40), fill=(255, 0, 255, 230), anchor="mm")
    sg = ph["signals"]; cy = (sg["y0"] + sg["y1"]) / 2
    for k in range(4):  # signal bars
        x = sg["x0"] + k * 14; h = 12 + k * 9
        d.rounded_rectangle((x, cy + 22 - h, x + 9, cy + 22), 3, fill=(255, 0, 255, 230))
    wx = sg["x0"] + 70  # wi-fi
    for k, rr in enumerate((30, 20, 10)):
        d.arc((wx - rr, cy - rr + 12, wx + rr, cy + rr + 12), 215, 325, fill=(255, 0, 255, 230), width=6)
    bx0 = sg["x1"] - 62  # battery
    d.rounded_rectangle((bx0, cy - 15, sg["x1"] - 6, cy + 15), 7, outline=(255, 0, 255, 230), width=4)
    d.rectangle((sg["x1"] - 4, cy - 6, sg["x1"], cy + 6), fill=(255, 0, 255, 230))
    pink = (255, 60, 200, 255)
    b = ph["buttons"]["back"]
    dashed(d, rrect_points(rect(b), (b["x1"] - b["x0"]) / 2), pink, 4, closed=True)
    p = ph["buttons"]["right"]
    dashed(d, rrect_points(rect(p), (p["y1"] - p["y0"]) / 2), pink, 4, closed=True)
    av = ph["avatar"]
    dashed(d, rrect_points(rect(av), av.get("radius", 0)), (255, 140, 40, 255), 4, closed=True)
    if sl:
        d.rectangle(rect(sl), outline=(80, 170, 255, 255), width=3)
    d.rectangle(rect(sb), outline=(0, 255, 120, 255), width=3)
    out = Image.alpha_composite(base, o)
    if labels:
        g = ImageDraw.Draw(out); lf = pfont(18)
        def lab(t, xy, col, anchor="lm"):
            g.text(xy, t, font=lf, fill=col, anchor=anchor, stroke_width=3, stroke_fill=(0, 0, 0, 200))
        lab(f"keep below y {sb['y0']} (status bar above)", (8, st["y1"] + 8), (255, 120, 255), "lt")
        lab("back", ((b["x0"] + b["x1"]) / 2, b["y1"] + 16), pink, "mm")
        lab("right button pill", ((p["x0"] + p["x1"]) / 2, p["y1"] + 16), pink, "mm")
        lab("profile picture", ((av["x0"] + av["x1"]) / 2, av["y0"] + 70), (255, 160, 60), "mm")
        lab("safe box", (sb["x0"] + 8, sb["y0"] + 6), (0, 255, 120), "lt")
        if sl:
            lab("lower safe area", (sl["x1"] - 8, sl["y1"] - 6), (110, 190, 255), "rb")
    return out


def preview_phone(small, Z):
    out = draw_zones(small.convert("RGBA"), Z).convert("RGB")
    c = Image.new("RGB", (1500, 600 + 100), (235, 235, 238)); c.paste(out, (0, 50)); g = ImageDraw.Draw(c)
    g.text((10, 12), "X 5:2 banner with the phone UI from X's template: magenta = status bar, pink = buttons, orange = profile picture, "
           "green = safe box, blue = lower safe area",
           font=pfont(19), fill=(20, 20, 20))
    g.text((10, 600 + 50 + 14), "The full width is visible: X's 5:2 banner has no side crop. The same zones apply on iOS, Android and web.",
           font=pfont(18), fill=(90, 90, 90))
    return c


def preview_desktop(small, Z):
    im = small.convert("RGBA"); o = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(o)
    av = Z["phone"]["avatar"]; sb = Z["safe_box"]
    d.rounded_rectangle(rect(av), av.get("radius", 0), fill=(255, 40, 40, 60), outline=(255, 40, 40, 255), width=4)
    d.rectangle(rect(sb), outline=(0, 220, 110, 255), width=3)
    out = Image.alpha_composite(im, o).convert("RGB")
    c = Image.new("RGB", (1500, 600 + 50 + 260), (235, 235, 238)); c.paste(out, (0, 50)); g = ImageDraw.Draw(c)
    g.text((10, 12), "Desktop (x.com), 5:2 - red = profile picture overlap, green = safe box. Simulated profile photo below.",
           font=pfont(20), fill=(20, 20, 20))
    # mock profile photo and page below the banner
    g.rectangle((0, 650, 1499, 909), fill=(255, 255, 255))
    g.rounded_rectangle((av["x0"], av["y0"] + 50, av["x1"], av["y1"] + 50), av.get("radius", 0), fill=(205, 205, 210), outline=(255, 40, 40), width=5)
    g.text(((av["x0"] + av["x1"]) / 2, 790), "profile\npicture", font=pfont(22), fill=(90, 90, 90), anchor="mm", align="center")
    return c


def preview_safezones(small, Z):
    PAD, TOP, LEG = 60, 70, 420
    W, H = 1500, 600
    c = Image.new("RGB", (W + 2 * PAD + LEG, H + TOP + 470), (235, 235, 238))
    ov = draw_zones(small.convert("RGBA"), Z, labels=False).convert("RGB")
    c.paste(ov, (PAD, TOP))
    g = ImageDraw.Draw(c)
    g.rectangle((PAD - 2, TOP - 2, PAD + W + 1, TOP + H + 1), outline=(0, 0, 0), width=2)
    g.text((PAD, 18), "X 5:2 banner zones (1500x600 units). Keep every essential inside the green safe box.", font=pfont(24), fill=(20, 20, 20))
    ph, sb, sl = Z["phone"], Z["safe_box"], Z.get("safe_lower")
    legend = [
        ("Status bar (to y %d)" % ph["status_bar"]["y1"], (255, 0, 255)),
        ("Back button", (255, 60, 200)),
        ("Right button pill", (255, 60, 200)),
        ("Profile picture", (255, 140, 40)),
        ("Safe box for essentials", (0, 220, 110)),
        ("Lower safe area (secondary)", (80, 170, 255)),
    ]
    lx, ly = PAD + W + 30, TOP
    for i, (name, col) in enumerate(legend):
        g.rectangle((lx, ly + i * 44, lx + 28, ly + i * 44 + 28), fill=col, outline=(0, 0, 0))
        g.text((lx + 40, ly + i * 44 + 3), name, font=pfont(19), fill=(20, 20, 20))
    b, p, av = ph["buttons"]["back"], ph["buttons"]["right"], ph["avatar"]
    lines = [
        f"Safe box: x {sb['x0']}-{sb['x1']}, y {sb['y0']}-{sb['y1']}" + (f"    Lower safe area: x {sl['x0']}-{sl['x1']}, y {sl['y0']}-{sl['y1']}" if sl else ""),
        f"Status bar: y 0-{ph['status_bar']['y1']}, full width. Back button: x {b['x0']}-{b['x1']}, y {b['y0']}-{b['y1']}.",
        f"Right pill: x {p['x0']}-{p['x1']}, y {p['y0']}-{p['y1']}. Profile picture: x {av['x0']}-{av['x1']}, from y {av['y0']} down.",
        "Full width visible (no side crop). Zones from X's official 5:2 template.",
    ]
    y0 = TOP + H + 20
    for i, t in enumerate(lines):
        g.text((PAD, y0 + i * 32), t, font=pfont(20), fill=(30, 30, 30))
    g.text((PAD, y0 + 4 * 32 + 14), "600 px wide (roughly how big the header looks on desktop):", font=pfont(20), fill=(30, 30, 30))
    c.paste(small.resize((600, 240), Image.LANCZOS), (PAD + 760, y0 + 4 * 32 + 46))
    return c


# ---------------------------------------------------------------- main
def main():
    lay_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "layout.json")
    with open(lay_path) as fh: layout = json.load(fh)
    with open(os.path.join(ROOT, "zones.json")) as fh: zones = json.load(fh)
    os.makedirs(OUT, exist_ok=True)
    print(f"Building from {os.path.relpath(lay_path, ROOT) if os.path.dirname(os.path.abspath(lay_path)) == ROOT else lay_path}")
    B = Banner(layout, zones)
    if (B.DW, B.DH) != (zones["canvas"]["w"], zones["canvas"]["h"]):
        print(f"  [warn] layout canvas {B.DW}x{B.DH} differs from zones.json canvas {zones['canvas']['w']}x{zones['canvas']['h']}")
    if abs(B.DW / B.DH - 2.5) > 0.01:
        print(f"  [warn] canvas {B.DW}x{B.DH} is not 5:2; X banners are 1500x600 (5:2)")
    big = B.render()
    n2, n1 = f"banner_{B.W}x{B.H}.png", f"banner_{B.DW}x{B.DH}.png"
    big.save(os.path.join(OUT, n2), optimize=True)
    small = big.resize((B.DW, B.DH), Image.LANCZOS)
    small.save(os.path.join(OUT, n1), optimize=True)
    preview_phone(small, zones).save(os.path.join(OUT, "preview_phone.png"))
    preview_desktop(small, zones).save(os.path.join(OUT, "preview_desktop.png"))
    small.resize((600, round(600 * B.DH / B.DW)), Image.LANCZOS).save(os.path.join(OUT, "preview_600w.png"))
    preview_safezones(small, zones).save(os.path.join(OUT, "preview_safezones.png"))
    for old in ("preview_iphone.png", "preview_android.png"):
        q = os.path.join(OUT, old)
        if os.path.exists(q): os.remove(q)
    for lid, src in B.skipped:
        print(f"  [skip] {lid}: add art/{src} to show this layer")
    zw, notes = check_text(B.text_boxes, zones)
    warns = B.warnings + zw
    for w in warns:
        print(f"  [warn] {w}")
    for n in notes:
        print(f"  [note] {n}")
    print(f"Wrote output/{n2} (upload this), output/{n1} and 4 previews.")
    print("All text inside the safe box and clear of every zone." if not warns else f"{len(warns)} warning(s) above.")


if __name__ == "__main__":
    main()
