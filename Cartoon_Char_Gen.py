#!/usr/bin/env python3
"""
cartoon_char_gen.py — High-Detail 2D-in-3D Cartoon Character Generator (v3.1)
Pure Python + Pillow (no browser / Node needed). Matches the exact style of the
reference videos: superellipse bean heads, variable-width plum ink (#241726),
soft crescent shading, stick limbs + dot hands, 8 detailed characters,
10 poses (front & side), 14 expressions, and front-most prop layer.

Usage:
  python3 cartoon_char_gen.py --char soldier --pose point --expr stern --prop rifle --out soldier_point.png
  python3 cartoon_char_gen.py --char lady --pose walk --gif lady_walk.gif --frames 12
  python3 cartoon_char_gen.py --all-sheet cast_python_v3.jpg
"""
from __future__ import annotations

import argparse
import math
import os
from typing import Callable, List, Optional, Sequence, Tuple

from PIL import Image, ImageChops, ImageDraw

P2 = Tuple[float, float]
C3 = Tuple[float, float, float]

INK = "#241726"
WHITE = "#ffffff"
MOUTH = "#5a1e28"
TONGUE = "#e86e78"
SH_WHITE: C3 = (0.91, 0.89, 0.96)
SH_SKIN: C3 = (0.96, 0.85, 0.82)
SH_CLOTH: C3 = (0.62, 0.64, 0.74)
SH_FELT: C3 = (0.58, 0.58, 0.68)

BUILD = {
    "adult": {"a": 118.0, "torso": 1.10, "legs": 1.40, "tw": 0.80, "hh_label": "3.5 HH"},
    "stout": {"a": 118.0, "torso": 1.15, "legs": 1.32, "tw": 0.92, "hh_label": "3.47 HH"},
    "kid":   {"a": 112.0, "torso": 0.85, "legs": 1.00, "tw": 0.72, "hh_label": "2.85 HH"},
}

CHARACTERS = {
    "scholar":   {"id": "scholar",   "name": "Scholar",   "build": "adult", "jacket": "#284d82", "pants": "#24283d", "boots": INK,       "hat": "scholar", "sash": "#d4af37", "robe": True, "default_prop": "scroll",   "default_expr": "shock"},
    "gentleman": {"id": "gentleman", "name": "Gentleman", "build": "stout", "jacket": "#c99b2e", "pants": "#2a2b36", "boots": INK,       "hat": "tophat",  "buttons": "#f6ecd2", "moustache": "#3b2820", "vest": True, "default_prop": "cane", "default_expr": "stern"},
    "engineer":  {"id": "engineer",  "name": "Engineer",  "build": "adult", "jacket": "#21927a", "pants": "#2d3545", "boots": INK,       "hat": "engcap",  "bandana": "#d1433a", "suspenders": "#7a3b2e", "buttons": "#e8c45a", "default_prop": "flag", "default_expr": "smile_closed"},
    "soldier":   {"id": "soldier",   "name": "Soldier",   "build": "adult", "jacket": "#32704b", "pants": "#3b423d", "boots": INK,       "hat": "shako",   "belt": "#f1efe6", "buttons": "#e2e8f0", "default_prop": "rifle", "default_expr": "neutral"},
    "lady":      {"id": "lady",      "name": "Lady",      "build": "adult", "jacket": "#c25a7a", "pants": "#463547", "boots": "#5a323e", "hat": "bobhair", "hair": "#4a2e22", "dress": "#b84f70", "default_prop": "teacup", "default_expr": "smile"},
    "explorer":  {"id": "explorer",  "name": "Explorer",  "build": "adult", "jacket": "#b89b67", "pants": "#4f4335", "boots": "#4a3222", "hat": "fedora",  "satchel": "#6e472b", "default_prop": "compass", "default_expr": "smile"},
    "townsfolk": {"id": "townsfolk", "name": "Townsfolk", "build": "adult", "jacket": "#7354bf", "pants": "#3b3f52", "boots": "#5a3b2a", "hat": "hair",    "hair": "#5a3b2a", "buttons": "#e2e8f0", "default_prop": "teacup", "default_expr": "relief"},
    "kid":       {"id": "kid",       "name": "Kid",       "build": "kid",   "jacket": "#ed8526", "pants": "#355696", "boots": "#f4f1ea", "hat": "cap",     "cap": "#e2453c", "default_prop": "icecream", "default_expr": "grin"},
}

FACE = {
    "neutral":      {"eye": ("lid", "lid"),         "brow": (0, -1),  "mouth": "dash"},
    "stern":        {"eye": ("lid", "lid"),         "brow": (3, -2),  "mouth": "frown"},
    "grin":         {"eye": ("happy", "happy"),     "brow": (-3, -3), "mouth": "grin"},
    "laugh":        {"eye": ("squeeze", "squeeze"), "brow": (-4, -4), "mouth": "laugh"},
    "whistle":      {"eye": ("dash", "dash"),       "brow": (-2, -4), "mouth": "o"},
    "nervous":      {"eye": ("small", "small"),     "brow": (-3, 2),  "mouth": "wave"},
    "shock":        {"eye": ("shock", "shock"),     "brow": (-7, -6), "mouth": "O"},
    "relief":       {"eye": ("happy", "happy"),     "brow": (-2, 1),  "mouth": "smileWide"},
    "relief_open":  {"eye": ("happy", "happy"),     "brow": (-2, 1),  "mouth": "grin"},
    "dazed":        {"eye": ("spiral", "spiral"),   "brow": (-3, 2),  "mouth": "wave"},
    "pained":       {"eye": ("squeeze", "lid"),     "brow": (-3, 2),  "mouth": "teeth"},
    "smile":        {"eye": ("dot", "dot"),         "brow": (0, -1),  "mouth": "smirk"},
    "smile_closed": {"eye": ("happy", "happy"),     "brow": (0, -1),  "mouth": "smile"},
    "lick":         {"eye": ("dot", "dot"),         "brow": (0, -1),  "mouth": "lick"},
}

POSES = ["stand", "march", "walk", "run", "wave", "point", "sit", "jump", "fall", "swing"]
PROPS = ["none", "rifle", "cane", "teacup", "flag", "hammer", "icecream", "scroll", "compass"]
SKINS = ["#fbf8f4", "#ffe2c2", "#f5c9a0", "#ecd0b6", "#c99067"]


# ---------------- Color & Math Helpers ----------------
def hex_to_rgba(c: str, a: int = 255) -> Tuple[int, int, int, int]:
    c = c.lstrip("#")
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), a)


def mul(c: str, m: C3) -> str:
    r, g, b, _ = hex_to_rgba(c)
    return "#{:02x}{:02x}{:02x}".format(
        min(255, int(round(r * m[0]))),
        min(255, int(round(g * m[1]))),
        min(255, int(round(b * m[2]))),
    )


def shade(c: str, k: float) -> str:
    return mul(c, (k, k, k))


def mix(a: str, b: str, t: float) -> str:
    ra, ga, ba, _ = hex_to_rgba(a)
    rb, gb, bb, _ = hex_to_rgba(b)
    return "#{:02x}{:02x}{:02x}".format(
        int(round(ra * (1 - t) + rb * t)),
        int(round(ga * (1 - t) + gb * t)),
        int(round(ba * (1 - t) + bb * t)),
    )


def rad(d: float) -> float:
    return d * math.pi / 180.0


def rnd(seed: int, k: int) -> float:
    x = math.sin(seed * 127.1 + k * 311.7) * 43758.5453
    return x - math.floor(x)


def rot_pts(pts: Sequence[P2], a: float, cx: float, cy: float) -> List[P2]:
    ca, sa = math.cos(a), math.sin(a)
    return [(cx + (x - cx) * ca - (y - cy) * sa, cy + (x - cx) * sa + (y - cy) * ca) for x, y in pts]


def rot_about(q: P2, a: float, c: P2) -> P2:
    return rot_pts([q], a, c[0], c[1])[0]


def lerp2(a: P2, b: P2, t: float) -> P2:
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def curve(a: P2, k: P2, b: P2, n: int = 12) -> List[P2]:
    c = (2 * k[0] - (a[0] + b[0]) / 2, 2 * k[1] - (a[1] + b[1]) / 2)
    out = []
    for i in range(n + 1):
        t = i / n
        s = 1 - t
        out.append((
            s * s * a[0] + 2 * s * t * c[0] + t * t * b[0],
            s * s * a[1] + 2 * s * t * c[1] + t * t * b[1],
        ))
    return out


def ell_pts(cx: float, cy: float, rx: float, ry: float, a0: float = 0, a1: float = 360, rot: float = 0, n: int = 40) -> List[P2]:
    rr = rad(rot)
    cr, sr = math.cos(rr), math.sin(rr)
    pts = []
    for i in range(n + 1):
        a = rad(a0 + (a1 - a0) * i / n)
        x, y = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + x * cr - y * sr, cy + x * sr + y * cr))
    return pts


def rrect(x0: float, y0: float, x1: float, y1: float, r: float, n: int = 6) -> List[P2]:
    pts = []
    for cx, cy, a in [(x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)]:
        for i in range(n + 1):
            ang = rad(a + 90 * i / n)
            pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    return pts


def blob_pts(cx: float, cy: float, B: dict, n: int = 72) -> List[P2]:
    ph = [rnd(B["seed"], 11 + i) * math.pi * 2 for i in range(3)]
    cr, sr = math.cos(B["rot"]), math.sin(B["rot"])
    pts = []
    for i in range(n):
        t = (i / n) * math.pi * 2
        c, s = math.cos(t), math.sin(t)
        e = 2.0 / (B["nTop"] if s < 0 else B["nBot"])
        X = (1 if c >= 0 else -1) * (abs(c) ** e)
        Y = (1 if s >= 0 else -1) * (abs(s) ** e)
        X *= (1 + B["egg"] * Y) * (1 + B["asym"] * (1 if X >= 0 else -1))
        r = 1 + B["noise"] * (math.cos(2 * t + ph[0]) + 0.7 * math.cos(3 * t + ph[1]) + 0.5 * math.cos(4 * t + ph[2]))
        x, y = B["a"] * X * r, B["b"] * Y * r
        pts.append((cx + x * cr - y * sr, cy + x * sr + y * cr))
    return pts


def head_blob(seed: int, a: float = 118.0, facing: int = 0) -> dict:
    sgn = facing if facing != 0 else (-1 if rnd(seed, 6) < 0.5 else 1)
    return {
        "a": a,
        "b": a * (0.94 + 0.08 * (rnd(seed, 1) - 0.5)),
        "nTop": 1.75 + 0.3 * (rnd(seed, 2) - 0.5),
        "nBot": 2.30 + 0.3 * (rnd(seed, 3) - 0.5),
        "egg": -0.12 + 0.06 * (rnd(seed, 4) - 0.5),
        "asym": (0.06 + 0.04 * rnd(seed, 5)) * sgn,
        "rot": rad(7.0 * (rnd(seed, 7) - 0.5)),
        "noise": 0.008,
        "seed": seed,
    }


def thick_angle(light: float) -> float:
    return math.atan2(-math.sin(light) + 0.8, -math.cos(light))


# ---------------- Vector Drawing Pen (Supersampled RGBA) ----------------
class Pen:
    def __init__(self, img: Image.Image, ss: float = 2.0):
        self.img = img
        self.ss = ss
        self.draw = ImageDraw.Draw(img, "RGBA")
        self.rot: Optional[Tuple[float, float, float, float, float]] = None

    def P(self, x: float, y: float) -> P2:
        if self.rot:
            a, cx, cy, dx, dy = self.rot
            c, s = math.cos(a), math.sin(a)
            x, y = cx + (x - cx) * c - (y - cy) * s + dx, cy + (x - cx) * s + (y - cy) * c + dy
        return (x * self.ss, y * self.ss)

    def _pts(self, pts: Sequence[P2]) -> List[P2]:
        return [self.P(x, y) for x, y in pts]

    def stroke(self, pts: Sequence[P2], w: float, col: str = INK, alpha: int = 255):
        if len(pts) < 2:
            return
        sp = self._pts(pts)
        sw = max(1, int(round(w * self.ss)))
        fill = hex_to_rgba(col, alpha) if isinstance(col, str) else col
        self.draw.line(sp, fill=fill, width=sw, joint="curve")
        r = w * self.ss / 2.0
        for px, py in (sp[0], sp[-1]):
            self.draw.ellipse([px - r, py - r, px + r, py + r], fill=fill)

    def dashed(self, pts: Sequence[P2], w: float, dash: float, gap: float, col: str = WHITE, alpha: int = 160):
        if len(pts) < 2:
            return
        a, b = pts[0], pts[-1]
        dx, dy = b[0] - a[0], b[1] - a[1]
        dist = math.hypot(dx, dy)
        if dist < 1e-4:
            return
        t = 0.0
        while t < dist:
            t1 = min(dist, t + dash)
            p0 = (a[0] + dx * (t / dist), a[1] + dy * (t / dist))
            p1 = (a[0] + dx * (t1 / dist), a[1] + dy * (t1 / dist))
            self.stroke([p0, p1], w, col, alpha)
            t += dash + gap

    def band(self, pts: Sequence[P2], fill: str, w: float, rim: float):
        self.stroke(pts, w + 2 * rim, INK)
        self.stroke(pts, w, fill)

    def dot(self, cx: float, cy: float, r: float, col: str = INK, alpha: int = 255):
        px, py = self.P(cx, cy)
        sr = r * self.ss
        fill = hex_to_rgba(col, alpha) if isinstance(col, str) else col
        self.draw.ellipse([px - sr, py - sr, px + sr, py + sr], fill=fill)

    def poly(self, pts: Sequence[P2], fill: Optional[str], ol: float = 0, ol_col: str = INK):
        sp = self._pts(pts)
        if fill:
            self.draw.polygon(sp, fill=hex_to_rgba(fill))
        if ol > 0:
            self.stroke(list(pts) + [pts[0]], ol, ol_col)

    def ell(self, cx: float, cy: float, rx: float, ry: float, fill: Optional[str], ol: float = 0, a0: float = 0, a1: float = 360, rot: float = 0):
        pts = ell_pts(cx, cy, rx, ry, a0, a1, rot)
        self.poly(pts, fill, 0)
        if ol > 0:
            if abs(a1 - a0) >= 359:
                self.stroke(pts, ol, INK)
            else:
                self.stroke(pts, ol, INK)

    def arc(self, cx: float, cy: float, rx: float, ry: float, a0: float, a1: float, w: float, col: str = INK, alpha: int = 255):
        pts = ell_pts(cx, cy, rx, ry, a0, a1, 0, 28)
        self.stroke(pts, w, col, alpha)

    def taper(self, a: P2, b: P2, wa: float, wb: float, col: str = INK):
        dx, dy = b[0] - a[0], b[1] - a[1]
        l = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / l, dx / l
        quad = [
            (a[0] + nx * wa / 2, a[1] + ny * wa / 2),
            (b[0] + nx * wb / 2, b[1] + ny * wb / 2),
            (b[0] - nx * wb / 2, b[1] - ny * wb / 2),
            (a[0] - nx * wa / 2, a[1] - ny * wa / 2),
        ]
        self.poly(quad, col, 0)
        self.dot(a[0], a[1], wa / 2, col)
        self.dot(b[0], b[1], wb / 2, col)

    def clip_draw(self, pts: Sequence[P2], fn: Callable[[Pen], None]):
        mask = Image.new("L", self.img.size, 0)
        md = ImageDraw.Draw(mask)
        md.polygon(self._pts(pts), fill=255)
        layer = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
        lp = Pen(layer, self.ss)
        lp.rot = self.rot
        fn(lp)
        alpha = ImageChops.multiply(layer.getchannel("A"), mask)
        layer.putalpha(alpha)
        self.img.alpha_composite(layer)

    def shaded_fill(self, pts: Sequence[P2], base: str, shadow: str, light: float, R: float):
        def _draw(lp: Pen):
            lp.poly(pts, shadow, 0)
            cx = sum(x for x, _ in pts) / len(pts)
            cy = sum(y for _, y in pts) / len(pts)
            dx, dy = math.cos(light) * 0.22 * R, math.sin(light) * 0.22 * R
            shifted = [(x + dx, y + dy) for x, y in pts]
            # Soft layered crescent bands
            for k, t in [(1.02, 0.25), (0.95, 0.55), (0.88, 1.0)]:
                band_pts = [(cx + dx + (x - cx) * k, cy + dy + (y - cy) * k) for x, y in pts]
                lp.poly(band_pts, mix(shadow, base, t), 0)
        self.clip_draw(pts, _draw)

    def grad_fill(self, pts: Sequence[P2], base: str, shadow: str, light: float):
        dx, dy = math.cos(light), math.sin(light)
        cx = sum(x for x, _ in pts) / len(pts)
        cy = sum(y for _, y in pts) / len(pts)
        projs = [x * dx + y * dy for x, y in pts]
        lo, hi = min(projs), max(projs)
        span = max(1.0, hi - lo)
        def _draw(lp: Pen):
            lp.poly(pts, shadow, 0)
            steps = 10
            for i in range(steps):
                t = i / (steps - 1)
                off = lo + t * span
                c = mix(shadow, base, min(1.0, t * 1.25))
                lp.poly(
                    [
                        (cx + dx * (off - (cx * dx + cy * dy)) - dy * 400, cy + dy * (off - (cx * dx + cy * dy)) + dx * 400),
                        (cx + dx * (off - (cx * dx + cy * dy)) + dy * 400, cy + dy * (off - (cx * dx + cy * dy)) - dx * 400),
                        (cx + dx * (hi + 40 - (cx * dx + cy * dy)) + dy * 400, cy + dy * (hi + 40 - (cx * dx + cy * dy)) - dx * 400),
                        (cx + dx * (hi + 40 - (cx * dx + cy * dy)) - dy * 400, cy + dy * (hi + 40 - (cx * dx + cy * dy)) + dx * 400),
                    ],
                    c, 0
                )
        self.clip_draw(pts, _draw)

    def ink_ring(self, pts: Sequence[P2], w0: float, thick: float, k: float = 0.45, col: str = INK):
        n = len(pts)
        cx = sum(x for x, _ in pts) / n
        cy = sum(y for _, y in pts) / n
        for i in range(n):
            a = pts[i]
            b = pts[(i + 1) % n]
            mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            w = w0 * (1.0 + k * math.cos(math.atan2(my - cy, mx - cx) - thick))
            self.stroke([a, b], w, col)


# ---------------- Face, Hats, Props, Details ----------------
def draw_glossy_button(p: Pen, x: float, y: float, r: float, col: str):
    p.dot(x, y, r + 0.9, INK)
    p.dot(x, y, r, col)
    p.dot(x - r * 0.3, y - r * 0.3, r * 0.34, WHITE, 190)


def draw_eye(p: Pen, kind: str, x: float, ey: float, u: float, side: int, look: float):
    lx = x + look * 3 * u
    lw = 3.8 * u
    if kind == "dot":
        p.ell(lx, ey, 3.8 * u, 5.5 * u, INK, 0)
    elif kind == "small":
        p.ell(lx, ey, 3.0 * u, 4.4 * u, INK, 0)
    elif kind == "lid":
        p.ell(lx, ey - u, 7.0 * u, 6.0 * u, INK, 0, 0, 180)
        p.stroke([(x - 9 * u, ey - u), (x + 9 * u, ey - u)], lw)
    elif kind == "happy":
        p.arc(x, ey + 3 * u, 8 * u, 6 * u, 200, 340, lw)
    elif kind == "dash":
        p.stroke([(x - 8.5 * u, ey), (x + 8.5 * u, ey)], lw)
    elif kind == "squeeze":
        p.stroke([(x + 6 * u * side, ey - 5 * u), (x - 6 * u * side, ey), (x + 6 * u * side, ey + 5 * u)], lw)
    elif kind == "shock":
        p.ell(x, ey, 11 * u, 11 * u, WHITE, 2.6 * u)
        p.dot(lx - side * 1.5 * u, ey + 1.5 * u, 3 * u)
    elif kind == "spiral":
        s = [(x + math.cos(t * 0.9) * t * 0.55 * u, ey + math.sin(t * 0.9) * t * 0.55 * u) for t in range(1, 15)]
        p.stroke(s, 2.4 * u)


def draw_dmouth(p: Pen, mx: float, y: float, rx: float, ry: float, u: float, tongue: bool = False):
    p.ell(mx, y, rx, ry, MOUTH, 0, 0, 180)
    p.clip_draw([(mx - rx, y), (mx + rx, y), (mx + rx, y + 3.2 * u), (mx - rx, y + 3.2 * u)], lambda lp: lp.ell(mx, y, rx, ry, WHITE, 0, 0, 180))
    if tongue:
        p.ell(mx + 2 * u, y + 0.62 * ry, 0.4 * rx, 0.28 * ry, TONGUE, 0)
    p.ell(mx, y, rx, ry, None, 3.0 * u, 0, 180)


def draw_mouth(p: Pen, kind: str, mx: float, my: float, u: float, k: float = 1.0):
    mw = 4.0 * u
    if kind == "dash":
        p.stroke([(mx - 5.5 * u * k, my), (mx + 5.5 * u * k, my - 0.8 * u)], mw)
    elif kind == "frown":
        p.arc(mx, my + 3 * u, 6.5 * u * k, 3.5 * u, 200, 340, mw)
    elif kind == "smirk":
        p.arc(mx + u, my - 3 * u, 7 * u * k, 4 * u, 10, 150, mw)
    elif kind == "smile":
        p.arc(mx, my - 3 * u, 8 * u * k, 4.5 * u, 20, 160, mw)
    elif kind == "smileWide":
        p.arc(mx, my - 4 * u, 11 * u * k, 6 * u, 15, 165, mw)
    elif kind == "grin":
        draw_dmouth(p, mx, my - u, 12 * u * k, 8 * u, u)
    elif kind == "laugh":
        draw_dmouth(p, mx, my, 16 * u * k, 11 * u, u, True)
    elif kind == "o":
        p.ell(mx + 4 * u, my, 3.5 * u, 4 * u, MOUTH, 2.8 * u)
    elif kind == "O":
        p.ell(mx, my + 2 * u, 9 * u * k, 11 * u, MOUTH, 3.2 * u)
    elif kind == "wave":
        s = [(mx - 9 * u * k + i * 1.5 * u * k, my + 1.5 * u * math.sin(i * 1.3)) for i in range(13)]
        p.stroke(s, 3 * u)
    elif kind == "teeth":
        p.poly([(mx - 12 * u * k, my - 4 * u), (mx + 12 * u * k, my - 4 * u), (mx + 11 * u * k, my + 4 * u), (mx - 11 * u * k, my + 4 * u)], WHITE, 3 * u)
        for j in (-1, 0, 1):
            p.stroke([(mx + j * 6 * u * k, my - 4 * u), (mx + j * 6 * u * k, my + 4 * u)], 1.5 * u)
    elif kind == "lick":
        p.arc(mx, my - 3 * u, 8 * u * k, 4.5 * u, 20, 160, mw)
        p.ell(mx + 6 * u * k, my + 3 * u, 3.6 * u, 4.6 * u, TONGUE, 2.4 * u)


def draw_hat(p: Pen, char: dict, hp: List[P2], H: dict, cx: float, hc: float, light: float, seed: int, facing: int, side: bool, detail: bool):
    W, HH = 2 * H["a"], 2 * H["b"]
    u = W / 100.0
    crown = hc - H["b"]
    ow = 0.85 * 5 * u
    a = H["rot"] + rad(3.0 * (rnd(seed, 20) - 0.5))
    R = lambda pts: rot_pts(pts, a, cx, hc)
    sag = lambda yb, wb: [(cx + wb * (2 * i / 12 - 1), yb + 3 * u * (1 - (2 * i / 12 - 1) ** 2)) for i in range(13)]
    deg = a * 180.0 / math.pi
    hat = char.get("hat")

    if hat == "shako":
        yb, ht, wb, wt = crown + 0.25 * HH, 0.58 * HH, 46 * u, 53 * u
        body = R(list(reversed(sag(yb, wb))) + [(cx - wt, yb - ht), (cx + wt, yb - ht)])
        p.shaded_fill(body, "#3b3e49", "#21232b", light, wt)
        if detail:
            p.clip_draw(body, lambda lp: lp.band(R([(cx - wt - 4 * u, yb - ht + 0.08 * HH), (cx + wt + 4 * u, yb - ht + 0.08 * HH)]), "#e2c05c", 0.055 * HH, 1.2 * u))
        p.poly(body, None, ow)
        if side:
            p.poly(R([(cx + 36 * u, yb - u), (cx + 62 * u, yb + 8 * u), (cx + 34 * u, yb + 6 * u)]), "#16171b", 2.5 * u)
            tx, ty = R([(cx + 24 * u, yb - ht - 8 * u)])[0]
            p.ell(tx, ty, 8 * u, 9 * u, "#2b7a4b", 2.5 * u)
        else:
            px, py = R([(cx + 3 * u * facing, yb + 3 * u)])[0]
            p.ell(px, py, 35 * u, 0.048 * HH, "#16171b", 2.5 * u, 0, 180, deg)
            bx, by = R([(cx, yb - 0.42 * ht)])[0]
            p.ell(bx, by, 8.5 * u, 7.2 * u, "#e2c05c", 2 * u, 0, 360, deg)
            if detail:
                p.arc(bx, by, 4.2 * u, 3.2 * u, 180, 500, 1.6 * u, INK)
            tx, ty = R([(cx, yb - ht - 8 * u)])[0]
            p.ell(tx, ty, 7.5 * u, 9 * u, "#2b7a4b", 2.5 * u)
            if detail:
                p.dot(tx - 2.2 * u, ty - 2.2 * u, 2.3 * u, "#6ee7b7")

    elif hat == "tophat":
        yb, ht, wb, wt = crown + 0.22 * HH, 0.74 * HH, 0.34 * W, 0.37 * W
        body = R(list(reversed(sag(yb, wb))) + [(cx - wt, yb - ht), (cx + wt, yb - ht)])
        p.shaded_fill(body, "#312c3a", "#191620", light, wt)
        p.clip_draw(body, lambda lp: lp.band(R([(cx - wt - 4 * u, yb - 0.13 * HH), (cx + wt + 4 * u, yb - 0.13 * HH)]), "#861b2a", 0.15 * HH, 0.8 * u))
        if detail:
            kx, ky = R([(cx + (facing or 1) * 10 * u, yb - 0.13 * HH)])[0]
            p.poly(R([(kx - 6 * u, ky - 5 * u), (kx + 6 * u, ky - 5 * u), (kx + 6 * u, ky + 5 * u), (kx - 6 * u, ky + 5 * u)]), "#e2c05c", 1.5 * u)
        p.poly(body, None, ow)
        bx, by = R([(cx, yb + u)])[0]
        p.ell(bx, by, 0.50 * W, 0.062 * HH, "#1d1b22", ow, 0, 360, deg)

    elif hat == "engcap":
        cut = crown + 0.34 * HH
        dome = [(cx + (x - cx) * 1.08, hc + (y - hc) * 1.08 - 7 * u) for x, y in hp if y < cut + 4 * u]
        if len(dome) >= 3:
            p.shaded_fill(dome, "#4e6fa6", "#2a3f66", light, H["a"])
            def _stripes(lp: Pen):
                for i in range(-6, 7):
                    lp.stroke([(cx + i * 10 * u, crown - 20 * u), (cx + i * 10 * u, cut + 12 * u)], 3 * u, "#dbeafe")
                if detail:
                    lp.band([(cx - 60 * u, cut - u), (cx + 60 * u, cut - u)], "#24324a", 7 * u, 1.2 * u)
            p.clip_draw(dome, _stripes)
            p.poly(dome, None, ow)
            if detail and not side:
                gx, gy = R([(cx + (facing or 1) * 4 * u, crown + 0.14 * HH)])[0]
                draw_glossy_button(p, gx, gy, 5.5 * u, "#e8c45a")
            if side:
                p.poly(R([(cx + 38 * u, cut - 4 * u), (cx + 76 * u, cut + 5 * u), (cx + 38 * u, cut + 8 * u)]), "#24324a", ow)
            else:
                px, py = R([(cx + (facing or 1) * 8 * u, cut - u)])[0]
                p.ell(px, py, 37 * u, 0.068 * HH, "#24324a", ow, 0, 180, deg)
                if detail:
                    p.dashed([(px - 26 * u, py + 2 * u), (px + 26 * u, py + 2 * u)], 1.4 * u, 4 * u, 4 * u, WHITE, 110)

    elif hat == "scholar":
        cut = crown + 0.34 * HH
        dome = [(cx + (x - cx) * 1.03, hc + (y - hc) * 1.03) for x, y in hp if y < cut]
        if len(dome) >= 3:
            p.shaded_fill(dome, "#26202b", "#15101a", light, H["a"])
            p.poly(dome, None, ow)
        bx, by = R([(cx, crown - 9 * u)])[0]
        p.ell(bx, by, 19 * u, 14 * u, "#26202b", ow * 0.9, 0, 360, deg)
        p.band(R([(cx - 42 * u, crown - 6 * u), (cx + 46 * u, crown - 12 * u)]), "#e8c45a", 4.6 * u, 1.4 * u)
        jx, jy = R([(cx + 48 * u, crown - 12.5 * u)])[0]
        p.dot(jx, jy, 6.8 * u, INK)
        p.dot(jx, jy, 4.9 * u, "#22c55e")
        p.dot(jx - 1.5 * u, jy - 1.5 * u, 1.6 * u, "#bbf7d0")
        if detail:
            p.stroke([(jx, jy + 6 * u), (jx + 2 * u, jy + 22 * u)], 2 * u, "#e8c45a")
            p.dot(jx + 2 * u, jy + 23 * u, 3 * u, "#d1433a")

    elif hat == "fedora":
        yb, ht, wb, wt = crown + 0.28 * HH, 0.42 * HH, 0.40 * W, 0.30 * W
        body = R(list(reversed(sag(yb, wb))) + [(cx - wt, yb - ht), (cx, yb - ht + 6 * u), (cx + wt, yb - ht)])
        p.shaded_fill(body, "#8a6240", "#593d26", light, wb)
        p.clip_draw(body, lambda lp: lp.band(R([(cx - wb - 4 * u, yb - 0.1 * HH), (cx + wb + 4 * u, yb - 0.1 * HH)]), "#402c1c", 0.1 * HH, 1 * u))
        p.poly(body, None, ow)
        bx, by = R([(cx, yb + 2 * u)])[0]
        p.ell(bx, by, 0.58 * W, 0.075 * HH, "#7a5435", ow, 0, 360, deg)
        if detail and not side:
            p.dot(cx + 18 * u, yb - 0.1 * HH, 4.2 * u, "#e8c45a")

    elif hat == "bobhair":
        cut = crown + 0.44 * HH
        arc = [(cx + (x - cx) * 1.07, hc + (y - hc) * 1.06) for x, y in hp if y < cut]
        if len(arc) >= 3:
            col = char.get("hair", "#4a2e22")
            p.shaded_fill(arc, col, mul(col, SH_FELT), light, H["a"])
            p.poly(arc, None, ow)
            if detail:
                rx, ry = cx + (facing or 1) * 32 * u, crown + 0.16 * HH
                p.poly([(rx, ry), (rx - 12 * u, ry - 8 * u), (rx - 10 * u, ry + 8 * u)], "#f472b6", 1.8 * u)
                p.poly([(rx, ry), (rx + 12 * u, ry - 8 * u), (rx + 10 * u, ry + 8 * u)], "#f472b6", 1.8 * u)
                p.dot(rx, ry, 3.6 * u, "#db2777")

    elif hat in ("cap", "hair"):
        cut = crown + (0.32 if hat == "cap" else 0.42) * HH
        arc = [(cx + (x - cx) * 1.04, hc + (y - hc) * 1.04) for x, y in hp if y < cut]
        if len(arc) >= 3:
            if hat == "hair":
                x0, y0 = arc[-1]
                x1, y1 = arc[0]
                for i in range(1, 6):
                    arc.append((x0 + (x1 - x0) * i / 6, y0 + (y1 - y0) * i / 6 + (4 * u if i % 2 else 0)))
            col = char["cap"] if hat == "cap" else char["hair"]
            p.shaded_fill(arc, col, mul(col, SH_FELT), light, H["a"])
            p.poly(arc, None, ow)
            if hat == "cap":
                if detail:
                    p.dot(cx, crown - 2 * u, 4.2 * u, WHITE)
                if side:
                    p.poly(R([(cx + 40 * u, cut - 2 * u), (cx + 76 * u, cut + 4 * u), (cx + 40 * u, cut + 6 * u)]), shade(col, 0.78), ow)
                else:
                    px, py = R([(cx + (facing or 1) * 4 * u, cut + 1.5 * u)])[0]
                    p.ell(px, py, 33 * u, 0.062 * HH, shade(col, 0.78), ow, 0, 180, deg)


def draw_prop(p: Pen, prop: str, hx: float, hy: float, u: float, phase: float, is_side: bool, detail: bool):
    if not prop or prop == "none":
        return
    if prop == "icecream":
        p.poly([(hx - 9 * u, hy - 14 * u), (hx + 9 * u, hy - 14 * u), (hx, hy + 8 * u)], "#df9e52", 1.8 * u)
        if detail:
            p.stroke([(hx - 5 * u, hy - 12 * u), (hx + 3 * u, hy + u)], 1.1 * u, "#a86c2c")
            p.stroke([(hx + 5 * u, hy - 12 * u), (hx - 3 * u, hy + u)], 1.1 * u, "#a86c2c")
        p.ell(hx, hy - 21 * u, 12 * u, 11 * u, "#f7c6d9", 2.2 * u)
        if detail:
            p.dot(hx, hy - 33 * u, 4.2 * u, "#dc2626")
            p.stroke([(hx, hy - 36 * u), (hx + 4 * u, hy - 42 * u)], 1.5 * u, "#15803d")
        p.dot(hx, hy, 5.5 * u)
    elif prop == "teacup":
        p.poly([(hx - 12 * u, hy - 11 * u), (hx + 12 * u, hy - 11 * u), (hx + 8 * u, hy + 4 * u), (hx - 8 * u, hy + 4 * u)], WHITE, 2 * u)
        if detail:
            p.stroke([(hx - 10 * u, hy - 6 * u), (hx + 10 * u, hy - 6 * u)], 2 * u, "#3b82f6")
        p.ell(hx, hy + 5 * u, 15 * u, 3.2 * u, "#e2e8f0", 1.6 * u)
        p.arc(hx + 11 * u, hy - 3 * u, 4.5 * u, 4.5 * u, -80, 90, 2 * u, INK)
        sw = math.sin(phase * math.pi * 2) * 3.5 * u
        p.stroke([(hx - 3 * u, hy - 14 * u), (hx + sw, hy - 24 * u), (hx - sw, hy - 35 * u)], 1.8 * u, WHITE, 195)
        p.dot(hx, hy, 5 * u)
    elif prop == "cane":
        dx = 18 if is_side else 10
        p.band([(hx, hy - 2 * u), (hx + dx * u, hy + 150 * u)], "#2e2018", 4.6 * u, 1.4 * u)
        p.band([(hx - 2 * u, hy - 8 * u), (hx + 2 * u, hy + 10 * u)], "#e2c05c", 5.2 * u, 1.3 * u)
        if detail:
            p.dot(hx - u, hy - 10 * u, 6.2 * u, "#e2c05c")
            p.dot(hx - 3 * u, hy - 12 * u, 2 * u, "#fef9c3")
            p.band([(hx + (dx - 2) * u, hy + 138 * u), (hx + dx * u, hy + 150 * u)], "#e2c05c", 4.8 * u, 1.1 * u)
        p.dot(hx, hy, 5.5 * u)
    elif prop == "flag":
        fdir = -1 if hx > 430 else 1
        p.band([(hx, hy + 18 * u), (hx, hy - 92 * u)], "#8a5a34", 4.2 * u, 1.4 * u)
        if detail:
            p.dot(hx, hy - 94 * u, 5.0 * u, "#e8c45a")
        wave = math.sin(phase * math.pi * 2) * 7 * u
        p.poly([(hx, hy - 88 * u), (hx + fdir * 48 * u, hy - 82 * u + wave), (hx + fdir * 42 * u, hy - 54 * u + wave * 0.7), (hx, hy - 52 * u)], "#2563eb", 2.2 * u)
        if detail:
            p.dashed([(hx + fdir * 4 * u, hy - 84 * u), (hx + fdir * 44 * u, hy - 79 * u + wave)], 1.2 * u, 4 * u, 3 * u, "#bfdbfe", 210)
        p.dot(hx, hy, 5.5 * u)
    elif prop == "hammer":
        ang = rad(-40 + math.sin(phase * math.pi * 2) * 35)
        Rh = lambda pts: rot_pts(pts, ang, hx, hy)
        p.band(Rh([(hx, hy + 12 * u), (hx, hy - 44 * u)]), "#8a5a34", 5.2 * u, 1.5 * u)
        p.poly(Rh([(hx - 13 * u, hy - 60 * u), (hx + 22 * u, hy - 60 * u), (hx + 22 * u, hy - 42 * u), (hx - 13 * u, hy - 42 * u)]), "#7d848c", 2.2 * u)
        p.dot(hx, hy, 5.5 * u)
    elif prop == "scroll":
        p.poly([(hx - 22 * u, hy - 8 * u), (hx + 22 * u, hy - 18 * u), (hx + 26 * u, hy - 2 * u), (hx - 18 * u, hy + 8 * u)], "#f5e6c4", 2.2 * u)
        if detail:
            p.band([(hx - 22 * u, hy - 10 * u), (hx - 17 * u, hy + 10 * u)], "#7a4b2a", 4.5 * u, 1.2 * u)
            p.band([(hx + 22 * u, hy - 20 * u), (hx + 27 * u, hy)], "#7a4b2a", 4.5 * u, 1.2 * u)
            p.stroke([(hx - 10 * u, hy - 5 * u), (hx + 14 * u, hy - 11 * u)], 2.2 * u, "#dc2626")
            p.dot(hx + 2 * u, hy - 8 * u, 3.2 * u, "#e8c45a")
        p.dot(hx, hy, 5.5 * u)
    elif prop == "compass":
        p.ell(hx, hy - 8 * u, 14 * u, 14 * u, "#e8c45a", 2.2 * u)
        p.ell(hx, hy - 8 * u, 10.5 * u, 10.5 * u, "#f8fafc", 1.4 * u)
        p.poly([(hx, hy - 16 * u), (hx - 2.5 * u, hy - 8 * u), (hx + 2.5 * u, hy - 8 * u)], "#dc2626", 0.6 * u)
        p.poly([(hx, hy), (hx - 2.5 * u, hy - 8 * u), (hx + 2.5 * u, hy - 8 * u)], "#1e293b", 0.6 * u)
        p.dot(hx, hy, 5 * u)


def draw_torso_details(p: Pen, char: dict, tcx: float, T: dict, chin: float, torso_bot: float, HH: float, u: float, facing: int, detail: bool):
    if char.get("belt"):
        for s in (-1, 1):
            p.band([(tcx - s * 0.78 * T["a"], chin - 0.05 * HH), (tcx + s * 0.82 * T["a"], torso_bot - 0.1 * HH)], char["belt"], 5.8 * u, 1.8 * u)
        if detail:
            xc, yc = tcx + 0.02 * T["a"], chin + 0.42 * HH
            p.poly([(xc - 5.5 * u, yc - 5.5 * u), (xc + 5.5 * u, yc - 5.5 * u), (xc + 5.5 * u, yc + 5.5 * u), (xc - 5.5 * u, yc + 5.5 * u)], "#e2c05c", 1.6 * u)
            p.band([(tcx - 0.45 * T["a"], chin - 0.03 * HH), (tcx + 0.45 * T["a"], chin - 0.03 * HH)], "#b91c1c", 9 * u, 1.4 * u)
            for s in (-1, 1):
                p.ell(tcx + s * 0.88 * T["a"], chin + 0.06 * HH, 9 * u, 4.8 * u, "#e2c05c", 1.4 * u)
            p.band([(tcx - 1.2 * T["a"], torso_bot - 0.25 * HH), (tcx + 1.2 * T["a"], torso_bot - 0.25 * HH)], "#27272a", 0.08 * HH, 1.2 * u)
    if char.get("suspenders"):
        for s in (-1, 1):
            p.band([(tcx + s * 0.36 * T["a"], chin - 0.05 * HH), (tcx + s * 0.38 * T["a"], torso_bot + 0.1 * HH)], char["suspenders"], 5 * u, 1.2 * u)
            if detail:
                p.dot(tcx + s * 0.37 * T["a"], chin + 0.46 * HH, 2.8 * u, "#e8c45a")
        if detail:
            p.poly(rrect(tcx - 14 * u, chin + 0.48 * HH, tcx + 14 * u, chin + 0.68 * HH, 4 * u), shade(char["jacket"], 0.88), 1.4 * u)
    if char.get("robe"):
        p.band([(tcx - 0.38 * T["a"], chin - 0.05 * HH), (tcx + 0.28 * T["a"], chin + 0.55 * HH)], "#f1efe6", 8.5 * u, 1.5 * u)
        p.band([(tcx + 0.38 * T["a"], chin - 0.05 * HH), (tcx - 0.28 * T["a"], chin + 0.55 * HH)], "#f1efe6", 8.5 * u, 1.5 * u)
        if detail:
            ex, ey = tcx + 2 * u * facing, chin + 0.48 * HH
            p.ell(ex, ey, 14 * u, 11 * u, "#1e3a5f", 1.8 * u)
            p.arc(ex, ey, 7 * u, 5 * u, 0, 360, 1.6 * u, "#e8c45a")
            p.dot(ex, ey, 2.6 * u, "#e8c45a")
    if char.get("sash"):
        p.band([(tcx - 1.3 * T["a"], torso_bot - 0.32 * HH), (tcx + 1.3 * T["a"], torso_bot - 0.32 * HH)], char["sash"], 0.13 * HH, 1.8 * u)
        if detail:
            p.poly([(tcx - 8 * u, torso_bot - 0.39 * HH), (tcx + 8 * u, torso_bot - 0.39 * HH), (tcx + 8 * u, torso_bot - 0.25 * HH), (tcx - 8 * u, torso_bot - 0.25 * HH)], "#34d399", 1.6 * u)
    if char.get("bandana"):
        p.poly([(tcx - 18 * u, chin + 2 * u), (tcx + 18 * u, chin + 2 * u), (tcx, chin + 30 * u)], char["bandana"], 2 * u)
    if char.get("vest"):
        if detail:
            p.poly([(tcx - 16 * u, chin - 4 * u), (tcx + 16 * u, chin - 4 * u), (tcx, chin + 26 * u)], "#f8fafc", 1.6 * u)
            p.poly([(tcx - 4 * u, chin + 4 * u), (tcx + 4 * u, chin + 4 * u), (tcx + 6 * u, chin + 20 * u), (tcx, chin + 25 * u), (tcx - 6 * u, chin + 20 * u)], "#861b2a", 1.2 * u)
        p.stroke([(tcx, chin + (25 * u if detail else 2 * u)), (tcx, torso_bot)], 2.2 * u, INK)
        p.arc(tcx + 19 * u, torso_bot - 0.36 * HH, 21 * u, 14 * u, 18, 162, 2.2 * u, "#fde68a" if detail else INK)
    if char.get("satchel"):
        p.band([(tcx - 0.85 * T["a"], chin - 0.04 * HH), (tcx + 0.85 * T["a"], torso_bot - 0.14 * HH)], char["satchel"], 6.2 * u, 1.4 * u)
        if detail:
            for s in (-1, 1):
                px, py = tcx + s * 17 * u, chin + 0.36 * HH
                p.poly(rrect(px - 10 * u, py - 8 * u, px + 10 * u, py + 12 * u, 3 * u), shade(char["jacket"], 0.9), 1.4 * u)
                p.stroke([(px - 10 * u, py - 2 * u), (px + 10 * u, py - 2 * u)], 1.3 * u, INK)
                p.dot(px, py - 5 * u, 1.7 * u, "#4a3222")
            p.band([(tcx - 1.2 * T["a"], torso_bot - 0.3 * HH), (tcx + 1.2 * T["a"], torso_bot - 0.3 * HH)], "#5c3b24", 0.09 * HH, 1.2 * u)
    if char["id"] == "kid" and detail:
        p.band([(tcx - 0.52 * T["a"], chin + 0.01 * HH), (tcx + 0.52 * T["a"], chin + 0.01 * HH)], WHITE, 7 * u, 1.4 * u)
        p.poly(rrect(tcx - 20 * u, torso_bot - 0.32 * HH, tcx - 6 * u, torso_bot - 0.16 * HH, 3 * u), shade(char["jacket"], 0.88), 1.4 * u)
        p.poly(rrect(tcx + 6 * u, torso_bot - 0.32 * HH, tcx + 20 * u, torso_bot - 0.16 * HH, 3 * u), shade(char["jacket"], 0.88), 1.4 * u)
    if char.get("buttons"):
        for i in range(4):
            y = chin + (0.24 if char.get("vest") else 0.16) * HH + i * 0.2 * HH
            if char.get("sash") and abs(y - (torso_bot - 0.32 * HH)) < 0.08 * HH:
                continue
            if detail:
                draw_glossy_button(p, tcx + 2 * u * facing, y, 2.7 * u, char["buttons"])
            else:
                p.dot(tcx + 2 * u * facing, y, 2.8 * u, INK)
                p.dot(tcx + 2 * u * facing, y, 2.1 * u, char["buttons"])


# ---------------- Main Character Renderer ----------------
def render_character(
    char_id: str = "soldier",
    pose: str = "march",
    expr: Optional[str] = None,
    prop: Optional[str] = None,
    view: str = "front",
    skin: str = "#fbf8f4",
    light_deg: float = -120.0,
    head_tilt: float = 0.0,
    facing: int = 1,
    seed: int = 3,
    phase: float = 0.18,
    blink: bool = False,
    detail: bool = True,
    scale: float = 1.0,
    bg_color: Optional[str] = None,
    hands: Optional[dict] = None,
    joints: Optional[dict] = None,
    part: Optional[str] = None,
) -> Image.Image:
    """Render a single cartoon character card (600x1000 * scale) as a PIL RGBA Image."""
    char = CHARACTERS[char_id]
    expr = expr or char["default_expr"]
    prop = char["default_prop"] if prop is None else prop
    ss = 2.0
    W_CAN, H_CAN = int(600 * scale * ss), int(1000 * scale * ss)
    img = Image.new("RGBA", (W_CAN, H_CAN), hex_to_rgba(bg_color) if bg_color else (0, 0, 0, 0))
    p = Pen(img, ss * scale)

    Bd = BUILD[char["build"]]
    two = math.pi * 2
    light = rad(light_deg)
    thick = thick_angle(light)
    is_side = (view == "side" or pose in ("swing", "fly", "swim"))
    H = head_blob(seed, Bd["a"], 1) if is_side else head_blob(seed, Bd["a"], facing)
    if is_side:
        H["asym"] = 0.12
        H["rot"] = rad(3)
    W, HH = 2 * H["a"], 2 * H["b"]
    u = W / 100.0
    ow = 5 * u
    sole = 975.0
    jump_y = -abs(math.sin(phase * two)) * 95.0 if pose == "jump" else 0.0
    bob = (
        0.025 * (1 + Bd["torso"] + Bd["legs"]) * HH * math.cos(2 * two * phase) if pose == "march"
        else 0.015 * (1 + Bd["torso"] + Bd["legs"]) * HH * math.cos(2 * two * phase) if pose == "walk"
        else 0.045 * (1 + Bd["torso"] + Bd["legs"]) * HH * math.cos(2 * two * phase) if pose == "run"
        else 0.0
    )

    # Soft ground contact shadow (composited cleanly so opaque --bg alpha is preserved)
    if pose not in ("swing", "fly", "swim", "fall"):
        sh_s = 1.0 - abs(jump_y) / 300.0
        sh_layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh_layer, "RGBA")
        for rx, ry, a in [(98 * sh_s, 18 * sh_s, 30), (70 * sh_s, 13 * sh_s, 52), (42 * sh_s, 8 * sh_s, 72)]:
            sd.ellipse(
                [(300 - rx) * p.ss, (sole + 4 - ry) * p.ss, (300 + rx) * p.ss, (sole + 4 + ry) * p.ss],
                fill=(32, 22, 42, a),
            )
        img.alpha_composite(sh_layer)

    # Apply vertical jump shift via offset on helper layer
    char_layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    cp = Pen(char_layer, p.ss)

    def foot_stroke(a: P2, b: P2, col: str):
        if col != INK:
            cp.stroke([a, b], 7.5 * u + 3, INK)
        cp.stroke([a, b], 7.5 * u, col)
        if detail and col != INK:
            cp.stroke([(a[0], a[1] + 2 * u), (b[0], b[1] + 2 * u)], 2 * u, "#94a3b8")

    if pose == "swing":
        cp.stroke([(300, 40), (175, 760)], 8, "#a07a4c")
        cp.poly(rrect(160, 756, 440, 786, 8), "#b5653f", 7)
        kick = math.sin(phase * two) * 0.8 + 0.2
        _draw_side(cp, char, H, Bd, pose, expr, prop, skin, light, thick, ow, phase, blink, seed, kick, detail, sole)
        cp.stroke([(300, 40), (425, 760)], 8, "#a07a4c")
    elif is_side:
        _draw_side(cp, char, H, Bd, pose, expr, prop, skin, light, thick, ow, phase, blink, seed, 0.0, detail, sole, hands=hands, joints=joints, ss=ss, jump_y=jump_y, scale=scale, part=part)
    else:
        torso_bot = sole - 0.2 * HH if pose == "sit" else sole - Bd["legs"] * HH + bob
        chin = torso_bot - Bd["torso"] * HH
        hc = chin - H["b"]
        crown = hc - H["b"]
        hip_y = torso_bot - 0.12 * HH
        leg_col = mix(char["pants"], INK, 0.55)
        arm_col = mix(char["jacket"], INK, 0.50)
        leg_w = 5.8 * u

        # Legs
        if pose == "sit":
            for side in (-1, 1):
                h, k, f = (300 + side * 15 * u, hip_y), (300 + side * 36 * u, hip_y + 0.2 * HH), (300 + side * 44 * u, sole - 8 * u)
                cp.stroke(curve(h, k, f), leg_w, leg_col)
                foot_stroke((f[0] - side * 2 * u, f[1]), (f[0] + side * 12 * u, f[1] - 5 * u), char["boots"])
        elif pose == "fall":
            fl = math.sin(two * phase * 2) * 28 * u
            fl2 = math.cos(two * phase * 2) * 22 * u
            for i, (h, k, f) in enumerate([
                ((300 - 15 * u, hip_y), (300 - 46 * u - fl * 0.4, hip_y + 0.5 * HH + fl2 * 0.5), (300 - 70 * u - fl, hip_y + 0.68 * HH + fl2)),
                ((300 + 15 * u, hip_y), (300 + 50 * u - fl * 0.4, hip_y + 0.45 * HH - fl2 * 0.5), (300 + 76 * u + fl, hip_y + 0.30 * HH - fl2)),
            ]):
                cp.stroke(curve(h, k, f), leg_w, leg_col)
                foot_stroke(f, (f[0] + (14 if i else -14) * u, f[1] + (-6 if i else 4) * u), char["boots"])
        elif pose == "jump":
            for side in (-1, 1):
                h, k, f = (300 + side * 15 * u, hip_y), (300 + side * 32 * u, hip_y + 0.45 * HH), (300 + side * 26 * u, hip_y + 1.05 * HH)
                cp.stroke(curve(h, k, f), leg_w, leg_col)
                foot_stroke(f, (f[0] + side * 14 * u, f[1] + 2 * u), char["boots"])
        elif char.get("dress"):
            lift = 78 if pose == "run" else 56 if pose == "march" else 36 if pose == "walk" else 0
            sway_x = 18 if pose == "run" else 12 if pose == "march" else 9 if pose == "walk" else 0
            for side, ph in ((-1, 0.0), (1, 0.5)):
                s = math.sin(two * (phase + ph))
                up = max(0.0, s) * lift
                hx, hy = 300 + side * 14 * u, sole - 0.52 * HH
                fx, fy = 300 + side * 14 * u + s * sway_x * u, sole - 4 * u - up
                kx, ky = (hx + fx) / 2 + side * (2 * u + up * 0.14), (hy + fy) / 2 - up * 0.06
                cp.stroke(curve((hx, hy), (kx, ky), (fx, fy)), leg_w, leg_col)
                foot_stroke((fx - side * 3 * u, fy), (fx + side * 13 * u, fy + 0.5 * u), char["boots"])
        else:
            lift = 95 if pose == "run" else 72 if pose == "march" else 36 if pose == "walk" else 0
            for side, ph in ((-1, 0.0), (1, 0.5)):
                up = max(0.0, math.sin(two * (phase + ph))) * lift
                hx, fx = 300 + side * 15 * u, 300 + side * (28 if pose == "run" else 22) * u
                fy = sole - 4 * u - up
                k = ((hx + fx) / 2 + side * (1.5 * u + up * 0.16), (hip_y + fy) / 2 - up * 0.08)
                cp.stroke(curve((hx, hip_y), k, (fx, fy)), leg_w, leg_col)
                foot_stroke((fx - side * 3 * u, fy), (fx + side * 13 * u, fy + 0.5 * u), char["boots"])

        sway = 1.8 * math.sin(two * phase) if pose == "march" else 1.0 * math.sin(two * phase) if pose == "walk" else 4.0 if pose == "run" else -10.0 if pose == "fall" else 0.0
        cp.rot = (rad(sway), 300, hip_y, 0.0, 0.0) if sway else None
        T = {
            "a": (Bd["tw"] / 2) * W / 1.06,
            "b": 0.5 * (torso_bot - (chin - 0.25 * HH)),
            "nTop": 2.2, "nBot": 2.6,
            "egg": 0.17 if char["build"] == "stout" else 0.22 if char.get("robe") else 0.12,
            "asym": 0.04 * facing, "rot": 0.0, "noise": 0.006, "seed": seed + 7,
        }
        tcx, tcy = 300 + 3 * u * facing, torso_bot - T["b"]
        tp = blob_pts(tcx, tcy, T)
        sh = lambda side: (tcx + side * 0.85 * T["a"], chin + 0.12 * HH)
        sw = math.sin(two * phase) if pose in ("march", "walk", "run") else 0.0

        def hang(side: int, fwd: float):
            S = sh(side)
            ex = tcx + side * (1.12 * T["a"] + 4 * u)
            hx = ex + side * 3 * u - side * 6 * u * max(0.0, fwd) + side * 4 * u * max(0.0, -fwd)
            return [S, (ex, S[1] + 0.48 * HH), (hx, chin + 1.04 * HH - abs(fwd) * 9 * u)]

        rifle = (prop == "rifle" and pose not in ("sit", "fall"))
        R0, R1 = (300 + 47 * u, torso_bot + 0.12 * HH), (300 + 64 * u, crown - 0.34 * HH)
        arms = []
        if pose == "sit":
            for side in (-1, 1):
                S = sh(side)
                arms.append(([S, (tcx + side * (1.1 * T["a"] + 6 * u), S[1] + 0.4 * HH), (tcx + side * (1.2 * T["a"] + 10 * u), torso_bot + 0.04 * HH)], False))
        elif pose == "fall":
            af = math.sin(two * phase * 2) * 30 * u
            for side in (-1, 1):
                S = sh(side)
                arms.append(([S, (tcx + side * (1.18 * T["a"] + 16 * u), S[1] - 0.20 * HH + side * af * 0.5),
                              (tcx + side * (1.35 * T["a"] + 30 * u), S[1] - 0.62 * HH + side * af)], False))
        elif pose == "jump":
            for side in (-1, 1):
                S = sh(side)
                arms.append(([S, (tcx + side * (1.15 * T["a"] + 12 * u), S[1] - 0.25 * HH), (tcx + side * (1.3 * T["a"] + 24 * u), S[1] - 0.68 * HH)], False))
        else:
            arms.append((hang(-1, -sw), False))
            if pose == "wave":
                S, wv = sh(1), math.sin(phase * two)
                arms.append(([S, (tcx + 1.1 * T["a"] + 12 * u + 4 * u * wv, S[1] - 0.25 * HH), (tcx + 1.2 * T["a"] + 18 * u + 16 * u * wv, S[1] - 0.68 * HH)], True))
            elif pose == "point":
                S = sh(1)
                arms.append(([S, (tcx + 1.16 * T["a"] + 14 * u, S[1] - 0.04 * HH), (tcx + 1.38 * T["a"] + 36 * u, S[1] - 0.12 * HH)], True))
            elif rifle:
                S = sh(1)
                arms.append(([S, (tcx + 1.12 * T["a"] + 5 * u, S[1] + 0.45 * HH), lerp2(R0, R1, 0.1)], False))
            elif prop and prop != "none":
                S = sh(1)
                arms.append(([S, (tcx + 1.08 * T["a"] + 6 * u, S[1] + 0.42 * HH), (tcx + 0.56 * T["a"] + (30 * u if prop == "cane" else 0), S[1] + 0.44 * HH)], True))
            else:
                arms.append((hang(1, sw), False))

        # hands = {"L"/"R": (x from torso centre, y from shoulder)}; arms order is [left, right]
        for i, key, side in ((0, "L", -1), (1, "R", 1)):
            if hands and key in hands:
                S = sh(side)
                end = (tcx + hands[key][0], S[1] + hands[key][1])
                elbow = ((S[0] + end[0]) / 2 + side * 22 * u, (S[1] + end[1]) / 2 + 14 * u)
                arms[i] = ([S, elbow, end], True)
        if joints is not None:
            for side_name, (pts, _) in zip(("left", "right"), arms):
                for jname, pt in ((f"shoulder_{side_name}", pts[0]), (f"elbow_{side_name}", pts[1]), (f"hand_{side_name}", pts[2])):
                    x, y = cp.P(*pt)
                    joints[jname] = (x / ss, y / ss + jump_y * scale)
            for jname, pt in (("head", (300, (crown + chin) / 2)), ("torso", (tcx, tcy))):
                x, y = cp.P(*pt)
                joints[jname] = (x / ss, y / ss + jump_y * scale)

        def draw_arm(pts):
            cp.stroke(curve(pts[0], pts[1], pts[2]), 5.2 * u, arm_col)
            cp.dot(pts[2][0], pts[2][1], 5.5 * u)

        front_prop = None
        for pts, is_front in arms:
            if not is_front:
                draw_arm(pts)
        if rifle:
            hx, hy = arms[1][0][2]
            if pose == "point":
                front_prop = ("rifle", (hx - 54 * u, hy + 18 * u), (hx + 34 * u, hy - 11 * u), hx, hy)
            elif pose == "wave":
                front_prop = ("rifle", (hx - 8 * u, hy + 30 * u), (hx + 4 * u, hy - 96 * u), hx, hy)
            elif pose == "jump":
                front_prop = ("rifle", (hx - 8 * u, hy + 20 * u), (hx + 40 * u, hy - 140 * u), hx, hy)
            else:
                front_prop = ("rifle", R0, R1, hx, hy)

        # Torso / Dress
        if char.get("dress") and pose not in ("sit", "fall"):
            hem_off = 0.56 * HH if pose == "run" else 0.50 * HH if pose == "march" else 0.46 * HH if pose == "walk" else 0.38 * HH
            D = {"a": 0.5 * W * 0.96, "b": 0.5 * ((sole - hem_off) - (chin - 0.2 * HH)), "nTop": 2.0, "nBot": 3.0, "egg": 0.36, "asym": 0.03 * facing, "rot": 0.0, "noise": 0.006, "seed": seed + 9}
            dp = blob_pts(300, sole - hem_off - D["b"], D)
            cp.grad_fill(dp, char["dress"], mul(char["dress"], SH_CLOTH), light)
            if detail:
                def _dress_det(lp: Pen):
                    for dx in (-32, -12, 12, 32):
                        lp.stroke([(300 + dx * 0.65 * u, chin + 0.6 * HH), (300 + dx * u, sole - hem_off)], 1.4 * u, INK, 60)
                    lp.dashed([(300 - 46 * u, sole - hem_off - 0.06 * HH), (300 + 46 * u, sole - hem_off - 0.06 * HH)], 2.2 * u, 5 * u, 4 * u, "#fce7f3", 230)
                    lp.band([(300 - 48 * u, chin + 0.52 * HH), (300 + 48 * u, chin + 0.52 * HH)], "#f9a8d4", 7 * u, 1.4 * u)
                cp.clip_draw(dp, _dress_det)
            cp.ink_ring(dp, ow, thick)
            Sw = {"a": 0.38 * W, "b": 0.29 * HH, "nTop": 2.2, "nBot": 2.4, "egg": 0.1, "asym": 0.0, "rot": 0.0, "noise": 0.006, "seed": seed + 8}
            sp = blob_pts(300, chin + 0.12 * HH, Sw)
            cp.grad_fill(sp, char["jacket"], mul(char["jacket"], SH_CLOTH), light)
            if detail:
                cp.clip_draw(sp, lambda lp: lp.arc(300, chin - 0.02 * HH, 26 * u, 12 * u, 10, 170, 9 * u, "#fce7f3"))
            cp.ink_ring(sp, ow * 0.9, thick)
        else:
            cp.grad_fill(tp, char["jacket"], mul(char["jacket"], SH_CLOTH), light)
            cp.clip_draw(tp, lambda lp: draw_torso_details(lp, char, tcx, T, chin, torso_bot, HH, u, facing, detail))
            cp.ink_ring(tp, ow, thick)

        for pts, is_front in arms:
            if is_front:
                draw_arm(pts)
                if prop and prop not in ("none", "rifle"):
                    front_prop = (prop, None, None, pts[2][0], pts[2][1])

        # Head + Hat + Face
        Ah = sway + head_tilt
        cpx, cpy = rot_about((300, chin), rad(sway), (300, hip_y))
        cp.rot = (rad(Ah), 300, chin, cpx - 300, cpy - chin) if Ah else None
        hp = blob_pts(300, hc, H)
        cp.shaded_fill(hp, skin, mul(skin, SH_WHITE if skin == "#fbf8f4" else SH_SKIN), light, H["a"])
        cp.ink_ring(hp, ow, thick)
        draw_hat(cp, char, hp, H, 300, hc, light, seed, facing, False, detail)

        F = FACE.get(expr, FACE["neutral"])
        fx, ex, ey = 300 + 7 * u * facing, (12 if F["eye"][0] == "shock" else 13) * u, hc
        brim = char.get("hat") in ("shako", "tophat", "engcap", "fedora")
        for side in (-1, 1):
            x = fx + side * ex
            kind = "dash" if blink else F["eye"][1 if (side == facing if facing else side > 0) else 0]
            draw_eye(cp, kind, x, ey, u, side, facing * 0.4)
            dI, dO = F["brow"]
            by = ey - (17 if brim else 20) * u
            if kind == "shock":
                cp.arc(x, by - 6 * u, 9 * u, 3 * u, 200, 340, 4 * u)
            else:
                cp.taper((x - side * 8.5 * u, by + dI * u), (x + side * 8.5 * u, by + dO * u), 5 * u, 2.5 * u)
        mx, my = 300 + 8 * u * facing, hc + 20 * u
        draw_mouth(cp, F["mouth"], mx, my, u)
        if char.get("moustache"):
            for s in (-1, 1):
                cp.taper((mx + s * 1.5 * u, hc + 12.5 * u), (mx + s * 19 * u, hc + 11 * u), 5.6 * u, 1.6 * u, char["moustache"])
        if expr == "nervous":
            cp.ell(300 + 39 * u * (facing or 1), hc - 22 * u, 3.2 * u, 5.2 * u, "#9fd4ff", 2 * u)

        # FRONT-MOST PROP LAYER (always on top of body, head, hat, and face)
        cp.rot = (rad(sway), 300, hip_y, 0.0, 0.0) if sway else None
        if front_prop:
            kind, p0, p1, hx, hy = front_prop
            if kind == "rifle":
                cp.band([p0, p1], "#7a4b2a", 5.4 * u, 1.5 * u)
                cp.band([lerp2(p0, p1, 0.56), p1], "#94a3b8", 2.8 * u, 1.2 * u)
                if detail:
                    for t in (0.34, 0.56, 0.78):
                        bp = lerp2(p0, p1, t)
                        cp.dot(bp[0], bp[1], 3.4 * u, "#e2c05c")
                cp.dot(hx, hy, 5.5 * u)
            else:
                draw_prop(cp, kind, hx, hy, u, phase, False, detail)
        cp.rot = None

    img.alpha_composite(char_layer, (0, int(round(jump_y * p.ss))))
    return img.resize((int(600 * scale), int(1000 * scale)), Image.Resampling.LANCZOS)


def _draw_side(p: Pen, char: dict, H: dict, Bd: dict, pose: str, expr: str, prop: str, skin: str, light: float, thick: float, ow: float, phase: float, blink: bool, seed: int, kick: float, detail: bool, sole: float, hands: Optional[dict] = None, joints: Optional[dict] = None, ss: float = 2.0, jump_y: float = 0.0, scale: float = 1.0, part: Optional[str] = None):
    main = p
    if part:  # fly/swim: body and head go to separate layers
        spare = Pen(Image.new("RGBA", main.img.size), main.ss)
        p = spare if part == "head" else main
    W, HH = 2 * H["a"], 2 * H["b"]
    u = W / 100.0
    ank_y = sole - 4 * u
    leg_len = (Bd["legs"] + 0.12) * HH - 4 * u
    hip_y = 733.0 if pose == "swing" else ank_y - leg_len * 0.96
    torso_bot = hip_y + 0.12 * HH
    chin = torso_bot - Bd["torso"] * HH
    hc = chin - H["b"]
    near_col, far_col = mix(char["pants"], INK, 0.55), mix(char["pants"], INK, 0.75)

    def foot_stroke(a: P2, b: P2, col: str):
        if col != INK:
            p.stroke([a, b], 7.5 * u + 3, INK)
        p.stroke([a, b], 7.5 * u, col)

    p.rot = None
    if pose == "swing":
        a = rad(55 * kick)
        for dx, near in ((-6, False), (0, True)):
            knee = (300 + leg_len * 0.48 + dx * u, hip_y + 6 * u)
            ank = (knee[0] + leg_len * 0.48 * math.sin(a), knee[1] + leg_len * 0.48 * math.cos(a))
            p.stroke([(300 + dx * u, hip_y), knee, ank], 5.8 * u, near_col if near else far_col)
            foot_stroke(ank, (ank[0] + 13 * u, ank[1] + 2 * u), char["boots"])
    elif pose in ("fly", "swim"):
        k_amp = 42 * u if pose == "swim" else 20 * u
        k_freq = 4 if pose == "swim" else 2
        for sgn, near in ((-1, False), (1, True)):
            kick_x = math.sin(phase * math.pi * k_freq + (0 if near else math.pi)) * k_amp
            knee = (300 + kick_x * 0.45 + (0 if near else -8 * u), hip_y + leg_len * 0.48)
            ank = (300 + kick_x + (0 if near else -12 * u), ank_y - abs(kick_x) * 0.15)
            p.stroke([(300 + (0 if near else -6 * u), hip_y), knee, ank], 5.8 * u, near_col if near else far_col)
            foot_stroke(ank, (ank[0] + 10 * u, ank[1] + 6 * u), char["boots"])
    else:
        swing = math.sin(phase * math.pi * 2) * (85 if pose == "run" else 65 if pose == "march" else 40) if pose in ("walk", "march", "run") else 0.0
        for sgn, near in ((-1, False), (1, True)):
            fx = 300 + sgn * swing
            fy = ank_y - max(0.0, sgn * swing * 0.35)
            knee = ((300 + fx) / 2 + 12 * u, (hip_y + fy) / 2)
            p.stroke([(300 + (0 if near else -5 * u), hip_y), knee, (fx, fy)], 5.8 * u, near_col if near else far_col)
            foot_stroke((fx - 3 * u, fy), (fx + 14 * u, fy), char["boots"])

    lean = 12.0 if pose == "run" else 5.0 if pose in ("march", "walk") else 0.0
    p.rot = (rad(lean), 300, hip_y, 0.0, 0.0) if lean else None
    T = {"a": (0.36 if char["build"] == "stout" else 0.31) * W, "b": 0.5 * (torso_bot - (chin - 0.25 * HH)), "nTop": 2.2, "nBot": 2.5, "egg": 0.1, "asym": 0.06, "rot": 0.0, "noise": 0.006, "seed": seed + 7}
    tcx, tcy = 300 + 2 * u, torso_bot - T["b"]
    tp = blob_pts(tcx, tcy, T)

    if char.get("dress") and pose != "swing":
        D = {"a": 0.42 * W, "b": 0.5 * ((sole - 0.36 * HH) - (chin - 0.18 * HH)), "nTop": 2.0, "nBot": 3.0, "egg": 0.34, "asym": 0.05, "rot": 0.0, "noise": 0.006, "seed": seed + 9}
        dp = blob_pts(tcx, sole - 0.36 * HH - D["b"], D)
        p.grad_fill(dp, char["dress"], mul(char["dress"], SH_CLOTH), light)
        if detail:
            p.clip_draw(dp, lambda lp: lp.band([(tcx - 42 * u, chin + 0.52 * HH), (tcx + 42 * u, chin + 0.52 * HH)], "#f9a8d4", 7 * u, 1.4 * u))
        p.ink_ring(dp, ow, thick)
    else:
        p.grad_fill(tp, char["jacket"], mul(char["jacket"], SH_CLOTH), light)
        p.clip_draw(tp, lambda lp: (
            lp.band([(tcx - 0.65 * T["a"], chin - 0.05 * HH), (tcx + 0.75 * T["a"], torso_bot - 0.1 * HH)], char["belt"], 5.5 * u, 1.8 * u) if char.get("belt") else None,
            lp.band([(tcx - 1.3 * T["a"], torso_bot - 0.32 * HH), (tcx + 1.3 * T["a"], torso_bot - 0.32 * HH)], char["sash"], 0.13 * HH, 1.8 * u) if char.get("sash") else None,
        ))
        p.ink_ring(tp, ow, thick)

    S = (tcx + 0.05 * T["a"], chin + 0.14 * HH)
    arm_sw = math.sin(phase * math.pi * 2) * (58 if pose == "run" else 34) if pose in ("walk", "march", "run") else 0.0
    if hands:
        key = "R" if "R" in hands else "L"
        reach = max(78 * u, abs(hands[key][0]) * 1.1) if len(hands) == 2 else max(48 * u, abs(hands[key][0]) * 0.78)
        arm_end = (S[0] + reach, S[1] + hands[key][1] * (0.55 if len(hands) == 2 else 0.72))
    elif pose == "swing":
        arm_end = (300 + 18 * u, chin - 0.28 * HH)
    elif pose == "point":
        arm_end = (S[0] + 62 * u, S[1] - 6 * u)
    elif pose == "fly":
        flap = math.sin(phase * math.pi * 2) * 8 * u
        arm_end = (S[0] + 62 * u + flap, max(24.0, chin - 2.3 * HH))  # well past the head
        fS = (S[0] - 8 * u, S[1] + 6 * u)
        fend = (S[0] + 88 * u - flap, max(24.0, chin - 2.1 * HH))
        p.stroke(curve(fS, (S[0] + 100 * u, chin - 0.3 * HH), fend), 5.0 * u, mix(char["jacket"], INK, 0.7))
        p.dot(fend[0], fend[1], 5.4 * u)
    elif pose == "swim":
        ang = phase * math.pi * 2
        def stroke_end(a):  # -x is up (out of the water) after the body is laid flat
            return (S[0] - 115 * u * math.sin(a), S[1] - 70 * u * math.cos(a))
        arm_end = stroke_end(ang)
        fS = (S[0] - 8 * u, S[1] + 4 * u)
        fend = stroke_end(ang + math.pi)
        p.stroke(curve(fS, ((fS[0] + fend[0]) / 2 - 12 * u, (fS[1] + fend[1]) / 2), fend), 5.0 * u, mix(char["jacket"], INK, 0.7))
        p.dot(fend[0], fend[1], 5.4 * u)
    elif pose == "wave":
        arm_end = (S[0] + 38 * u, S[1] - 46 * u)
    else:
        arm_end = (S[0] + 24 * u - arm_sw, S[1] + 0.72 * HH)
    elbow = ((S[0] + arm_end[0]) / 2 + 8 * u, (S[1] + arm_end[1]) / 2 + 8 * u)
    if pose == "fly" and not hands:
        elbow = (S[0] + 78 * u, chin - 0.4 * HH)
    if hands and len(hands) == 2:
        fS = (S[0] - 8 * u, S[1] + 2 * u)
        fend = (arm_end[0] + 6 * u, arm_end[1] - 4 * u)
        p.stroke(curve(fS, ((fS[0] + fend[0]) / 2 + 6 * u, (fS[1] + fend[1]) / 2 + 6 * u), fend), 5.0 * u, mix(char["jacket"], INK, 0.7))
        p.dot(fend[0], fend[1], 5.2 * u)
    p.stroke(curve(S, elbow, arm_end), 5.2 * u, mix(char["jacket"], INK, 0.5))
    p.dot(arm_end[0], arm_end[1], 5.5 * u)
    if joints is not None:
        for jname, pt in (("shoulder_right", S), ("elbow_right", elbow), ("hand_right", arm_end),
                          ("shoulder_left", S), ("elbow_left", elbow), ("hand_left", arm_end),
                          ("head", (300 + 4 * u, hc)), ("torso", (tcx, tcy))):
            jx, jy = p.P(*pt)
            joints[jname] = (jx / ss, jy / ss + jump_y * scale)

    if part:
        p = main if part == "head" else spare
    hx = 300 + 4 * u
    hp = blob_pts(hx, hc, H)
    p.shaded_fill(hp, skin, mul(skin, SH_WHITE if skin == "#fbf8f4" else SH_SKIN), light, H["a"])
    p.ink_ring(hp, ow, thick)
    draw_hat(p, char, hp, H, hx, hc, light, seed, 1, True, detail)

    F = FACE.get(expr, FACE["neutral"])
    ex, ey = hx + 27 * u, hc
    kind = "dash" if blink else F["eye"][1]
    draw_eye(p, kind, ex, ey, u, 1, 0.6)
    dI, dO = F["brow"]
    by = ey - 18 * u
    if kind == "shock":
        p.arc(ex, by - 6 * u, 9 * u, 3 * u, 200, 340, 4 * u)
    else:
        p.taper((ex + 8 * u, by + dI * u), (ex - 7 * u, by - u + dO * u), 5 * u, 2.5 * u)
    p.stroke([(hx + 44 * u, hc + 4 * u), (hx + 47.5 * u, hc + 9 * u), (hx + 43 * u, hc + 10 * u)], 3 * u)
    draw_mouth(p, F["mouth"], hx + 33 * u, hc + 21 * u, u, 0.62)
    if char.get("moustache"):
        p.taper((hx + 41 * u, hc + 13.5 * u), (hx + 25 * u, hc + 12 * u), 5.2 * u, 1.6 * u, char["moustache"])

    # Front-most prop layer in side view
    if prop and prop != "none":
        if prop == "rifle":
            p0 = (arm_end[0] - 62 * u, arm_end[1] + 18 * u) if pose == "point" else (arm_end[0] - 8 * u, arm_end[1] + 28 * u)
            p1 = (arm_end[0] + 54 * u, arm_end[1] - 14 * u) if pose == "point" else (arm_end[0] + 14 * u, arm_end[1] - 110 * u)
            p.band([p0, p1], "#7a4b2a", 5.4 * u, 1.5 * u)
            p.band([lerp2(p0, p1, 0.56), p1], "#94a3b8", 2.8 * u, 1.2 * u)
            if detail:
                for t in (0.34, 0.56, 0.78):
                    bp = lerp2(p0, p1, t)
                    p.dot(bp[0], bp[1], 3.4 * u, "#e2c05c")
            p.dot(arm_end[0], arm_end[1], 5.5 * u)
        else:
            draw_prop(p, prop, arm_end[0], arm_end[1], u, phase, True, detail)
    p.rot = None


# ---------------- Contact Sheet & GIF CLI ----------------
def save_all_sheet(out_path: str):
    from PIL import ImageDraw as IDraw, ImageFont
    cards = [
        ("scholar",   "point", "shock",        "scroll",   "#fbf8f4", 1,  2, "#e9dcc9"),
        ("gentleman", "stand", "stern",        "cane",     "#fbf8f4", -1, 4, "#c9dbf2"),
        ("engineer",  "wave",  "smile_closed", "flag",     "#fbf8f4", 1,  6, "#f4dbc6"),
        ("soldier",   "point", "stern",        "rifle",    "#ffe2c2", 1,  8, "#c4dcf5"),
        ("lady",      "walk",  "smile",        "teacup",   "#fbf8f4", -1, 12,"#f8e0e8"),
        ("explorer",  "point", "smile",        "compass",  "#f5c9a0", 1,  9, "#e4ebd2"),
        ("townsfolk", "wave",  "relief",       "none",     "#fbf8f4", -1, 11,"#f3d6c0"),
        ("kid",       "jump",  "grin",         "icecream", "#ffe2c2", 1,  5, "#d2e8f8"),
    ]
    cw, ch, pad, hdr, foot = 300, 460, 16, 64, 42
    cols, rows = 4, 2
    sheet = Image.new("RGB", (pad + cols * (cw + pad), hdr + pad + rows * (ch + foot + pad)), (14, 18, 26))
    d = IDraw.Draw(sheet)
    fp = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    ft = ImageFont.truetype(fp, 24) if os.path.exists(fp) else ImageFont.load_default()
    fl = ImageFont.truetype(fp, 15) if os.path.exists(fp) else ImageFont.load_default()
    d.text((pad, 18), "Python Generated Cast v3.1 (Pure Pillow - Zero Browser)", fill=(248, 250, 252), font=ft)
    for i, (cid, pose, expr, prop, skin, facing, seed, bg) in enumerate(cards):
        r, c = divmod(i, cols)
        x, y = pad + c * (cw + pad), hdr + pad + r * (ch + foot + pad)
        im = render_character(cid, pose=pose, expr=expr, prop=prop, skin=skin, facing=facing, seed=seed, phase=0.22, scale=0.46)
        card = Image.new("RGBA", (cw, ch), hex_to_rgba(bg))
        card.alpha_composite(im, ((cw - im.width) // 2, (ch - im.height) // 2))
        d.rounded_rectangle([x, y, x + cw, y + ch + foot], radius=12, fill=(22, 29, 42), outline=(56, 70, 94), width=2)
        sheet.paste(card.convert("RGB"), (x, y))
        d.text((x + 12, y + ch + 11), f"{CHARACTERS[cid]['name']} ({pose})", fill=(241, 245, 249), font=fl)
    sheet.save(out_path, "JPEG", quality=92)


def main():
    ap = argparse.ArgumentParser(description="High-Detail Cartoon Character Generator (v3.1)")
    ap.add_argument("--char", choices=list(CHARACTERS.keys()), default="soldier")
    ap.add_argument("--pose", choices=POSES, default="march")
    ap.add_argument("--expr", choices=list(FACE.keys()), default=None)
    ap.add_argument("--prop", choices=PROPS, default=None)
    ap.add_argument("--view", choices=["front", "side"], default="front")
    ap.add_argument("--skin", default="#fbf8f4")
    ap.add_argument("--facing", type=int, choices=[-1, 0, 1], default=1)
    ap.add_argument("--seed", type=int, default=3)
    ap.add_argument("--phase", type=float, default=0.18)
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--bg", default=None, help="Optional hex background, e.g. #e9dcc9")
    ap.add_argument("--classic", action="store_true", help="Disable high-detail trims")
    ap.add_argument("--out", default="character.png")
    ap.add_argument("--gif", default=None, help="Export animated GIF path")
    ap.add_argument("--frames", type=int, default=12, help="Frames for GIF animation")
    ap.add_argument("--all-sheet", default=None, help="Render all 8 characters into a JPG sheet")
    args = ap.parse_args()

    if args.all_sheet:
        save_all_sheet(args.all_sheet)
        print("Saved sheet:", args.all_sheet)
        return

    if args.gif:
        frames = [
            render_character(
                args.char, pose=args.pose, expr=args.expr, prop=args.prop,
                view=args.view, skin=args.skin, facing=args.facing, seed=args.seed,
                phase=i / args.frames, detail=not args.classic, scale=args.scale,
                bg_color=args.bg or "#dbeafe",
            ).convert("RGB")
            for i in range(args.frames)
        ]
        frames[0].save(args.gif, save_all=True, append_images=frames[1:], duration=80, loop=0)
        print("Saved GIF:", args.gif)
        return

    img = render_character(
        args.char, pose=args.pose, expr=args.expr, prop=args.prop,
        view=args.view, skin=args.skin, facing=args.facing, seed=args.seed,
        phase=args.phase, detail=not args.classic, scale=args.scale, bg_color=args.bg,
    )
    img.save(args.out, "PNG")
    print("Saved PNG:", args.out)


if __name__ == "__main__":
    main()