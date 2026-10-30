#!/usr/bin/env python3
"""X header banner builder.

Reads layout.json (what to draw) and zones.json (where phone and desktop UI
covers the banner), renders output/banner_3000x1000.png and
output/banner_1500x500.png, then writes crop previews and prints placement
warnings. All coordinates are 1500x500 design units.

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
        self.DW, self.DH = cv.get("w", 1500), cv.get("h", 500)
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

def circle_hits(box, z):
    cx, cy, r = (z["x0"] + z["x1"]) / 2, (z["y0"] + z["y1"]) / 2, (z["x1"] - z["x0"]) / 2
    nx, ny = min(max(cx, box[0]), box[2]), min(max(cy, box[1]), box[3])
    return (nx - cx) ** 2 + (ny - cy) ** 2 < r * r

def check_text(boxes, Z):
    sb = Z["safe_box"]; out = []
    ip, an, dk = Z["iphone"], Z["android"], Z["desktop"]
    keepouts = [("iPhone status bar", rect(ip["status_bar"])), ("Dynamic Island", rect(ip["dynamic_island"]))]
    keepouts += [(f"iPhone {k} button", rect(v)) for k, v in ip["buttons"].items()]
    keepouts += [("Android top band (est.)", rect(an["top_band"])), ("Android punch-hole (est.)", rect(an["punch_hole"]))]
    for lid, x0, y0, x1, y1 in boxes:
        b = (x0, y0, x1, y1)
        if x0 < sb["x0"] or y0 < sb["y0"] or x1 > sb["x1"] or y1 > sb["y1"]:
            out.append(f"text '{lid}' box x {x0:.0f}-{x1:.0f}, y {y0:.0f}-{y1:.0f} is outside the safe box "
                       f"x {sb['x0']}-{sb['x1']}, y {sb['y0']}-{sb['y1']}")
        for name, z in keepouts:
            if overlaps(b, z): out.append(f"text '{lid}' overlaps {name}")
        if b[0] < ip["visible_x"][0] or b[2] > ip["visible_x"][1]:
            out.append(f"text '{lid}' is cut off by the iPhone side crop")
        if circle_hits(b, ip["avatar"]): out.append(f"text '{lid}' sits under the iPhone profile photo")
        if circle_hits(b, dk["avatar"]): out.append(f"text '{lid}' sits under the desktop profile photo (est.)")
    return out

# ---------------------------------------------------------------- previews
def pfont(size):
    return ImageFont.truetype(FONTS["bold"], size)

def preview_desktop(small, Z):
    im = small.convert("RGBA"); o = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(o)
    a = Z["desktop"]["avatar"]; t = Z["desktop"]["edge_trim"]
    d.ellipse(rect(a), fill=(255, 0, 0, 60), outline=(255, 40, 40, 255), width=4)
    d.rectangle((0, 0, 1499, t["top"]), fill=(255, 255, 255, 28))
    d.rectangle((0, 500 - t["bottom"], 1499, 499), fill=(255, 255, 255, 28))
    out = Image.alpha_composite(im, o).convert("RGB")
    c = Image.new("RGB", (1500, 640), (235, 235, 238)); c.paste(out, (0, 50)); g = ImageDraw.Draw(c)
    g.text((10, 12), "Desktop (x.com) - red = profile photo overlap (estimate). Light bands = up to 54 px trimmed at some window widths.",
           font=pfont(20), fill=(20, 20, 20))
    g.ellipse((a["x0"], a["y0"] + 50, a["x1"], a["y1"] + 50), fill=(200, 200, 200), outline=(255, 40, 40), width=5)
    g.text(((a["x0"] + a["x1"]) / 2, (a["y0"] + a["y1"]) / 2 + 50), "profile photo", font=pfont(22), fill=(90, 90, 90), anchor="mm")
    return c

def preview_iphone(small, Z):
    ip = Z["iphone"]; X0, X1 = ip["visible_x"]; Y0, Y1 = ip["sim_crop_y"]; sc = 1024 / (X1 - X0)
    v = small.crop((X0, Y0, X1, Y1)).resize((1024, round((Y1 - Y0) * sc)), Image.LANCZOS).convert("RGBA")
    T = lambda x, y: ((x - X0) * sc, (y - Y0) * sc)
    o = Image.new("RGBA", v.size, (0, 0, 0, 0)); g = ImageDraw.Draw(o)
    sb = ip["status_bar"]; g.rectangle([T(X0, 0), T(X1, sb["y1"])], fill=(0, 0, 0, 110))
    f = pfont(34)
    g.text(T(X0 + 130, 75), "9:41", font=f, fill="white", anchor="mm")
    g.text(T(X1 - 140, 75), "100%", font=f, fill="white", anchor="mm")
    p = ip["dynamic_island_pill"]; a, b = T(p["x0"], p["y0"]), T(p["x1"], p["y1"])
    g.rounded_rectangle([a, b], radius=(b[1] - a[1]) / 2, fill=(0, 0, 0, 255))
    for k, z in ip["buttons"].items():
        g.ellipse([T(z["x0"], z["y0"]), T(z["x1"], z["y1"])], fill=(40, 40, 40, 225))
    out = Image.alpha_composite(v, o).convert("RGB")
    c = Image.new("RGB", (1024, v.height + 160), (0, 0, 0)); c.paste(out, (0, 0))
    av = ip["avatar"]; ImageDraw.Draw(c).ellipse([T(av["x0"], av["y0"]), T(av["x1"], av["y1"])], fill=(200, 200, 200), outline=(0, 0, 0), width=6)
    return c

def preview_android(small, Z):
    an = Z["android"]; im = small.convert("RGBA"); o = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(o)
    d.rectangle(rect(an["top_band"]), fill=(255, 0, 80, 80))
    ph = an["punch_hole"]; cx = (ph["x0"] + ph["x1"]) / 2
    d.ellipse((cx - 20, 40, cx + 20, 80), fill=(0, 0, 0, 255))
    d.rectangle(rect(ph), outline=(255, 255, 0, 255), width=3)
    vx0, vx1 = an["visible_x"]; m = an["curved_edge_margin"]
    d.rectangle((vx0, 0, vx0 + m - 1, 499), fill=(255, 140, 0, 90))
    d.rectangle((vx1 - m, 0, vx1 - 1, 499), fill=(255, 140, 0, 90))
    s = Z["safe_box"]; d.rectangle(rect(s), outline=(0, 255, 120, 255), width=3)
    out = Image.alpha_composite(im, o).convert("RGB")
    c = Image.new("RGB", (1500, 590), (235, 235, 238)); c.paste(out, (0, 50)); g = ImageDraw.Draw(c)
    g.text((10, 12), "Android (ESTIMATES) - red = status bar band, yellow = punch-hole camera, orange = curved-edge strips, green = safe box",
           font=pfont(20), fill=(20, 20, 20))
    g.text((10, 558), "Re-measure from a screenshot of your own Android phone and update zones.json.", font=pfont(18), fill=(90, 90, 90))
    return c

def preview_safezones(small, Z):
    PAD, TOP = 60, 70
    c = Image.new("RGB", (1500 + 2 * PAD + 420, 500 + TOP + 330), (235, 235, 238))
    c.paste(small, (PAD, TOP))
    o = Image.new("RGBA", (1500, 500), (0, 0, 0, 0)); d = ImageDraw.Draw(o)  # clipped to the banner
    P = lambda z: tuple(z)
    ip, an, dk, sb = Z["iphone"], Z["android"], Z["desktop"], Z["safe_box"]
    items = [
        ("iPhone status bar", (255, 255, 255), rect(ip["status_bar"]), "rect", 30),
        ("Android top band (est.)", (255, 0, 80), rect(an["top_band"]), "rect", 0),
        ("Dynamic Island keep-out", (255, 0, 255), rect(ip["dynamic_island"]), "rect", 50),
        ("Android punch-hole (est.)", (255, 220, 0), rect(an["punch_hole"]), "rect", 0),
        ("iPhone back/more/search", (120, 120, 120), None, "buttons", 120),
        ("iPhone side crop", (0, 0, 0), None, "crop", 110),
        ("Android curved edges (est.)", (255, 140, 0), None, "edges", 90),
        ("iPhone profile photo", (0, 150, 255), rect(ip["avatar"]), "circle", 60),
        ("Desktop profile photo (est.)", (255, 40, 40), rect(dk["avatar"]), "circle", 40),
        ("Safe box for essentials", (0, 220, 110), rect(sb), "rect", 0),
    ]
    for name, col, z, kind, fa in items:
        if kind == "rect":
            d.rectangle(P(z), fill=col + (fa,), outline=col + (255,), width=3)
        elif kind == "circle":
            d.ellipse(P(z), fill=col + (fa,), outline=col + (255,), width=3)
        elif kind == "buttons":
            for b in ip["buttons"].values():
                d.ellipse(P(rect(b)), fill=col + (fa,), outline=(255, 255, 255, 255), width=2)
        elif kind == "crop":
            x0, x1 = ip["visible_x"]
            d.rectangle(P((0, 0, x0, 500)), fill=col + (fa,)); d.rectangle(P((x1, 0, 1500, 500)), fill=col + (fa,))
        elif kind == "edges":
            vx0, vx1 = an["visible_x"]; m = an["curved_edge_margin"]
            d.rectangle(P((vx0, 0, vx0 + m, 500)), fill=col + (fa,)); d.rectangle(P((vx1 - m, 0, vx1, 500)), fill=col + (fa,))
    c = c.convert("RGBA"); c.alpha_composite(o, (PAD, TOP)); c = c.convert("RGB"); g = ImageDraw.Draw(c)
    g.rectangle((PAD - 2, TOP - 2, PAD + 1501, TOP + 501), outline=(0, 0, 0), width=2)
    g.text((PAD, 18), "All zones on one banner (1500x500 units). Keep every essential inside the green safe box.", font=pfont(24), fill=(20, 20, 20))
    lx, ly = PAD + 1500 + 30, TOP
    for i, (name, col, *_r) in enumerate(items):
        g.rectangle((lx, ly + i * 44, lx + 28, ly + i * 44 + 28), fill=col, outline=(0, 0, 0))
        g.text((lx + 40, ly + i * 44 + 3), name, font=pfont(19), fill=(20, 20, 20))
    lines = [
        f"Safe box: x {sb['x0']}-{sb['x1']}, y {sb['y0']}-{sb['y1']}",
        f"iPhone (measured): visible x {ip['visible_x'][0]}-{ip['visible_x'][1]}, status bar to y {ip['status_bar']['y1']}, "
        f"island x {ip['dynamic_island']['x0']}-{ip['dynamic_island']['x1']} to y {ip['dynamic_island']['y1']}",
        f"Android (estimate): top band to y {an['top_band']['y1']}, punch-hole x {an['punch_hole']['x0']}-{an['punch_hole']['x1']}, "
        f"{an['curved_edge_margin']} px curved edges",
        f"Desktop (estimate): avatar x {dk['avatar']['x0']}-{dk['avatar']['x1']} from y {dk['avatar']['y0']}",
    ]
    for i, t in enumerate(lines):
        g.text((PAD, TOP + 520 + i * 32), t, font=pfont(20), fill=(30, 30, 30))
    g.text((PAD, TOP + 520 + 4 * 32 + 14), "600 px wide (roughly how big the header looks on desktop):", font=pfont(20), fill=(30, 30, 30))
    c.paste(small.resize((600, 200), Image.LANCZOS), (PAD + 760, TOP + 520 + 90))
    return c

# ---------------------------------------------------------------- main
def main():
    lay_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "layout.json")
    with open(lay_path) as fh: layout = json.load(fh)
    with open(os.path.join(ROOT, "zones.json")) as fh: zones = json.load(fh)
    os.makedirs(OUT, exist_ok=True)
    print(f"Building from {os.path.relpath(lay_path, ROOT)}")
    B = Banner(layout, zones)
    big = B.render()
    big.save(os.path.join(OUT, "banner_3000x1000.png"), optimize=True)
    small = big.resize((B.DW, B.DH), Image.LANCZOS)
    small.save(os.path.join(OUT, "banner_1500x500.png"), optimize=True)
    preview_desktop(small, zones).save(os.path.join(OUT, "preview_desktop.png"))
    preview_iphone(small, zones).save(os.path.join(OUT, "preview_iphone.png"))
    preview_android(small, zones).save(os.path.join(OUT, "preview_android.png"))
    small.resize((600, 200), Image.LANCZOS).save(os.path.join(OUT, "preview_600w.png"))
    preview_safezones(small, zones).save(os.path.join(OUT, "preview_safezones.png"))
    for lid, src in B.skipped:
        print(f"  [skip] {lid}: add art/{src} to show this layer")
    warns = B.warnings + check_text(B.text_boxes, zones)
    for w in warns:
        print(f"  [warn] {w}")
    print("Wrote output/banner_3000x1000.png (upload this), output/banner_1500x500.png and 5 previews.")
    print("All text inside the safe box and clear of every zone." if not warns else f"{len(warns)} warning(s) above.")

if __name__ == "__main__":
    main()
