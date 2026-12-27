"""3D world with 2D characters. A scene JSON with "mode": "3d" is handled here. Units: metres, x right, y up, z away."""
import math, random, shutil, subprocess, os
from functools import lru_cache
from PIL import Image, ImageDraw
import studio as s

NEAR = .3
ACTIONS = ("stand", "walk", "run", "wave", "point", "jump", "sit")

def preset(name, seed):
    """ready-made worlds; anything the AI adds in the scene is placed on top"""
    r, things, floors = random.Random(seed), [], []
    if name == "city":
        floors.append({"x": 0, "z": 30, "w": 4, "d": 70, "color": "#5d5f6e"})
        floors += [{"x": 0, "z": z, "w": .15, "d": 1.2, "color": "#f5e9a0"} for z in range(0, 60, 3)]
        for side in (-1, 1):
            for i in range(9):
                things.append({"id": f"b{side}_{i}", "type": "box", "x": side * 6.5, "z": 2 + i * 6, "w": 4, "d": 4.6,
                               "h": r.uniform(3, 8), "windows": True,
                               "color": r.choice(["#d9a38f", "#a9b8d9", "#e8c98f", "#b9d3b0", "#c7acd6"])})
    elif name in ("forest", "park"):
        floors.append({"x": 0, "z": 30, "w": 2.4, "d": 70, "color": "#d9c29a"})
        for i in range(36 if name == "forest" else 12):
            things.append({"id": f"t{i}", "type": "tree", "x": r.choice((-1, 1)) * r.uniform(3, 11),
                           "z": r.uniform(2, 40), "height": r.uniform(2.6, 4.5)})
    return things, floors

def build(sc):
    w = sc.get("world", {})
    things, floors = preset(w.get("preset"), w.get("seed", 1))
    return things + sc.get("objects", []), floors + sc.get("floors", [])

def validate(sc):
    errs = []
    bad = lambda m: errs.append({"type": "scene", "message": m})
    things, _ = build(sc)
    if sc.get("theme", "day") not in s.THEMES: bad("unknown theme")
    if sc.get("weather", {}).get("type", "none") not in s.WEATHER: bad("unknown weather")
    if sc.get("world", {}).get("preset") not in (None, "city", "forest", "park"): bad("world.preset: city, forest, park")
    if not 0 < sc.get("duration", 3) <= 60: bad("duration must be 0-60")
    ids = [t.get("id") for t in things + sc.get("characters", [])]
    if None in ids or len(ids) != len(set(ids)): bad("every character/object needs a unique id")
    for o in things:
        if o.get("type") != "box" and o.get("type") not in s.ASSETS and not s.load_custom(str(o.get("type"))):
            bad(f"unknown object type {o.get('type')}")
    for c in sc.get("characters", []):
        if c.get("char", "kid") not in s.cg.CHARACTERS: bad(f"unknown char {c.get('char')}")
        if c.get("action", "stand") not in ACTIONS: bad("3d actions: " + ", ".join(ACTIONS))
        if c.get("expr") and c["expr"] not in s.cg.FACE: bad(f"unknown expr {c['expr']}")
        h = c.get("hold")
        if h and (not (h in s.ASSETS or s.load_custom(h)) or s.info(h)[3] == 0): bad(f"cannot hold {h}")
    return errs

@lru_cache(maxsize=64)
def native_height(char):
    im, _ = s.char_image(char, "stand", "neutral", 0, 1.0, ())
    return 975 - im.getchannel("A").point(lambda a: 255 if a > 128 else 0).getbbox()[1]

def character_sprite(c, t, moving_x):
    """returns image, anchor x, anchor y (feet) at render scale 1"""
    char, action = c.get("char", "kid"), c.get("action", "stand")
    expr = c.get("expr") or s.cg.CHARACTERS[char]["default_expr"]
    side = action in ("walk", "run") and abs(moving_x) > .05
    phase = round((t * (2 if action == "run" else 1)) % 1 * 12) / 12 % 1
    item, hands = c.get("hold"), {}
    if item:
        iw, _, _, need, grip, _ = s.info(item)
        if c.get("hands", need) == 2: hands = {"L": (-iw * .42, 130), "R": (iw * .42, 130)}
        else: hands = {"R": (125, 105)}
    blink = action == "stand" and (t + len(c["id"]) * .7) % 3 < .17
    base, joints = s.char_image(char, action, expr, phase, 1.0, tuple(sorted(hands.items())),
                                "side" if side else "front", None, blink)
    im = base.copy()
    if item:
        thing = s.draw_asset(item, t)
        thing = thing.resize((int(thing.width * 1.45), int(thing.height * 1.45)))
        pts = [joints["hand_left" if k == "L" else "hand_right"] for k in hands]
        ax, ay = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
        layer = Image.new("RGBA", im.size); layer.paste(thing, (int(ax - thing.width * grip[0]), int(ay - thing.height * grip[1])))
        im.alpha_composite(layer)
        d = ImageDraw.Draw(im)
        for x, y in pts: d.ellipse((x - 13, y - 13, x + 13, y + 13), fill=s.INK)
    if side and moving_x < 0: im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    return im, 300, 975

def shade(color, k):
    return tuple(int(int(color[i:i + 2], 16) * k) for i in (1, 3, 5))

def frames(sc):
    W, H = sc.get("size", [720, 1280]); fps = sc.get("fps", 12); dur = sc.get("duration", 3)
    theme = s.THEMES[sc.get("theme", "day")]; things, floors = build(sc)
    cam = sc.get("camera", {}); start = {"pos": [0, 1.7, -6], "yaw": 0, **cam.get("from", {})}
    end = {**start, **cam.get("to", {})}
    focal = W * cam.get("focal", 1.1); horizon = H * cam.get("horizon", .45)
    wx = sc.get("weather", {}); kind = wx.get("type", "none")
    wind = wx.get("wind", {"storm": 4, "wind": 3}.get(kind, 0))
    g = 9.8 if sc.get("physics", True) else 0
    fall = {o["id"]: [o.get("y", 0), 0] for o in things if o.get("type") != "box"}
    allow = {frozenset(p) for p in sc.get("allow", [])}
    boxes = [o for o in things if o["type"] == "box"]
    for i in range(max(1, round(dur * fps))):
        t = i / fps; p = min(1, t / dur); e = p * p * (3 - 2 * p)
        cx, cy, cz = (a + (b - a) * e for a, b in zip(start["pos"], end["pos"]))
        yaw = math.radians(start["yaw"] + (end["yaw"] - start["yaw"]) * e)
        cos, sin = math.cos(yaw), math.sin(yaw)
        view = lambda x, y, z: ((x - cx) * cos - (z - cz) * sin, y - cy, (x - cx) * sin + (z - cz) * cos)
        screen = lambda v: (W / 2 + focal * v[0] / v[2], horizon - focal * v[1] / v[2])
        img = Image.new("RGBA", (W, H), theme[0]); d = ImageDraw.Draw(img, "RGBA")
        d.rectangle((0, horizon, W, H), fill=theme[1])

        def polygon(pts, fill, outline=None):
            v = [view(*q) for q in pts]; out = []
            for a, b in zip(v, v[1:] + v[:1]):  # clip against the near plane
                if a[2] >= NEAR: out.append(a)
                if (a[2] >= NEAR) != (b[2] >= NEAR):
                    k = (NEAR - a[2]) / (b[2] - a[2])
                    out.append(tuple(a[j] + (b[j] - a[j]) * k for j in range(3)))
            if len(out) > 2: d.polygon([screen(q) for q in out], fill=fill, outline=outline)

        for f in floors:
            x0, x1, z0, z1 = f["x"] - f["w"] / 2, f["x"] + f["w"] / 2, f["z"] - f["d"] / 2, f["z"] + f["d"] / 2
            polygon([(x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1)], f.get("color", "#999999"))

        def draw_box(o):
            x0, x1 = o["x"] - o.get("w", 2) / 2, o["x"] + o.get("w", 2) / 2
            z0, z1 = o["z"] - o.get("d", 2) / 2, o["z"] + o.get("d", 2) / 2
            y0 = o.get("y", 0); y1 = y0 + o.get("h", 2); col = o.get("color", "#c99457")
            faces = []  # (visible, shade, origin, direction along the wall, length)
            faces.append((cz < z0, 1.0, (x0, z0), (1, 0), x1 - x0))
            faces.append((cz > z1, .7, (x0, z1), (1, 0), x1 - x0))
            faces.append((cx < x0, .78, (x0, z0), (0, 1), z1 - z0))
            faces.append((cx > x1, .78, (x1, z0), (0, 1), z1 - z0))
            for seen, k, (ox, oz), (ux, uz), length in faces:
                if not seen: continue
                at = lambda a, y: (ox + ux * a, y, oz + uz * a)
                polygon([at(0, y0), at(length, y0), at(length, y1), at(0, y1)], shade(col, k), s.INK)
                if o.get("windows"):
                    cols, rows = max(1, int(length / 1.3)), max(1, int((y1 - y0) / 1.3))
                    for a in range(cols):
                        for b in range(rows):
                            u = (a + .28) * length / cols; v = y0 + (b + .3) * (y1 - y0) / rows
                            polygon([at(u, v), at(u + .55, v), at(u + .55, v + .65), at(u, v + .65)], "#bfe8ff", s.INK)
            if cy > y1: polygon([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], shade(col, 1.12 if max(shade(col, 1)) < 225 else 1), s.INK)

        items, bodies = [], []  # items: (depth, draw function); bodies: (id, x, z, y, radius)
        for o in things:
            if o["type"] == "box":
                nx = min(max(cx, o["x"] - o.get("w", 2) / 2), o["x"] + o.get("w", 2) / 2)
                nz = min(max(cz, o["z"] - o.get("d", 2) / 2), o["z"] + o.get("d", 2) / 2)
                items.append((math.hypot(nx - cx, nz - cz), lambda o=o: draw_box(o)))
                continue
            height = o.get("height", {"tree": 3.5, "building": 7, "rock": .8, "ball": .5, "box": .8, "sun": 3,
                                      "solar_system": 4, "water": 1.5}.get(o["type"], .4))
            x, z = o.get("x", 0), o.get("z", 0)
            if "to" in o: x, z = x + (o["to"][0] - x) * p, z + (o["to"][1] - z) * p
            y, vy = fall[o["id"]]
            if g and i and o.get("physics", True) and not o.get("static", o["type"] in ("sun", "solar_system")):
                floor = max([0] + [b.get("y", 0) + b.get("h", 2) for b in boxes
                                   if abs(x - b["x"]) < b.get("w", 2) / 2 and abs(z - b["z"]) < b.get("d", 2) / 2
                                   and y >= b.get("y", 0) + b.get("h", 2) - .01])
                for _ in range(4):
                    vy -= g / fps / 4; y += vy / fps / 4
                    if y <= floor: y, vy = floor, (-vy * o.get("bounce", .35) if vy < -1 else 0)
                fall[o["id"]] = [y, vy]
            art = s.draw_asset(o["type"], t); art = art.crop(art.getbbox())
            width = height * art.width / art.height
            solid = o.get("solid", s.info(o["type"])[5])
            if solid: bodies.append((o["id"], x, z, y, width * (.12 if o["type"] == "tree" else .4)))
            items.append((math.hypot(x - cx, z - cz), lambda art=art, x=x, y=y, z=z, h=height: sprite(art, x, y, z, h / art.height, art.width / 2, art.height)))
        for c in sc.get("characters", []):
            x0, z0 = c.get("pos", [0, 0]); x1, z1 = c.get("to", [x0, z0])
            x, z = x0 + (x1 - x0) * p, z0 + (z1 - z0) * p
            metres = c.get("height", 1.2 if c.get("char", "kid") == "kid" else 1.7)
            im, ax, ay = character_sprite(c, t, view(x1, 0, z1)[0] - view(x0, 0, z0)[0])
            per_px = metres / native_height(c.get("char", "kid"))
            bodies.append((c["id"], x, z, 0, .28 * metres / 1.7))
            items.append((math.hypot(x - cx, z - cz), lambda im=im, x=x, z=z, k=per_px, ax=ax, ay=ay: sprite(im, x, 0, z, k, ax, ay)))

        def sprite(art, x, y, z, per_px, ax, ay):
            v = view(x, y, z)
            if v[2] < NEAR * 2: return
            k = focal * per_px / v[2]
            if not 0 < k < 8: return
            small = art.resize((max(1, int(art.width * k)), max(1, int(art.height * k))), Image.Resampling.BILINEAR)
            sx, sy = screen(v)
            layer = Image.new("RGBA", (W, H)); layer.paste(small, (int(sx - ax * k), int(sy - ay * k)))
            img.alpha_composite(layer)

        for _, draw in sorted(items, key=lambda it: -it[0]):
            draw()

        errors = []
        for n, (a, ax, az, ay, ar) in enumerate(bodies):
            hits = []
            for b, bx, bz, by, br in bodies[n + 1:]:
                if abs(ay - by) < .6 and math.hypot(ax - bx, az - bz) < ar + br: hits.append(b)
            for o in boxes:
                dx = max(abs(ax - o["x"]) - o.get("w", 2) / 2, 0); dz = max(abs(az - o["z"]) - o.get("d", 2) / 2, 0)
                if math.hypot(dx, dz) < ar and o.get("y", 0) - .5 < ay < o.get("y", 0) + o.get("h", 2) - .05: hits.append(o["id"])
            errors += [{"type": "penetration", "a": a, "b": b, "frame": i, "time": round(t, 2),
                        "hint": "move pos/to in metres, or list the pair in 'allow'"}
                       for b in hits if frozenset((a, b)) not in allow]
        s.weather_layer(ImageDraw.Draw(img, "RGBA"), W, H, kind, wind, t)
        yield i, img, errors

def check(sc):
    errs = validate(sc)
    if not errs:
        seen = set()
        for _, _, es in frames(sc):
            for e in es:
                if (e["a"], e["b"]) not in seen: seen.add((e["a"], e["b"])); errs.append(e)
    return {"ok": not errs, "errors": errs}

def render(sc, out):
    res = check(sc)
    if not res["ok"]: return res
    if not shutil.which("ffmpeg"): return {"ok": False, "errors": [{"type": "system", "message": "ffmpeg not found"}]}
    W, H = sc.get("size", [720, 1280])
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                             "-r", str(sc.get("fps", 12)), "-i", "-", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out],
                            stdin=subprocess.PIPE)
    for _, img, _ in frames(sc): proc.stdin.write(img.convert("RGB").tobytes())
    proc.stdin.close()
    if proc.wait(): return {"ok": False, "errors": [{"type": "system", "message": "ffmpeg failed (use even width/height)"}]}
    return {"ok": True, "video": out, "errors": []}
