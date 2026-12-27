#!/usr/bin/env python3
"""AI Video Studio: JSON scene -> check -> MP4. Commands: check, render, assets, save, drive, palette, serve"""
import argparse, json, math, os, random, shutil, subprocess, sys
from functools import lru_cache
from PIL import Image, ImageChops, ImageDraw
import Cartoon_Char_Gen as cg

ROOT = os.path.dirname(os.path.abspath(__file__))
LIB, OUT = os.path.join(ROOT, "library"), os.path.join(ROOT, "out")
INK = cg.INK
THEMES = {"day": ("#aee2ff", "#8ccf6a"), "sunset": ("#ffb482", "#9a6a5a"), "night": ("#1f2650", "#2f4a45"),
          "candy": ("#ffd6ec", "#b8e8c8"), "space": ("#0d0b24", "#2a2448"), "storm": ("#6b7488", "#4d6150")}
ACTIONS = {"stand": "stand", "walk": "walk", "run": "run", "march": "march", "wave": "wave", "point": "point",
           "sit": "sit", "jump": "jump", "fall": "fall", "fly": "fly", "swim": "swim"}
WEATHER = ["none", "rain", "storm", "wind", "snow"]

# ---------- assets: name -> (width, height, mass, hands, grip(x,y fraction), solid) ----------
ASSETS = {
    "candy": (90, 50, .1, 1, (.15, .5), True), "icecream": (60, 110, .2, 1, (.5, .85), True),
    "phone": (50, 90, .2, 1, (.5, .75), True), "shirt": (150, 130, .3, 2, (.5, .25), True),
    "ball": (90, 90, .5, 1, (.5, .9), True), "box": (130, 110, 3, 2, (.5, .6), True),
    "rock": (140, 90, 20, 2, (.5, .5), True), "tree": (260, 420, 500, 0, (.5, .7), True),
    "building": (260, 560, 9999, 0, (.5, .5), False), "water": (720, 240, 9999, 0, (.5, .5), False),
    "solar_system": (600, 600, 9999, 0, (.5, .5), False), "sun": (180, 180, 9999, 0, (.5, .5), False),
}

def draw_asset(name, t=0.0):
    custom = load_custom(name)
    w, h = custom["size"] if custom else ASSETS[name][:2]
    im = Image.new("RGBA", (w, h)); d = ImageDraw.Draw(im)
    o = dict(outline=INK, width=5)
    if custom:
        for kind, xy, color in custom["shapes"]:
            if kind == "polygon": d.polygon([tuple(p) for p in xy], fill=color, outline=INK)
            else: getattr(d, kind)(xy, fill=color, **o)
    elif name == "candy":
        d.polygon([(0, 8), (32, 25), (0, 42)], fill="#ff8fb1", outline=INK, width=4)
        d.polygon([(89, 8), (58, 25), (89, 42)], fill="#ff8fb1", outline=INK, width=4)
        d.line((4, 18, 24, 25), fill="#ffc1d6", width=2)
        d.line((85, 18, 66, 25), fill="#ffc1d6", width=2)
        d.ellipse((19, 4, 71, 46), fill="#ff4f7b", **o)
        d.arc((27, 10, 63, 40), 200, 340, fill="#ff9fb8", width=4)
        d.ellipse((30, 11, 42, 19), fill="#ffe4ec")
    elif name == "icecream":
        d.polygon([(11, 50), (49, 50), (30, 108)], fill="#df9e52", outline=INK, width=4)
        for yy in range(60, 100, 10):
            dx = max(2, int((108 - yy) * 0.28))
            d.line((30 - dx, yy, 30 + dx, yy + 6), fill="#b97834", width=2)
            d.line((30 + dx, yy, 30 - dx, yy + 6), fill="#b97834", width=2)
        d.ellipse((4, 8, 56, 60), fill="#f5b7cf", **o)
        d.ellipse((12, 10, 48, 34), fill="#fbd8e6")
        d.ellipse((23, 2, 37, 16), fill="#e63e5d", outline=INK, width=3)
    elif name == "phone":
        d.rounded_rectangle((0, 0, 49, 89), 10, fill="#2b2d3a", **o)
        d.rounded_rectangle((7, 11, 42, 72), 4, fill="#63c7f7", outline=INK, width=2)
        d.polygon([(9, 13), (28, 13), (9, 46)], fill="#a9e7ff")
        d.rounded_rectangle((12, 20, 22, 30), 2, fill="#ff8fb1")
        d.rounded_rectangle((26, 20, 36, 30), 2, fill="#ffd84d")
        d.rounded_rectangle((12, 34, 36, 42), 2, fill="#ffffff")
        d.line((19, 79, 31, 79), fill="#eef2f7", width=3)
    elif name == "shirt":
        # Rounded classic t-shirt with ribbed collar, sleeve cuffs, pocket, and fold shadow
        body = [(42, 10), (108, 10), (146, 36), (128, 66), (112, 54), (112, 125), (38, 125), (38, 54), (22, 66), (4, 36)]
        d.polygon(body, fill="#4a8be8", outline=INK, width=5)
        d.polygon([(94, 12), (108, 10), (146, 36), (128, 66), (112, 54), (112, 123), (94, 123)], fill="#346ec2")
        d.line((18, 42, 38, 54), fill="#7cb1f7", width=4)
        d.line((132, 42, 112, 54), fill="#29579c", width=4)
        d.line((40, 115, 110, 115), fill="#7cb1f7", width=4)
        d.pieslice((52, -4, 98, 30), 0, 180, fill="#244f8c", outline=INK, width=4)
        d.arc((48, -2, 102, 35), 10, 170, fill="#7cb1f7", width=4)
        d.rounded_rectangle((84, 46, 104, 66), 3, fill="#3b78cf", outline=INK, width=3)
        d.line((84, 52, 104, 52), fill=INK, width=2)
        d.polygon(body, outline=INK, width=5)
    elif name == "ball":
        # Crisp multi-panel cartoon beach/sports ball with glossy highlight
        d.ellipse((2, 2, 87, 87), fill="#f25749", outline=INK, width=5)
        d.pieslice((2, 2, 87, 87), -20, 70, fill="#ffd84d", outline=INK, width=4)
        d.pieslice((2, 2, 87, 87), 110, 210, fill="#4aa8e0", outline=INK, width=4)
        d.pieslice((2, 2, 87, 87), 210, 290, fill="#ffffff", outline=INK, width=4)
        d.ellipse((35, 35, 54, 54), fill="#ffffff", outline=INK, width=4)
        d.arc((7, 7, 82, 82), 18, 125, fill=(33, 22, 48, 95), width=9)
        d.ellipse((15, 12, 32, 26), fill=(255, 255, 255, 225))
        d.ellipse((2, 2, 87, 87), outline=INK, width=5)
    elif name == "box":
        d.rectangle((0, 0, 129, 109), fill="#c99457", **o)
        d.rectangle((92, 3, 127, 107), fill="#ad7a43")
        d.rectangle((0, 0, 129, 26), fill="#dca96d", outline=INK, width=4)
        d.rectangle((54, 2, 76, 107), fill="#f0d295", outline=INK, width=2)
    elif name == "rock":
        pts = [(2, 88), (20, 30), (60, 3), (112, 18), (138, 88)]
        d.polygon(pts, fill="#8b909c", outline=INK, width=5)
        d.polygon([(60, 3), (112, 18), (138, 88), (74, 88)], fill="#6c7280")
        d.polygon(pts, outline=INK, width=5)
        d.polygon([(26, 34), (58, 12), (66, 26), (38, 42)], fill="#aeb4c0")
    elif name == "tree":
        d.rectangle((108, 210, 152, 418), fill="#8a5a34", **o)
        d.rectangle((132, 212, 150, 416), fill="#6b4425")
        d.line((120, 240, 120, 360), fill="#52331b", width=3)
        for box, col in (((10, 90, 160, 250), "#2e7e4b"), ((100, 90, 250, 250), "#2e7e4b"),
                         ((50, 5, 210, 180), "#3e9b5f"), ((65, 20, 160, 110), "#63c17c")):
            d.ellipse(box, fill=col, **({} if col == "#63c17c" else o))
    elif name == "building":
        d.rectangle((0, 0, 259, 559), fill="#d9a38f", **o)
        d.rectangle((210, 3, 257, 557), fill="#be8470")
        d.rectangle((0, 0, 259, 24), fill="#b97b68", outline=INK, width=4)
        for y in range(44, 470, 80):
            for x in (28, 106, 184):
                d.rectangle((x, y, x + 46, y + 52), fill="#9bd8fa", outline=INK, width=4)
                d.polygon([(x + 4, y + 4), (x + 26, y + 4), (x + 4, y + 32)], fill="#dff4ff")
        d.rounded_rectangle((96, 488, 164, 558), 8, fill="#6e4b3a", outline=INK, width=4)
        d.ellipse((146, 520, 154, 528), fill="#ffd84d")
    elif name == "water":
        for k, (color, foam) in enumerate((("#7cc7f2", "#e8f8ff"), ("#4aa8e0", "#c4ecff"), ("#2f86c4", "#98d8f7"))):
            top = 25 + k * 45
            pts = [(x, top + 14 * math.sin(x / 55 + t * (2 + k) + k)) for x in range(0, 731, 10)]
            d.polygon(pts + [(730, 240), (0, 240)], fill=color)
            d.line(pts, fill=foam, width=5 if k == 0 else 3)
    elif name == "sun":
        d.ellipse((4, 4, 176, 176), fill=(255, 224, 102, 110))
        d.ellipse((24, 24, 156, 156), fill="#ffd84d", **o)
        d.arc((40, 38, 128, 126), 190, 300, fill="#fff2b2", width=7)
    elif name == "solar_system":
        c = 300
        d.ellipse((c - 54, c - 54, c + 54, c + 54), fill=(255, 216, 77, 110))
        d.ellipse((c - 36, c - 36, c + 36, c + 36), fill="#ffd84d", **o)
        for i, (color, r) in enumerate(zip(("#b9b1a8", "#e8b86d", "#4f8fe8", "#d9603b", "#d8a978", "#e3cf8e", "#8fd6dc", "#4966c9"),
                                           (7, 11, 12, 9, 24, 20, 15, 15))):
            R = 58 + i * 31; a = t * 2 / (1 + i * .6) + i * 2.1
            d.ellipse((c - R, c - R, c + R, c + R), outline=(255, 255, 255, 150), width=5)
            d.ellipse((c - R, c - R, c + R, c + R), outline=(65, 56, 92, 190), width=2)
            x, y = c + R * math.cos(a), c + R * math.sin(a)
            if i == 5:  # Saturn back ring (visible on light & dark sky)
                d.arc((x - r * 2.1, y - r * 0.72, x + r * 2.1, y + r * 0.72), 180, 360, fill=INK, width=9)
                d.arc((x - r * 2.1, y - r * 0.72, x + r * 2.1, y + r * 0.72), 180, 360, fill="#f5d98a", width=5)
            d.ellipse((x - r, y - r, x + r, y + r), fill=color, outline=INK, width=3)
            if i == 5:  # Saturn front ring
                d.arc((x - r * 2.1, y - r * 0.72, x + r * 2.1, y + r * 0.72), 0, 180, fill=INK, width=9)
                d.arc((x - r * 2.1, y - r * 0.72, x + r * 2.1, y + r * 0.72), 0, 180, fill="#f5d98a", width=5)
    return im

def load_custom(name):
    path = os.path.join(LIB, os.path.basename(name) + ".json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f: return json.load(f)

def info(name):
    c = load_custom(name)
    if c: return (*c["size"], c.get("mass", 1), c.get("hands", 1), tuple(c.get("grip", (.5, .5))), c.get("solid", True))
    return ASSETS[name]

# ---------- validation ----------
def validate(s):
    errs = []
    bad = lambda m: errs.append({"type": "scene", "message": m})
    if s.get("theme", "day") not in THEMES: bad("theme must be one of " + ", ".join(THEMES))
    if s.get("weather", {}).get("type", "none") not in WEATHER: bad("weather.type must be one of " + ", ".join(WEATHER))
    if not 0 < s.get("duration", 3) <= 60: bad("duration must be 0-60 seconds")
    ids = []
    for c in s.get("characters", []):
        ids.append(c.get("id"))
        if c.get("char", "kid") not in cg.CHARACTERS: bad(f"unknown char {c.get('char')}")
        if c.get("action", "stand") not in ACTIONS: bad(f"unknown action {c.get('action')}")
        if c.get("expr") and c["expr"] not in cg.FACE: bad(f"unknown expr {c['expr']}")
        h = c.get("hold")
        if h:
            if h not in ASSETS and not load_custom(h): bad(f"unknown object to hold: {h}")
            elif info(h)[3] == 0: bad(f"{h} cannot be held")
            if c.get("action") in ("swim", "sit", "fall"): bad(f"cannot hold while {c['action']}")
    for o in s.get("objects", []):
        ids.append(o.get("id"))
        if o.get("type") not in ASSETS and not load_custom(str(o.get("type"))): bad(f"unknown object type {o.get('type')}")
    if None in ids or len(ids) != len(set(ids)): bad("every character/object needs a unique id")
    return errs

# ---------- simulation + drawing ----------
@lru_cache(maxsize=256)
def char_image(char, pose, expr, phase, scale, hands, view="front", part=None, blink=False):
    joints = {}
    im = cg.render_character(char, pose=pose, expr=expr, prop="none", view=view, phase=phase, scale=scale,
                             hands=dict(hands) or None, joints=joints, part=part, blink=blink)
    return im, joints

def lay_flat(body, head, pivot, angle, tilt, lift):
    """Rotate the body around the head centre, then put a near-upright head (+hat, face) on top."""
    n = 2 * max(body.size); c = n // 2
    off = (c - int(pivot[0]), c - int(pivot[1]))
    b, h = Image.new("RGBA", (n, n)), Image.new("RGBA", (n, n))
    b.paste(body, off); h.paste(head, off)
    b = b.rotate(angle, resample=Image.Resampling.BICUBIC, center=(c, c))
    h = h.rotate(tilt, resample=Image.Resampling.BICUBIC, center=(c, c))
    b.alpha_composite(h, (0, -lift))
    box = b.getbbox()
    return b.crop(box), (c - box[0], c - lift - box[1])

def _blend(c1, c2, f):
    a, b = _hex_rgb(c1), _hex_rgb(c2)
    return tuple(int(x + (y - x) * f) for x, y in zip(a, b))

def background_layer(d, W, H, ground, theme_name, t):
    sky, gnd = THEMES[theme_name]
    if theme_name != "space":
        cloud_col = _blend(sky, "#ffffff", 0.72 if theme_name != "night" else 0.25)
        for ci, (cx0, cy, s, spd) in enumerate(((110, 150, 1.0, 14), (420, 105, 0.85, 10), (630, 210, 1.15, 18))):
            cx = (cx0 + t * spd) % (W + 200) - 100
            for dx, dy, rx, ry in ((-38, 12, 34, 22), (0, 0, 46, 30), (40, 12, 32, 20)):
                d.ellipse((cx + (dx - rx) * s, cy + (dy - ry) * s, cx + (dx + rx) * s, cy + (dy + ry) * s), fill=cloud_col)
    # 2 layered distant hills for depth
    far_col = _blend(sky, gnd, 0.38)
    mid_col = _blend(sky, gnd, 0.65)
    far_pts = [(x, ground - 95 - 38 * math.sin(x / 155 + 0.4) - 18 * math.cos(x / 80)) for x in range(-20, W + 30, 20)]
    d.polygon(far_pts + [(W + 20, ground), (-20, ground)], fill=far_col)
    mid_pts = [(x, ground - 48 - 26 * math.sin(x / 120 + 2.0)) for x in range(-20, W + 30, 20)]
    d.polygon(mid_pts + [(W + 20, ground), (-20, ground)], fill=mid_col)

def weather_layer(d, W, H, kind, wind, t, ground=None):
    rng = random.Random(7)
    if kind in ("rain", "storm", "snow", "wind"):
        for _ in range({"rain": 220, "storm": 400, "snow": 180, "wind": 50}[kind]):
            x0, y0, k = rng.random() * W, rng.random() * H, .7 + rng.random() * .6
            vx, vy = wind * 90, {"rain": 1100, "storm": 1500, "snow": 130, "wind": 20}[kind]
            x, y = (x0 + vx * t * k) % W, (y0 + vy * t * k) % H
            if kind == "snow": d.ellipse((x - 4 * k, y - 4 * k, x + 4 * k, y + 4 * k), fill="white")
            elif kind == "wind": d.ellipse((x, y, x + 16 * k, y + 8 * k), fill="#c98b3b")
            else: d.line((x, y, x + vx * .025, y + 30 * k), fill=(220, 238, 255, 170), width=2)
    if kind in ("rain", "storm") and ground is not None:
        srng = random.Random(int(t * 10) + 19)
        for _ in range(18 if kind == "rain" else 34):
            sx = srng.random() * W
            sy = ground + srng.uniform(-4, 10)
            r = srng.uniform(5, 11)
            d.arc((sx - r, sy - r * 0.5, sx + r, sy + r * 0.5), 180, 360, fill=(230, 245, 255, 210), width=2)

def paste(canvas, sprite, x, y):
    layer = Image.new("RGBA", canvas.size); layer.paste(sprite, (int(x), int(y)))
    canvas.alpha_composite(layer)
    return layer

def simulate(s, draw=True):
    """yields (frame_index, image, errors_of_this_frame)"""
    W, H = s.get("size", [720, 1280]); fps = s.get("fps", 12); dur = s.get("duration", 3)
    ground = s.get("ground", int(H * .85))
    theme = THEMES[s.get("theme", "day")]
    wx = s.get("weather", {}); kind = wx.get("type", "none")
    wind = wx.get("wind", {"storm": 4, "wind": 3}.get(kind, 0))
    g = s.get("gravity", 1800) if s.get("physics", True) else 0
    state = {o["id"]: {"x": o.get("x", W / 2), "y": o.get("y", ground), "vx": o.get("vx", 0), "vy": o.get("vy", 0)}
             for o in s.get("objects", [])}
    allow = {frozenset(p) for p in s.get("allow", [])}
    for i in range(max(1, round(dur * fps))):
        t = i / fps
        img = Image.new("RGBA", (W, H), theme[0]); d = ImageDraw.Draw(img)
        background_layer(d, W, H, ground, s.get("theme", "day"), t)
        d.rectangle((0, ground, W, H), fill=theme[1]); d.line((0, ground, W, ground), fill=INK, width=5)
        solids, held = {}, []
        boxes = []
        for o in s.get("objects", []):
            name, st, sc = o["type"], state[o["id"]], o.get("scale", 1)
            w, h, _, _, _, solid = info(name)
            w, h = w * sc, h * sc
            is_static = o.get("static", name in ("tree", "building", "water", "solar_system", "sun"))
            if is_static and o.get("solid", solid):
                boxes.append((st["x"] - w / 2, st["y"] - h, st["x"] + w / 2, st["y"]))
        # objects (physics in 4 substeps)
        for o in s.get("objects", []):
            name, st, sc = o["type"], state[o["id"]], o.get("scale", 1)
            w, h, mass, _, _, solid = info(name)
            w, h = w * sc, h * sc
            solid = o.get("solid", solid)
            moving = o.get("physics", True) and not o.get("static", name in ("tree", "building", "water", "solar_system", "sun"))
            if moving and i:
                for _ in range(4):
                    dt = 1 / fps / 4; old = st["y"]
                    st["vy"] += g * o.get("gravity_scale", 1) * dt
                    st["vx"] += wind * 40 / max(mass, .2) * dt
                    st["x"] += st["vx"] * dt; st["y"] += st["vy"] * dt
                    floor = ground
                    for bx0, by0, bx1, _ in boxes:
                        if st["x"] + w / 2 > bx0 and st["x"] - w / 2 < bx1 and old <= by0 + 2: floor = min(floor, by0)
                    if g and st["y"] >= floor:
                        st["y"] = floor
                        st["vy"] = -st["vy"] * o.get("bounce", .35) if st["vy"] > 120 else 0
                        st["vx"] *= .9
            im = draw_asset(name, t)
            if sc != 1: im = im.resize((int(w), int(h)))
            layer = paste(img, im, st["x"] - w / 2, st["y"] - h)
            if solid:
                solids[o["id"]] = (layer.getchannel("A").point(lambda a: 255 if a > 128 else 0), {})
                boxes.append((st["x"] - w / 2, st["y"] - h, st["x"] + w / 2, st["y"]))
        # characters
        for c in s.get("characters", []):
            action, sc = c.get("action", "stand"), c.get("scale", .55)
            p = min(1, t / dur)
            x = c.get("x", W / 2) + (c.get("to_x", c.get("x", W / 2)) - c.get("x", W / 2)) * p
            y = c.get("y", ground)
            y += (c.get("to_y", y) - y) * p
            if action == "fall":
                min_y = min(ground, int(975 * sc) + 20)
                start_y = max(min_y, c.get("y", min_y))
                y = min(ground, start_y + .5 * g * t * t) if g else start_y
            if action == "fly": y += math.sin(t * 4) * 18
            phase = round((t * {"run": 2.0, "swim": 1.5}.get(action, 1.0)) % 1 * 12) / 12 % 1
            if action == "jump": phase = round((t % 1) * 12) / 24
            item, hands = c.get("hold"), {}
            if item:
                iw, ih, _, need, grip, _ = info(item)
                need = c.get("hands", need)
                if need == 2: hands = {"L": (-iw * .42, 130), "R": (iw * .42, 130)}
                else:
                    key = c.get("hand", "R"); hands = {key: (125 if key == "R" else -125, 105)}
            expr = c.get("expr") or ("shock" if action == "fall" else cg.CHARACTERS[c.get("char", "kid")]["default_expr"])
            pose = ACTIONS[action]
            has_move_x = action in ("walk", "run", "fly", "swim") and "to_x" in c and c["to_x"] != c.get("x", W / 2)
            view = "side" if (has_move_x or action in ("fly", "swim")) else c.get("view", "front")
            facing = (1 if c["to_x"] >= c.get("x", W / 2) else -1) if has_move_x else c.get("facing", 1)
            idle = action == "stand" and c.get("idle", True)
            beat = t + sum(map(ord, str(c["id"]))) % 30 / 10  # characters do not move in unison
            base, joints = char_image(c.get("char", "kid"), pose, expr, phase, sc, tuple(sorted(hands.items())), view,
                                      "body" if action in ("fly", "swim") else None, idle and beat % 3 < .17)
            joints = dict(joints)
            im = base.copy()
            if item:
                hold_sc = sc * 1.45
                thing = draw_asset(item, t)
                thing = thing.resize((max(1, int(thing.width * hold_sc)), max(1, int(thing.height * hold_sc))))
                L, R = joints["hand_left"], joints["hand_right"]
                if len(hands) == 2:
                    ax, ay = (L[0] + R[0]) / 2, (L[1] + R[1]) / 2
                else: ax, ay = joints["hand_right" if "R" in hands else "hand_left"]
                gx = 0.22 if (view == "side" and len(hands) == 2) else grip[0]
                paste(im, thing, ax - thing.width * gx, ay - thing.height * grip[1])
                hd = ImageDraw.Draw(im)
                for k in hands:  # fingers go on top of the object
                    hx, hy = joints["hand_left" if k == "L" else "hand_right"]; r = 15 * sc
                    hd.ellipse((hx - r, hy - r, hx + r, hy + r), fill=INK)
            if action in ("fly", "swim"):
                head, _ = char_image(c.get("char", "kid"), pose, expr, phase, sc, (), view, "head")
                u = cg.BUILD[cg.CHARACTERS[c.get("char", "kid")]["build"]]["a"] / 50 * sc
                im, (hx, hy) = lay_flat(im, head, joints["head"], -82 if action == "fly" else -75,
                                        -10 if action == "fly" else -6, 0 if action == "fly" else int(35 * u))
                if facing < 0:
                    im = im.transpose(Image.FLIP_LEFT_RIGHT); hx = im.width - hx
                joints = {}
                left = max(0, min(W - im.width, x - im.width / 2))
                if action == "fly":
                    top = max(0, min(H - im.height, y - im.height / 2))
                else:  # keep eyes and mouth above the water line at y - 6
                    top = y - 6 - 46 * u - hy + math.sin(t * 5) * 3
            else:
                if view == "side" and facing < 0:
                    im = im.transpose(Image.FLIP_LEFT_RIGHT)
                    joints = {k: (im.width - v[0], v[1]) for k, v in joints.items()}
                left, top = x - 300 * sc, y - 975 * sc
            if idle:  # breathing: stretch a little, feet stay on the ground
                k = 1 + .015 * math.sin(beat * math.tau / 2.4)
                im = im.resize((im.width, round(im.height * k)), Image.Resampling.BICUBIC)
                top += 975 * sc * (1 - k)
            layer = paste(img, im, left, top)
            if action == "swim":  # translucent front wave band so swimmer looks submerged in water
                wl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                wd = ImageDraw.Draw(wl)
                wy = y - 6 + math.sin(t * 4) * 5
                pts = [(xx, wy + 7 * math.sin(xx / 45 + t * 3)) for xx in range(0, W + 11, 10)]
                wd.polygon(pts + [(W, H), (0, H)], fill=(47, 134, 196, 150))
                wd.line(pts, fill=(232, 248, 255, 225), width=4)
                img.alpha_composite(wl)
            # collision mask: drop the soft ground shadow (low alpha)
            mask = layer.getchannel("A").point(lambda a: 255 if a > 128 else 0)
            pts = {} if action == "swim" else {k: (left + v[0], top + v[1]) for k, v in joints.items()}
            solids[c["id"]] = (mask, pts)
        errors = []
        ids = list(solids)
        for a in range(len(ids)):
            for b in range(a + 1, len(ids)):
                A, B = ids[a], ids[b]
                if frozenset((A, B)) in allow: continue
                both = ImageChops.multiply(solids[A][0], solids[B][0])
                n = both.histogram()[255]
                if n <= s.get("tolerance", 60): continue
                joint = None
                for me, other in ((A, B), (B, A)):
                    for name, (jx, jy) in solids[me][1].items():
                        if 0 <= jx < W and 0 <= jy < H and solids[other][0].getpixel((int(jx), int(jy))): joint = f"{me}.{name}"
                errors.append({"type": "penetration", "a": A, "b": B, "joint": joint, "pixels": n, "frame": i,
                               "time": round(t, 2), "area": both.getbbox(),
                               "hint": "move x/to_x, change scale, or list the pair in 'allow'"})
        weather_layer(d := ImageDraw.Draw(img, "RGBA"), W, H, kind, wind, t, ground=ground)
        if kind == "storm" and i % max(1, fps * 2) == fps // 2:
            img = Image.alpha_composite(img, Image.new("RGBA", img.size, (255, 255, 255, 150)))
        yield i, img, errors

def check(s):
    if s.get("mode") == "3d":
        import scene3d
        return scene3d.check(s)
    errs = validate(s)
    if not errs:
        seen = set()
        for _, _, es in simulate(s):
            for e in es:
                if (e["a"], e["b"]) not in seen: seen.add((e["a"], e["b"])); errs.append(e)
    return {"ok": not errs, "errors": errs}

def render(s, out):
    if s.get("mode") == "3d":
        import scene3d
        return scene3d.render(s, out)
    res = check(s)
    if not res["ok"]: return res
    if not shutil.which("ffmpeg"): return {"ok": False, "errors": [{"type": "system", "message": "ffmpeg not found"}]}
    W, H = s.get("size", [720, 1280]); fps = s.get("fps", 12)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(fps), "-i", "-", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for _, img, _ in simulate(s): p.stdin.write(img.convert("RGB").tobytes())
    p.stdin.close()
    if p.wait(): return {"ok": False, "errors": [{"type": "system", "message": "ffmpeg failed (use even width/height)"}]}
    return {"ok": True, "video": out, "errors": []}

# ---------- storage, colors, UI ----------
def save_asset(path):
    with open(path, encoding="utf-8") as f: a = json.load(f)
    name = a["name"]
    assert name.replace("_", "").isalnum() and name not in ASSETS, "bad or reserved name"
    assert all(k in ("ellipse", "rectangle", "polygon") for k, _, _ in a["shapes"]), "shape kind"
    os.makedirs(LIB, exist_ok=True)
    with open(os.path.join(LIB, name + ".json"), "w", encoding="utf-8") as f: json.dump(a, f, ensure_ascii=False)
    return name

def drive(direction):
    """Google Drive sync through rclone (run `rclone config` once, remote name: gdrive)"""
    if not shutil.which("rclone"): sys.exit("rclone not installed: pkg install rclone && rclone config")
    os.makedirs(LIB, exist_ok=True)
    remote = os.environ.get("STUDIO_DRIVE", "gdrive:ai-video-studio/library")
    pair = [LIB, remote] if direction == "push" else [remote, LIB]
    sys.exit(subprocess.call(["rclone", "copy", *pair]))

def _hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

def palette(video, n=5):
    """dominant colors of a reference video + suggested studio theme"""
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", video, "-vf", "fps=1,scale=64:64", "-frames:v", "60",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    q = Image.frombytes("RGB", (64, len(raw) // 192), raw).quantize(n)
    pal = q.getpalette()
    colors = ["#%02x%02x%02x" % tuple(pal[i * 3:i * 3 + 3]) for _, i in sorted(q.getcolors(), reverse=True)]
    dom = _hex_rgb(colors[0])
    dist = lambda a, b: sum((x - y) ** 2 for x, y in zip(a, b))
    best = min(THEMES, key=lambda k: dist(dom, _hex_rgb(THEMES[k][0])))
    return {"colors": colors, "suggested_theme": best, "suggested_sky_ground": list(THEMES[best])}

PAGE = """<!doctype html><html lang=th><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1,maximum-scale=1">
<title>AI Video Studio</title><style>
:root{--bg:#12111a;--card:#1c1a27;--line:#322e46;--ink:#f2f0f7;--muted:#a49cb8;--acc:#7c6ef6;--ok:#34c77b;--err:#f25c66}
*{box-sizing:border-box}body{font-family:system-ui,-apple-system,sans-serif;margin:0;background:var(--bg);color:var(--ink);padding-bottom:92px}
header{position:sticky;top:0;z-index:5;background:#12111aee;backdrop-filter:blur(8px);border-bottom:1px solid var(--line);padding:12px 14px;display:flex;align-items:center;justify-content:space-between}
h1{font-size:17px;margin:0;letter-spacing:-.2px}.badge{font-size:12px;padding:4px 9px;border-radius:99px;background:var(--card);border:1px solid var(--line);color:var(--muted)}
.tabs{display:flex;gap:8px;padding:12px 14px 0}.tab{flex:1;padding:10px;border-radius:10px;border:1px solid var(--line);background:var(--card);color:var(--muted);font-size:14px;font-weight:600}
.tab.on{background:var(--acc);border-color:var(--acc);color:#fff}
main{padding:12px 14px;display:flex;flex-direction:column;gap:12px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px}
.card h2{font-size:13px;margin:0 0 10px;color:var(--muted);font-weight:600;text-transform:uppercase;letter-spacing:.4px}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:10px}
label{display:flex;flex-direction:column;gap:4px;font-size:12px;color:var(--muted)}
select,input,textarea{background:#12111a;color:var(--ink);border:1px solid var(--line);border-radius:9px;padding:9px 10px;font-size:14px;width:100%}
textarea{height:42vh;font-family:ui-monospace,monospace;font-size:12.5px;line-height:1.45}
.row{display:flex;gap:8px;align-items:center;flex-wrap:wrap;padding:8px;background:#151320;border:1px solid var(--line);border-radius:10px;margin-top:8px}
.row b{font-size:13px;margin-right:auto}.sm{padding:6px 10px;font-size:12px;border-radius:8px;border:1px solid var(--line);background:var(--card);color:var(--ink)}
.bar{position:fixed;left:0;right:0;bottom:0;background:#12111af0;border-top:1px solid var(--line);padding:10px 14px;display:flex;gap:10px}
.btn{flex:1;padding:13px;border-radius:12px;border:0;font-size:15px;font-weight:700;color:#fff;background:#2f2b42}
.btn.primary{background:var(--acc)}.btn:active{transform:scale(.98)}
video{width:100%;max-height:62vh;border-radius:12px;background:#000;display:none}
pre{margin:0;white-space:pre-wrap;word-break:break-word;font-size:12px;background:#12111a;padding:10px;border-radius:10px;border:1px solid var(--line)}
.ok{color:var(--ok)}.err{color:var(--err)}.hide{display:none!important}
</style>
<header><h1>AI Video Studio</h1><span id=st class=badge>พร้อมใช้งาน</span></header>
<div class=tabs><button class="tab on" id=tV onclick="tab('v')">ตัวช่วยจัดฉาก</button><button class=tab id=tJ onclick="tab('j')">JSON ดิบ</button></div>
<main>
<section id=pV class="card">
  <h2>ตั้งค่าฉาก</h2>
  <div class=grid>
    <label>ธีมสี<select id=fTheme onchange="syncFromUI()"></select></label>
    <label>อากาศ<select id=fWeather onchange="syncFromUI()"></select></label>
    <label>แรงลม<input id=fWind type=number step=0.5 value=0 onchange="syncFromUI()"></label>
    <label>ฟิสิกส์<select id=fPhys onchange="syncFromUI()"><option value=1>เปิด (-9.81/1800)</option><option value=0>ปิด</option></select></label>
    <label>ความยาว (วิ)<input id=fDur type=number min=1 max=60 value=3 onchange="syncFromUI()"></label>
    <label>FPS<input id=fFps type=number min=6 max=30 value=12 onchange="syncFromUI()"></label>
  </div>
</section>
<section id=pC class="card">
  <div style="display:flex;justify-content:space-between;align-items:center"><h2 style="margin:0">ตัวละคร</h2><button class=sm onclick="addChar()">+ เพิ่ม</button></div>
  <div id=charList></div>
</section>
<section id=pO class="card">
  <div style="display:flex;justify-content:space-between;align-items:center"><h2 style="margin:0">วัตถุ</h2><button class=sm onclick="addObj()">+ เพิ่ม</button></div>
  <div id=objList></div>
</section>
<section id=pJ class="card hide"><h2>Scene JSON</h2><textarea id=s></textarea></section>
<section class=card><h2>ผลลัพธ์ / Error</h2><pre id=o>กด "ตรวจ" หรือ "สร้างวิดีโอ"</pre><video id=v controls loop playsinline></video></section>
</main>
<div class=bar><button class=btn onclick="go('check')">ตรวจ</button><button class="btn primary" onclick="go('render')">สร้างวิดีโอ</button></div>
<script>
let meta={objects:[],characters:[],actions:[],expr:[],weather:[],themes:[]},scene=__SCENE__;
s.value=JSON.stringify(scene,null,2);
const opt=(el,arr,val)=>{el.innerHTML=arr.map(x=>`<option value="${x}"${x===val?' selected':''}>${x}</option>`).join('')};
function tab(m){const j=m==='j';pJ.classList.toggle('hide',!j);[pV,pC,pO].forEach(x=>x.classList.toggle('hide',j));tV.classList.toggle('on',!j);tJ.classList.toggle('on',j);if(!j){try{scene=JSON.parse(s.value);renderUI()}catch(e){o.textContent='JSON Error: '+e}}}
function syncFromUI(){scene.theme=fTheme.value;scene.weather={type:fWeather.value,wind:parseFloat(fWind.value)||0};scene.physics=fPhys.value==='1';scene.duration=Math.max(0.5,Math.min(60,parseFloat(fDur.value)||3));scene.fps=Math.max(6,Math.min(30,parseInt(fFps.value)||12));s.value=JSON.stringify(scene,null,2)}
function renderUI(){
  opt(fTheme,meta.themes,scene.theme||'day');opt(fWeather,meta.weather,(scene.weather&&scene.weather.type)||'none');
  fWind.value=(scene.weather&&scene.weather.wind)||0;fPhys.value=scene.physics===false?'0':'1';fDur.value=scene.duration||3;fFps.value=scene.fps||12;
  charList.innerHTML=(scene.characters||[]).map((c,i)=>`<div class=row><b>${c.id} (${c.char||'kid'})</b>
    <select class=sm onchange="scene.characters[${i}].action=this.value;saveJSON()">${meta.actions.map(a=>`<option${a===(c.action||'stand')?' selected':''}>${a}</option>`).join('')}</select>
    <select class=sm onchange="scene.characters[${i}].hold=this.value||undefined;saveJSON()"><option value="">ไม่ถือ</option>${meta.objects.map(a=>`<option${a===c.hold?' selected':''}>${a}</option>`).join('')}</select>
    <input class=sm style="width:68px" type=number value="${c.x??360}" onchange="scene.characters[${i}].x=+this.value;saveJSON()" title="x">
    <button class=sm onclick="scene.characters.splice(${i},1);saveJSON();renderUI()">ลบ</button></div>`).join('')||'<div style="font-size:12px;color:var(--muted);margin-top:6px">ยังไม่มีตัวละคร</div>';
  objList.innerHTML=(scene.objects||[]).map((x,i)=>`<div class=row><b>${x.id} (${x.type})</b>
    <input class=sm style="width:68px" type=number value="${x.x??360}" onchange="scene.objects[${i}].x=+this.value;saveJSON()" title="x">
    <input class=sm style="width:68px" type=number value="${x.y??300}" onchange="scene.objects[${i}].y=+this.value;saveJSON()" title="y">
    <button class=sm onclick="scene.objects.splice(${i},1);saveJSON();renderUI()">ลบ</button></div>`).join('')||'<div style="font-size:12px;color:var(--muted);margin-top:6px">ยังไม่มีวัตถุ</div>';
}
function saveJSON(){s.value=JSON.stringify(scene,null,2)}
function addChar(){const n=(scene.characters=scene.characters||[]).length+1;scene.characters.push({id:'c'+n,char:meta.characters[0]||'kid',x:180+n*120,action:'stand'});saveJSON();renderUI()}
function addObj(){const t=prompt('เลือกวัตถุ: '+meta.objects.join(', '),'ball');if(!t)return;const n=(scene.objects=scene.objects||[]).length+1;scene.objects.push({id:'o'+n,type:t.trim(),x:360,y:250});saveJSON();renderUI()}
async function go(a){
  st.textContent=a==='render'?'กำลังเรนเดอร์...':'กำลังตรวจ...';st.className='badge';o.textContent='กำลังทำงาน...';
  try{const r=await(await fetch('/'+a,{method:'POST',headers:{'Content-Type':'application/json'},body:s.value})).json();
    o.textContent=JSON.stringify(r,null,2);st.textContent=r.ok?'ผ่าน':'พบปัญหา';st.className='badge '+(r.ok?'ok':'err');
    if(r.video){v.style.display='block';v.src='/video?'+Date.now()}}catch(e){o.textContent=String(e);st.textContent='ผิดพลาด';st.className='badge err'}
}
fetch('/assets').then(r=>r.json()).then(m=>{meta=m;renderUI()});
</script></html>"""

def serve(port):
    from http.server import BaseHTTPRequestHandler, HTTPServer
    target = os.path.join(OUT, "preview.mp4")
    class Hd(BaseHTTPRequestHandler):
        def reply(self, body, kind="application/json", code=200, extra=None):
            self.send_response(code); self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            for k, val in (extra or {}).items(): self.send_header(k, val)
            self.end_headers(); self.wfile.write(body)
        def local(self): return self.headers.get("Host", "").split(":")[0] in ("127.0.0.1", "localhost")
        def do_GET(self):
            if not self.local(): return self.reply(b"", code=403)
            if self.path.startswith("/assets"):
                custom = [f[:-5] for f in os.listdir(LIB)] if os.path.isdir(LIB) else []
                data = {"objects": list(ASSETS) + custom, "characters": list(cg.CHARACTERS), "actions": list(ACTIONS),
                        "expr": list(cg.FACE), "weather": WEATHER, "themes": list(THEMES)}
                return self.reply(json.dumps(data, ensure_ascii=False).encode())
            if self.path.startswith("/video") and os.path.exists(target):
                with open(target, "rb") as f: data = f.read()
                rng = self.headers.get("Range")
                if rng and rng.startswith("bytes="):
                    a, _, b = rng[6:].partition("-")
                    start = int(a) if a else 0; end = int(b) if b else len(data) - 1
                    end = min(end, len(data) - 1)
                    return self.reply(data[start:end + 1], "video/mp4", 206,
                                      {"Content-Range": f"bytes {start}-{end}/{len(data)}", "Accept-Ranges": "bytes"})
                return self.reply(data, "video/mp4", 200, {"Accept-Ranges": "bytes"})
            with open(os.path.join(ROOT, "example.json"), encoding="utf-8") as f: scene = f.read()
            self.reply(PAGE.replace("__SCENE__", scene.replace("<", "\\u003c")).encode(), "text/html; charset=utf-8")
        def do_POST(self):
            if not self.local() or self.headers.get("Content-Type") != "application/json": return self.reply(b"", code=403)
            try:
                s = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                res = render(s, target) if self.path == "/render" else check(s)
            except Exception as e: res = {"ok": False, "errors": [{"type": "scene", "message": repr(e)}]}
            self.reply(json.dumps(res, ensure_ascii=False).encode())
    print(f"open http://127.0.0.1:{port}")
    HTTPServer(("127.0.0.1", port), Hd).serve_forever()

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("cmd", choices=["check", "render", "assets", "save", "drive", "palette", "serve"])
    ap.add_argument("arg", nargs="?"); ap.add_argument("--out", default=os.path.join(OUT, "video.mp4"))
    ap.add_argument("--port", type=int, default=8765)
    a = ap.parse_args()
    if a.cmd == "serve": return serve(a.port)
    if a.cmd == "drive": return drive(a.arg or "pull")
    if a.cmd == "save": return print("saved", save_asset(a.arg))
    if a.cmd == "palette": return print(json.dumps(palette(a.arg)))
    if a.cmd == "assets":
        custom = [f[:-5] for f in os.listdir(LIB)] if os.path.isdir(LIB) else []
        return print(json.dumps({"objects": list(ASSETS) + custom, "characters": list(cg.CHARACTERS), "actions": list(ACTIONS),
                                 "expr": list(cg.FACE), "weather": WEATHER, "themes": list(THEMES)}))
    try:
        with open(a.arg, encoding="utf-8") as f: s = json.load(f)
        res = check(s) if a.cmd == "check" else render(s, a.out)
    except Exception as e: res = {"ok": False, "errors": [{"type": "scene", "message": repr(e)}]}
    print(json.dumps(res, ensure_ascii=False)); sys.exit(0 if res["ok"] else 1)

if __name__ == "__main__": main()
