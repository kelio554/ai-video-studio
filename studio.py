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
           "sit": "sit", "jump": "jump", "fall": "fall", "fly": "jump", "swim": "run"}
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
        d.polygon([(0, 8), (30, 25), (0, 42)], fill="#ff8fb1", outline=INK)
        d.polygon([(89, 8), (60, 25), (89, 42)], fill="#ff8fb1", outline=INK)
        d.ellipse((20, 5, 70, 45), fill="#ff4f7b", **o)
    elif name == "icecream":
        d.polygon([(12, 50), (48, 50), (30, 108)], fill="#df9e52", outline=INK)
        d.ellipse((5, 4, 55, 62), fill="#f7c6d9", **o)
    elif name == "phone":
        d.rounded_rectangle((0, 0, 49, 89), 10, fill="#2b2d3a", **o)
        d.rectangle((8, 12, 41, 72), fill="#7fd8ff"); d.ellipse((21, 76, 29, 84), fill="white")
    elif name == "shirt":
        d.polygon([(40, 5), (60, 22), (90, 22), (110, 5), (148, 35), (125, 62), (112, 52), (112, 126),
                   (38, 126), (38, 52), (25, 62), (2, 35)], fill="#4f8fe8", outline=INK)
    elif name == "ball":
        d.ellipse((0, 0, 89, 89), fill="#ef4d42", **o); d.ellipse((18, 14, 36, 30), fill="#ffd0cc")
    elif name == "box":
        d.rectangle((0, 0, 129, 109), fill="#c99457", **o); d.rectangle((54, 3, 76, 106), fill="#e8c789")
    elif name == "rock":
        d.polygon([(2, 88), (20, 30), (60, 3), (112, 18), (138, 88)], fill="#8b909c", outline=INK)
    elif name == "tree":
        d.rectangle((108, 210, 152, 418), fill="#8a5a34", **o)
        for box in ((10, 90, 160, 250), (100, 90, 250, 250), (50, 5, 210, 180)):
            d.ellipse(box, fill="#3e9b5f", **o)
    elif name == "building":
        d.rectangle((0, 0, 259, 559), fill="#d9a38f", **o)
        for y in range(30, 500, 80):
            for x in (30, 108, 186): d.rectangle((x, y, x + 44, y + 50), fill="#bfe8ff", **o)
    elif name == "water":
        for k, color in enumerate(("#7cc7f2", "#4aa8e0", "#2f86c4")):
            top = 25 + k * 45
            pts = [(x, top + 14 * math.sin(x / 55 + t * (2 + k) + k)) for x in range(0, 731, 10)]
            d.polygon(pts + [(730, 240), (0, 240)], fill=color)
    elif name == "sun":
        d.ellipse((20, 20, 160, 160), fill="#ffd84d", **o)
    elif name == "solar_system":
        c = 300
        d.ellipse((c - 36, c - 36, c + 36, c + 36), fill="#ffd84d", **o)
        for i, (color, r) in enumerate(zip(("#b9b1a8", "#e8b86d", "#4f8fe8", "#d9603b", "#d8a978", "#e3cf8e", "#8fd6dc", "#4966c9"),
                                           (7, 11, 12, 9, 24, 20, 15, 15))):
            R = 58 + i * 31; a = t * 2 / (1 + i * .6) + i * 2.1
            d.ellipse((c - R, c - R, c + R, c + R), outline=(255, 255, 255, 70))
            x, y = c + R * math.cos(a), c + R * math.sin(a)
            d.ellipse((x - r, y - r, x + r, y + r), fill=color, outline=INK, width=2)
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
def char_image(char, pose, expr, phase, scale, hands):
    joints = {}
    im = cg.render_character(char, pose=pose, expr=expr, prop="none", phase=phase, scale=scale,
                             hands=dict(hands) or None, joints=joints)
    return im, joints

def weather_layer(d, W, H, kind, wind, t):
    rng = random.Random(7)
    if kind in ("rain", "storm", "snow", "wind"):
        for _ in range({"rain": 220, "storm": 400, "snow": 180, "wind": 50}[kind]):
            x0, y0, k = rng.random() * W, rng.random() * H, .7 + rng.random() * .6
            vx, vy = wind * 90, {"rain": 1100, "storm": 1500, "snow": 130, "wind": 20}[kind]
            x, y = (x0 + vx * t * k) % W, (y0 + vy * t * k) % H
            if kind == "snow": d.ellipse((x - 4 * k, y - 4 * k, x + 4 * k, y + 4 * k), fill="white")
            elif kind == "wind": d.ellipse((x, y, x + 16 * k, y + 8 * k), fill="#c98b3b")
            else: d.line((x, y, x + vx * .025, y + 30 * k), fill=(220, 238, 255, 170), width=2)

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
        d.rectangle((0, ground, W, H), fill=theme[1]); d.line((0, ground, W, ground), fill=INK, width=5)
        solids, boxes, held = {}, [], []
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
            if action == "fall" and g: y = min(ground, c.get("y", ground - 500) + .5 * g * t * t)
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
            expr = c.get("expr") or cg.CHARACTERS[c.get("char", "kid")]["default_expr"]
            pose = ACTIONS[action]
            base, joints = char_image(c.get("char", "kid"), pose, expr, phase, sc, tuple(sorted(hands.items())))
            im = base.copy()
            if item:
                thing = draw_asset(item, t)
                thing = thing.resize((max(1, int(thing.width * sc)), max(1, int(thing.height * sc))))
                L, R = joints["hand_left"], joints["hand_right"]
                if len(hands) == 2:
                    ax, ay = (L[0] + R[0]) / 2, (L[1] + R[1]) / 2
                else: ax, ay = joints["hand_right" if "R" in hands else "hand_left"]
                paste(im, thing, ax - thing.width * grip[0], ay - thing.height * grip[1])
                hd = ImageDraw.Draw(im)
                for k in hands:  # fingers go on top of the object
                    hx, hy = joints["hand_left" if k == "L" else "hand_right"]; r = 13 * sc
                    hd.ellipse((hx - r, hy - r, hx + r, hy + r), fill=INK)
            left, top = x - 300 * sc, y - 975 * sc
            if action == "swim":  # drop the ground shadow, then lay the whole body flat without cropping
                im.putalpha(im.getchannel("A").point(lambda v: 0 if v < 80 else v))
                im = im.crop(im.getbbox()).rotate(-75, expand=True)
                left, top = x - im.width / 2, y - im.height * .7 + math.sin(t * 5) * 8
            layer = paste(img, im, left, top)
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
        weather_layer(d := ImageDraw.Draw(img, "RGBA"), W, H, kind, wind, t)
        if kind == "storm" and i % max(1, fps * 2) == fps // 2:
            img = Image.alpha_composite(img, Image.new("RGBA", img.size, (255, 255, 255, 150)))
        yield i, img, errors

def check(s):
    errs = validate(s)
    if not errs:
        seen = set()
        for _, _, es in simulate(s):
            for e in es:
                if (e["a"], e["b"]) not in seen: seen.add((e["a"], e["b"])); errs.append(e)
    return {"ok": not errs, "errors": errs}

def render(s, out):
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

def palette(video, n=5):
    """dominant colors of a reference video"""
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", video, "-vf", "fps=1,scale=64:64", "-frames:v", "60",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    q = Image.frombytes("RGB", (64, len(raw) // 192), raw).quantize(n)
    pal = q.getpalette()
    return ["#%02x%02x%02x" % tuple(pal[i * 3:i * 3 + 3]) for _, i in sorted(q.getcolors(), reverse=True)]

PAGE = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>AI Video Studio</title><style>body{font-family:sans-serif;margin:12px;background:#17151f;color:#eee}
textarea{width:100%;height:40vh;box-sizing:border-box}button{font-size:18px;padding:10px 18px;margin:4px}
video{max-width:100%;max-height:70vh}pre{white-space:pre-wrap}</style><h3>AI Video Studio</h3>
<textarea id=s>__SCENE__</textarea><button onclick="go('check')">ตรวจ</button><button onclick="go('render')">สร้างวิดีโอ</button>
<pre id=o></pre><video id=v controls loop playsinline></video>
<script>async function go(a){o.textContent='กำลังทำงาน...';try{const r=await(await fetch('/'+a,{method:'POST',
headers:{'Content-Type':'application/json'},body:s.value})).json();o.textContent=JSON.stringify(r,null,1);
if(r.video)v.src='/video?'+Date.now()}catch(e){o.textContent=e}}</script>"""

def serve(port):
    from http.server import BaseHTTPRequestHandler, HTTPServer
    target = os.path.join(OUT, "preview.mp4")
    class Hd(BaseHTTPRequestHandler):
        def reply(self, body, kind="application/json", code=200):
            self.send_response(code); self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
        def local(self): return self.headers.get("Host", "").split(":")[0] in ("127.0.0.1", "localhost")
        def do_GET(self):
            if not self.local(): return self.reply(b"", code=403)
            if self.path.startswith("/video") and os.path.exists(target):
                with open(target, "rb") as f: return self.reply(f.read(), "video/mp4")
            with open(os.path.join(ROOT, "example.json"), encoding="utf-8") as f: scene = f.read()
            self.reply(PAGE.replace("__SCENE__", scene.replace("<", "&lt;")).encode(), "text/html; charset=utf-8")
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
