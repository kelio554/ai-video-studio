#!/usr/bin/env python3
"""python render.py shots.json out.mp4 [--still]   (needs: pip install playwright; playwright install chromium; npm i)"""
import base64, json, pathlib, subprocess, sys
from playwright.sync_api import sync_playwright
HERE = pathlib.Path(__file__).resolve().parent
src, out = pathlib.Path(sys.argv[1]).resolve(), sys.argv[2]
still = "--still" in sys.argv
cfg = json.loads(src.read_text(encoding="utf-8"))
fps = cfg.get("fps", 30)
TYPES = {".js": "text/javascript", ".html": "text/html"}

def serve(route):
    path = route.request.url.split("local/", 1)[1]
    if path.startswith("three/"):
        f = HERE / "node_modules" / path
    elif path.startswith("asset/"):
        f = src.parent / path[6:]
    else:
        f = HERE / path
    if not f.is_file():
        return route.fulfill(status=404, body=str(f))
    route.fulfill(body=f.read_bytes(), content_type=TYPES.get(f.suffix, "application/octet-stream"))

cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-r", str(fps), "-i", "-"]
if cfg.get("audio"):
    cmd += ["-i", str(src.parent / cfg["audio"]), "-c:a", "aac", "-af", "apad", "-shortest"]
cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out]
ff = None if still else subprocess.Popen(cmd, stdin=subprocess.PIPE)

with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
    for i, shot in enumerate(cfg["shots"]):
        page = b.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.route("http://local/**", serve)
        page.goto("http://local/scene.html")
        page.wait_for_function("!!window.setup")
        page.evaluate("([c,i]) => setup(c,i)", [cfg, i])
        n = max(1, round(shot["duration"] * fps))
        for k in ([n // 2] if still else range(n)):
            jpg = base64.b64decode(page.evaluate("t => frame(t)", k / fps))
            if still:
                pathlib.Path(f"{out}_{i}.jpg").write_bytes(jpg)
            else:
                ff.stdin.write(jpg)
        if errors:
            sys.exit("\n".join(errors))
        page.close()
    b.close()
if ff:
    ff.stdin.close()
    sys.exit(ff.wait())
