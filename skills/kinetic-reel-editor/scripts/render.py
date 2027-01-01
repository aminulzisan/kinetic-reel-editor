#!/usr/bin/env python3
"""render.py plan.json out.mp4            full render
render.py plan.json --stills 1.2,3.4      contact sheet of exact moments (fast check)
render.py plan.json --sheet 24            contact sheet of N even moments
render.py plan.json out.mp4 --range 4-9   just one part (with sound)
render.py plan.json out.mp4 --draft       half resolution"""
import argparse, http.server, json, math, mimetypes, os, re, shutil, subprocess, sys, threading, time, urllib.parse
from concurrent.futures import ProcessPoolExecutor
import numpy as np, cv2
from common import *
import palette, sounds

VID = (".mp4", ".mov", ".webm", ".mkv", ".m4v")
ROOTS = []
class Q(http.server.ThreadingHTTPServer): daemon_threads = True
class Hd(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def do_GET(self):
        p = urllib.parse.unquote(urllib.parse.urlparse(self.path).path); p = os.path.realpath(p.lstrip("/") if os.name == "nt" else p); ok = any(p == r or p.startswith(r + os.sep) for r in ROOTS) and os.path.isfile(p)
        b = open(p, "rb").read() if ok else b""; self.send_response(200 if ok else 404); self.send_header("Content-Type", mimetypes.guess_type(p)[0] or "application/octet-stream"); self.send_header("Content-Length", str(len(b))); self.send_header("Cache-Control", "max-age=60"); self.end_headers(); self.wfile.write(b)
def serve():
    s = Q(("127.0.0.1", 0), Hd); threading.Thread(target=s.serve_forever, daemon=True).start(); return f"http://127.0.0.1:{s.server_port}"
url = lambda p: "/" + urllib.parse.quote(os.path.realpath(p).replace(os.sep, "/").lstrip("/"))

GRADE = "eq=contrast=1.07:saturation=1.14:brightness=0.012,unsharp=5:5:0.35"
GRADES = {"neon": "eq=contrast=1.12:saturation=1.06:brightness=-0.01,colorbalance=rs=-.03:bs=.07:bm=.04,unsharp=5:5:0.45", "glow": "eq=contrast=1.10:saturation=1.24:brightness=0.02,unsharp=5:5:0.45", "canvas": "eq=contrast=1.10:saturation=1.12:brightness=0.0,unsharp=5:5:0.45", "aqua": "eq=contrast=1.05:saturation=0.86:brightness=0.035,colorbalance=rs=-.05:gs=.01:bs=.04:rm=-.02:bm=.02:rh=-.03:bh=.03,unsharp=5:5:0.5", "studio": "eq=contrast=1.15:saturation=0.94:brightness=-0.015,unsharp=5:5:0.55",
    "verdant": "eq=contrast=1.10:saturation=0.96:brightness=-0.035,colorbalance=gs=.02:gm=.015:bh=-.03,unsharp=5:5:0.45", "ember": "eq=contrast=1.10:saturation=0.84:brightness=-0.02,colorbalance=rs=-.01:bs=.03:rm=-.045:gm=.01:bh=-.04,unsharp=5:5:0.5"}
MATTE_STYLES = ("neon", "canvas", "studio", "aqua", "verdant", "ember")
spoken = lambda s: s["type"] in ("talk", "wave") or (s["type"] == "stage" and bool(s.get("speaker")))  # scenes that show footage
def prep_source(P, base, work):
    """apply clips + crop + grade once, then keep only the frames the talk scenes need"""
    W, H = P["size"]; fps = P["fps"]; src = P.get("source")
    if not src: P["_nframes"] = 1; return
    src = os.path.join(base, src); I = probe(src); clips = P.get("clips") or [[0, I["duration"]]]; P["_dur"] = sum((c["out"] - c["in"]) if isinstance(c, dict) else c[1] - c[0] for c in clips)
    if "width" not in I: P["_nframes"] = 1
    key = sha(src, os.path.getmtime(src), clips, W, H, fps, P.get("grade"), P.get("crop"), *([P["style"]] if P.get("style", "kinetic") != "kinetic" else [])); mp4 = f"{work}/base_{key}.mp4"; P["_key"] = key
    g = P.get("grade", "auto"); g = GRADES.get(P.get("style"), GRADE) if g == "auto" else (None if g in ("none", False) else g)
    if not os.path.exists(mp4) and "width" in I:
        log("preparing footage ..."); f = []; n = len(clips); d = P.get("crop") or {}; at = 0; ext = []
        for i, c in enumerate(clips):
            c = c if isinstance(c, dict) else {"in": c[0], "out": c[1]}; cx, cy, z = c.get("cx", d.get("cx", .5)), c.get("cy", d.get("cy", .42)), c.get("zoom", d.get("zoom", 1))
            fit = c.get("fit", d.get("fit", 1)); k = max(W / I["width"], H / I["height"]) * z * fit; sw, sh = math.ceil(I["width"] * k / 2) * 2, math.ceil(I["height"] * k / 2) * 2; x = min(max(0, int(cx * sw - W / 2)), sw - W); y = min(max(0, int(cy * sh - H * .42)), max(0, sh - H))
            if sw < W: die(f"clip {i}: fit {fit} is too small for this footage; the sides would be empty")
            F0 = round(at * fps); at += c["out"] - c["in"]; F1 = round(at * fps); ch = min(H, sh); pad = f",pad={W}:{H}:0:{H - ch}" if ch < H else ""; ch < H and ext.append((F0, F1, H - ch, max(24, int(c.get("headTop", d.get("headTop", .05)) * sh * .8))))
            hdr = "zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv," if I.get("hdr") else ""
            f.append(f"[{i}:v]{hdr}fps={fps},scale={sw}:{sh}:flags=lanczos,crop={W}:{ch}:{x}:{y}{',' + g if g else ''}{pad},setsar=1,format=yuv420p,tpad=stop_mode=clone:stop_duration=1,trim=end_frame={F1 - F0},setpts=PTS-STARTPTS[v{i}]")
        cmd = ["ffmpeg", "-v", "error", "-y"]
        for c in clips: a, b = (c["in"], c["out"]) if isinstance(c, dict) else c; cmd += ["-ss", a, "-t", b - a, "-i", src]
        run(cmd + ["-filter_complex", ";".join(f) + ";" + "".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0[v]", "-map", "[v]", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", 13, "-g", 15, mp4 + ".tmp.mp4"])
        if ext: headroom(mp4 + ".tmp.mp4", ext, fps, W, H)
        os.replace(mp4 + ".tmp.mp4", mp4)
    P["_base"] = mp4 if "width" in I else None
    if P["_base"]:  # already dark footage needs less darkening from the style's relight
        c = cv2.VideoCapture(mp4); n = int(c.get(cv2.CAP_PROP_FRAME_COUNT)); L = []
        for q in (.1, .3, .5, .7, .9):
            c.set(cv2.CAP_PROP_POS_FRAMES, int(q * n)); ok, f = c.read()
            if ok: L.append(cv2.cvtColor(cv2.resize(f, (90, 160), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)[:104].mean() / 255)
        P["_dim"] = float(np.clip((np.median(L) - .08) / .24, .25, 1)) if L else 1
    if "width" in I: P["_nframes"] = int(cv2.VideoCapture(mp4).get(cv2.CAP_PROP_FRAME_COUNT))
    if I["audio"]:
        v = f"{work}/voice_{key}.wav"; P["_voice"] = v
        if not os.path.exists(v):
            C = [(c["in"], c["out"]) if isinstance(c, dict) else c for c in clips]; f = ";".join(f"[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d=0.008,afade=t=out:st={max(0,b-a-.008)}:d=0.008[a{i}]" for i, (a, b) in enumerate(C))
            dn = "afftdn=nr=10:nf=-32," if P.get("denoise", True) else ""
            run(["ffmpeg", "-v", "error", "-y", "-i", src, "-filter_complex", f + ";" + "".join(f"[a{i}]" for i in range(len(C))) + f"concat=n={len(C)}:v=0:a=1,highpass=f=75,{dn}equalizer=f=3200:t=q:w=1.1:g=1.8,acompressor=threshold=-20dB:ratio=2.6:attack=8:release=140:makeup=2,loudnorm=I=-16:TP=-2:LRA=9[o]", "-map", "[o]", "-ar", 48000, "-ac", 2, v])

def headroom(path, ext, fps, W, H):
    """fit < 1 leaves an empty strip above the speaker: grow it from the rows above their head.
    The stretch starts at exactly 1:1 so there is no seam, and it softens toward the top."""
    c = cv2.VideoCapture(path); out = path + ".x.mp4"; n = 0
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "13", "-g", "15", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", out], stdin=subprocess.PIPE); M = {}
    for a, b, e, m in ext:
        Y = e + m; u = np.arange(Y) / Y; my = (e + 1 + (m - 1) * u ** (Y / m)).astype(np.float32); M[a] = (b, Y, np.repeat(my[:, None], W, 1), np.repeat(np.arange(W, dtype=np.float32)[None], Y, 0), (np.clip(1.15 - u * 1.25, 0, 1) * 255).astype(np.uint8))
    cur = None
    while True:
        ok, f = c.read()
        if not ok: break
        if n in M: cur = M[n]
        if cur and n >= cur[0]: cur = None
        if cur:
            _, Y, my, mx, al = cur; t = cv2.remap(f, mx, my, cv2.INTER_LINEAR); q = cv2.resize(cv2.GaussianBlur(cv2.resize(t, (W // 8, Y // 8), interpolation=cv2.INTER_AREA), (0, 0), 5), (W, Y), interpolation=cv2.INTER_LINEAR); A = cv2.merge([np.repeat(al[:, None], W, 1)] * 3); f[:Y] = cv2.add(cv2.multiply(q, A, scale=1 / 255), cv2.multiply(t, 255 - A, scale=1 / 255))
        p.stdin.write(cv2.cvtColor(f, cv2.COLOR_BGR2RGB).tobytes()); n += 1
    p.stdin.close(); p.wait(); os.replace(out, path)

BOTH = {"slide": (0, .8), "push": (.2, .34), "sweep": (.05, .6), "ghost": (.25, .44), "dive": (0, .48)}  # both shots are on screen: footage needed before and after the cut
def frame_ranges(P, times):
    """timeline frames needed per talk scene -> source frame numbers"""
    out = []
    for i, s in enumerate(P["scenes"]):
        if not spoken(s): continue
        tr = lambda q: q.get("transition"); pre = BOTH.get(tr(P["scenes"][i - 1]), (0, 0))[0] if i else 0
        a, b = max(0, s["start"] - pre), s["end"] + BOTH.get(tr(s), (0, .06))[1]
        ts = [t for t in times if a - .02 <= t <= b + .02] if times is not None else [a, b]
        if not ts: continue
        f = lambda t, hold=s.get("freezeAt", 1e9): min(P["_nframes"], max(1, int(math.floor(.5 + (s["sourceAt"] + min(t, hold) - s["start"] if "sourceAt" in s else min(t, hold)) * P["fps"])) + 1))
        if times is None: out.append((s, f(a) - 1 or 1, min(f(b) + 1, P["_nframes"])))
        else: out += [(s, f(t), f(t)) for t in ts + ([s["start"] + .1 + k * (s["end"] - s["start"] - .2) / 4 for k in range(5)] if s.get("_matte") or s.get("_look") else [])]
    return out

def extract(P, work, rng):
    d = f"{work}/fr_{P['_key']}/frames"; os.makedirs(d, exist_ok=True); fps = P["fps"]
    for s, a, b in rng:
        b = min(b, P["_nframes"]); miss = [n for n in range(a, b + 1) if not os.path.exists(f"{d}/{n:06d}.jpg")]
        if miss: run(["ffmpeg", "-v", "error", "-y", "-ss", f"{(miss[0]-1)/fps - .001 if miss[0]>1 else 0:.4f}", "-i", P["_base"], "-frames:v", miss[-1] - miss[0] + 1, "-q:v", 2, "-start_number", miss[0], f"{d}/%06d.jpg"])
    return f"{work}/fr_{P['_key']}"

def heads(P, d):
    """head box per talk scene from the mattes: highest point reached, centre and width"""
    for s in P["scenes"]:
        if not (s.get("_matte") or s.get("_look")): continue
        o = s.get("sourceAt", s["start"]); R = []; sub = "matte" if s.get("_matte") else "look"
        for q in np.linspace(o + .1, o + min(s["end"], s.get("freezeAt", 1e9)) - s["start"] - .1, 5):
            n = int(round(q * P['fps'])) + 1; f = f"{d}/{sub}/{n:06d}.jpg"
            if sub == "look" and not os.path.exists(f) and os.path.exists(f"{d}/frames/{n:06d}.jpg"): import matte; matte.matte_range(f"{d}/frames", f"{d}/look", n, n)
            if not os.path.exists(f): continue
            m = cv2.resize(cv2.imread(f, 0), (108, 192), interpolation=cv2.INTER_AREA) > 128; rows = np.where(m.sum(1) > 3)[0]
            if len(rows) < 20: continue
            t = rows[0]; h = m[t:t + max(6, int((rows[-1] - t) * .16))]; c = np.where(h.any(0))[0]; R.append((t / 192, np.where(h)[1].mean() / 108, (c[-1] - c[0]) / 108))
        if R: s["_head"] = {"top": float(min(r[0] for r in R)), "cx": float(np.median([r[1] for r in R])), "w": float(np.median([r[2] for r in R]))}

def sketch(src, out, color="#32a01e"):
    """photo cut-out -> thin green line drawing"""
    im = cv2.imread(src, cv2.IMREAD_UNCHANGED); a = im[..., 3] if im.shape[2] == 4 else np.full(im.shape[:2], 255, np.uint8); k = 1400 / max(im.shape[:2])
    if k < 1: im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); a = cv2.resize(a, im.shape[1::-1])
    g = cv2.createCLAHE(2.5, (8, 8)).apply(cv2.cvtColor(im[..., :3], cv2.COLOR_BGR2GRAY)); g = cv2.bilateralFilter(g, 7, 40, 7); d1, d2 = (cv2.GaussianBlur(g.astype(np.float32), (0, 0), s) for s in (1.0, 2.2)); L = np.clip((d2 - d1) / 9, 0, 1)
    ct, _ = cv2.findContours((a > 128).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); e = np.zeros(g.shape, np.uint8); cv2.drawContours(e, ct, -1, 255, 2, cv2.LINE_AA); L = np.maximum(L * (cv2.erode(a, np.ones((3, 3), np.uint8)) > 128), e / 255.)
    o = np.zeros((*g.shape, 4), np.uint8); o[..., :3] = [int(color[i:i+2], 16) for i in (5, 3, 1)]; o[..., 3] = (L * 235).astype(np.uint8); cv2.imwrite(out, o)

def assets(P, base, work):
    W, H = P["size"]; A = {}; B = {}
    def add(s):
        if not s or s in A: return
        r, _, frag = s.partition("#")
        if r.startswith("prop:"):
            p = f"{SKILL}/assets/props/{r[5:]}.webp"
            if not os.path.exists(p): die(f"no bundled prop '{r[5:]}'. Available: " + ", ".join(sorted(f[:-5] for f in os.listdir(f'{SKILL}/assets/props') if f.endswith('.webp'))))
            if r[5:] not in palette.KEEP_COLOR and P["_theme"].get("recolorProps", True) and palette.dh(P["_theme"]["hue"], 140) > 12:
                q = f"{work}/prop_{r[5:]}_{sha(P['_theme']['hue'], P['_theme']['lo'])}.webp"; os.path.exists(q) or palette.recolor_prop(p, q, P["_theme"]["hue"], P["_theme"]["lo"]); p = q
        elif r.startswith("scene:"): p = f"{SKILL}/assets/scenes/{r[6:]}.jpg"
        else: p = os.path.join(base, r)
        if not os.path.exists(p): die(f"file not found: {r}")
        if p.lower().endswith(VID):
            d = f"{work}/broll_{sha(p, os.path.getmtime(p), W, H, P['fps'])}"
            if not os.path.isdir(d): os.makedirs(d + ".t", exist_ok=True); run(["ffmpeg", "-v", "error", "-y", "-i", p, "-t", 20, "-vf", f"fps={P['fps']},scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H}", "-q:v", 2, f"{d}.t/%06d.jpg"]); os.replace(d + ".t", d)
            B[s] = {"dir": url(d), "n": len(os.listdir(d))}; ROOTS.append(os.path.realpath(d)); return
        if frag == "sketch": k = P["_theme"]["sketch"]; q = f"{work}/sketch_{sha(p, os.path.getmtime(p), k)}.png"; os.path.exists(q) or sketch(p, q, k); p = q
        ROOTS.append(os.path.realpath(p)); A[s] = url(p) + f"?v={int(os.path.getmtime(p))}"
    for s in P["scenes"]:
        for i in s.get("images", []): add(i)
        for e in s.get("elements", []): add(e.get("src")); [add(it["src"]) for it in e.get("items", []) if isinstance(it, dict) and it.get("src")]
        for it in s.get("items", []) if s["type"] == "props" else []: add(it["src"])
        for p in s.get("posts", []) + ([s["post"]] if "post" in s else []): add(p["image"]); add(p.get("avatar"))
        if s["type"] == "blueprint": add(s["src"]); add(s["src"] + "#sketch"); add((s.get("person") or s.get("pop") or {}).get("src"))
        if s["type"] == "photo": add(s["src"])
        if s["type"] in ("orbit", "panel", "studio", "clean"): add(s.get("src"))
        if s["type"] == "scenic": add("scene:" + s.get("view", "garden")); [add(c["src"]) for c in s.get("cards", [])]
        if s["type"] in ("clean", "scenic"): add(s.get("obj"))
        if s["type"] == "clean": [add(c[0]) for c in s.get("corners", [])]
        for c in s.get("captions", []): add(c.get("icon"))
        for x in s.get("items", []) + s.get("tiles", []) + [y for e in s.get("elements", []) for y in e.get("items", [])]:
            if isinstance(x, dict): add(x.get("src"))
        for x in s.get("stops", []): add(x.get("src")); [add(y) for y in x.get("swap", [])]
        if s["type"] == "studio": add("prop:wand"); [add(c[0]) for c in (s.get("corners", [["prop:camera"], ["prop:folder"]]) or [])]
        add(s.get("icon")); [add(e["src"]) for e in s.get("elements", []) if e.get("src")]
    P["_assets"] = A; P["_broll"] = B

REQ = {"talk": [], "photo": ["src"], "plain": [], "grid": ["images"], "props": ["items"], "map": ["from", "to"], "phone": ["posts"], "cta": ["post"], "blueprint": ["src"], "orbit": [], "wall": ["items"], "panel": [], "world": ["stops"], "wave": [], "studio": [], "clean": [], "scenic": [], "stage": []}
def validate(P):
    S = P.get("scenes") or die("plan has no scenes"); t = 0
    for i, s in enumerate(S):
        n = f"scene {i} ({s.get('type')})"
        if s.get("type") not in REQ: die(f"{n}: type must be one of {', '.join(REQ)}")
        for k in ["start", "end"] + REQ[s["type"]]:
            if k not in s: die(f"{n}: missing '{k}'")
        if abs(s["start"] - t) > .011: die(f"{n}: starts at {s['start']} but the previous scene ends at {t}. Scenes must follow each other with no gap")
        if s["end"] - s["start"] < .4: die(f"{n}: shorter than 0.4 s")
        if spoken(s) and not P.get("source"): die(f"{n}: talk scenes need a 'source' video")
        if s["type"] == "grid" and len(s["images"]) != 4: die(f"{n}: grid needs exactly 4 images")
        t = s["end"]
        for c in s.get("captions", []):
            if not any(k in c for k in ("lead", "hero", "tail")): die(f"{n}: a caption needs lead, hero or tail")
            a = c.get("at", s["start"])
            if not s["start"] - .3 <= a <= s["end"]: die(f"{n}: caption at {a} is outside the scene ({s['start']}-{s['end']})")
        for e in s.get("elements", []):
            if "at" not in e and e.get("items"): e["at"] = min(x[1] if isinstance(x, list) else x["at"] for x in e["items"])
            if "at" not in e: die(f"{n}: element {e.get('type')} needs 'at'")
        for it in s.get("items", []) if s["type"] == "props" else []:
            if "at" not in it or "src" not in it: die(f"{n}: every item needs src and at")
    return t

def open_page(pw, base, P):
    b = pw.chromium.launch(args=(["--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist", "--enable-gpu-rasterization"] if os.name == "nt" and os.environ.get("KRE_GPU") != "0" else []) + ["--force-color-profile=srgb", "--disable-lcd-text", "--hide-scrollbars", "--font-render-hinting=none"]); W, H = P["size"]; g = b.new_page(viewport={"width": W, "height": H}); errs = []; g.on("pageerror", lambda e: errs.append(str(e)))
    g.goto(base + url(f"{SKILL}/engine/stage.html")); r = g.evaluate("p=>init(p)", P)
    if errs or r.get("errors"): die("\n".join(errs + r.get("errors", [])))
    return b, g, g.context.new_cdp_session(g), r
def shot(g, cdp, t, q=94, tries=6):
    import base64
    g.evaluate("t=>renderAt(t)", t)
    for k in range(tries):  # a busy computer can fail to capture; the frame is the same on every try
        try: return base64.b64decode(cdp.send("Page.captureScreenshot", {"format": "jpeg", "quality": q, "optimizeForSpeed": True})["data"])
        except Exception as e:
            if k == tries - 1: raise
            log(f"  retrying frame at {t:.2f}s ({str(e).splitlines()[0][:90]})"); time.sleep(.5 * (k + 1))
def worker(a):
    P, roots, f0, f1, out = a; ROOTS[:] = roots; base = serve(); from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b, g, cdp, _ = open_page(pw, base, P); fps = P["fps"]
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", str(fps), "-i", "-", "-vf", "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", str(P.get("crf", 17)), "-g", str(fps), "-threads", "2", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", out], stdin=subprocess.PIPE); t0 = time.time()
        for k, f in enumerate(range(f0, f1)):
            for again in range(4):  # when a frame keeps failing, a fresh browser carries on from the same frame
                try: j = shot(g, cdp, f / fps, tries=3); break
                except Exception:
                    if again == 3: raise
                    log(f"  reopening the browser at {f / fps:.2f}s")
                    try: b.close()
                    except Exception: pass
                    time.sleep(2 + 3 * again); b, g, cdp, _ = open_page(pw, base, P)
            ff.stdin.write(j)
            if k % 60 == 59: log(f"  part {os.path.basename(out)}: {k+1}/{f1-f0} frames, {(k+1)/(time.time()-t0):.1f} fps")
        ff.stdin.close(); ff.wait(); b.close()
    return out

def readwav(p, sr=48000):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-ac", "2", "-ar", str(sr), "-"], capture_output=True); return np.frombuffer(r.stdout, np.float32).reshape(-1, 2).copy()
def mix(P, sfx, dur, base, work, out):
    sr = 48000; N = int(dur * sr); M = np.zeros((N, 2), np.float32); g = P.get("levels", {}); v = np.zeros((N, 2), np.float32)
    if P.get("_voice"): x = readwav(P["_voice"])[:N]; v[:len(x)] = x
    if P.get("voiceover"): x = readwav(os.path.join(base, P["voiceover"]))[:N]; v[:len(x)] += x
    M += v * g.get("voice", 1); C = {}; last = {}
    for s in sfx:  # same sound twice within 45 ms = one sound
        if s.get("path"):  # chosen from a sound pack by sounds.py
            x = sounds.clip(s, C); i = int(s["start"] * sr); x = x[max(0, -i):]; i = max(0, i); n = min(len(x), N - i)
            if n > 0: M[i:i + n] += x[:n] * s["gain"] * g.get("sfx", .46)
            continue
        if s["t"] - last.get(s["name"], -1) < .045: continue
        last[s["name"]] = s["t"]; own = os.path.join(base, "sfx", s["name"] + ".wav"); p = own if os.path.exists(own) else f"{SKILL}/assets/sfx/{s['name']}.wav" if not os.path.exists(os.path.join(base, s["name"])) else os.path.join(base, s["name"])
        if not os.path.exists(p): log("warning: no sound called", s["name"]); continue
        if s["name"] not in C: C[s["name"]] = readwav(p)
        x = C[s["name"]]; i = int(s["t"] * sr); n = min(len(x), N - i)
        if n > 0: M[i:i + n] += x[:n] * s["gain"] * g.get("sfx", .46)
    mu = P.get("music", "auto"); mu = {"file": mu} if isinstance(mu, str) else (mu or {"file": "none"})
    if mu.get("file", "auto") != "none":
        e = np.abs(v).max(1); k = int(.02 * sr); e = np.array([e[i:i + k].max() for i in range(0, N, k)]); d = np.zeros_like(e); a = 0
        for i, q in enumerate(e): z = min(1, q / .08); a = a + (z - a) * (.35 if z > a else .035); d[i] = a
        duck = np.interp(np.arange(N), np.arange(len(d)) * k, 1 - .42 * d)[:, None].astype(np.float32); loop = lambda x: np.tile(x, (math.ceil(N / len(x)), 1))[:N]
        if mu.get("file", "auto") == "auto":
            st = P.get("style", "kinetic"); st = {"verdant": "glow", "ember": "studio"}.get(st, st); pair = ("soft", "drive") if st == "kinetic" else (st + "_a", st + "_b"); BPMS = {"neon": 120, "glow": 100, "canvas": 113, "studio": 96, "aqua": 110}
            A, B = (loop(readwav(f"{SKILL}/assets/music/{n}." + ("flac" if st == "kinetic" else "ogg"))) for n in pair); bar = 4 * 60 / BPMS.get(st, 112); sw = mu.get("switchAt", dur * .5); sw = round(sw / bar) * bar; w = np.clip((np.arange(N) / sr - sw) / .06, 0, 1)[:, None].astype(np.float32); X = A * (1 - w) * .9 + B * w
        else: x = readwav(os.path.join(base, mu["file"]))[int(mu.get("from", 0) * sr):]; X = loop(x) * (.11 / (np.sqrt((x ** 2).mean()) + 1e-6))
        f = np.clip(np.arange(N) / sr / .15, 0, 1) * np.clip((dur - np.arange(N) / sr) / 1.0, 0, 1); M += X * duck * f[:, None].astype(np.float32) * g.get("music", .13) * mu.get("gain", 1)
    from scipy.io import wavfile
    t = f"{work}/mix_raw.wav"; wavfile.write(t, sr, M); j = subprocess.run(["ffmpeg", "-hide_banner", "-i", t, "-af", "loudnorm=I=-14:TP=-1.2:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr; m = json.JSONDecoder().raw_decode(j[j.rindex("{"):])[0]
    run(["ffmpeg", "-v", "error", "-y", "-i", t, "-af", (f"volume={-14-float(m['input_i']):.2f}dB," if np.isfinite(float(m["input_i"])) else "") + "alimiter=limit=0.86:attack=2:release=60:level=false", "-ar", sr, "-c:a", "pcm_s16le", out])

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("plan"); ap.add_argument("out", nargs="?"); ap.add_argument("--stills"); ap.add_argument("--sheet", type=int); ap.add_argument("--range"); ap.add_argument("--draft", action="store_true"); ap.add_argument("--jobs", type=int, default=workers(4, .7)); ap.add_argument("--work"); a = ap.parse_args()
    P = json.load(open(a.plan, encoding="utf-8")); base = os.path.dirname(os.path.abspath(a.plan)); work = os.path.abspath(a.work or os.path.join(base, ".render")); os.makedirs(work, exist_ok=True)
    P["size"] = P.get("size", [1080, 1920]); P["fps"] = P.get("fps", 30)
    if a.draft: P["size"] = [x // 4 * 2 for x in P["size"]]
    th = P.get("theme") or {}
    if th.get("accent") == "auto":
        c = f"{work}/palette.json"; key = sha(P.get("source"), th); r = json.load(open(c, encoding="utf-8")) if os.path.exists(c) else {}
        if r.get("key") != key:
            if not P.get("source"): r = {"accent": "green", "mode": "light", "why": ["no footage to read"]}
            else: r = palette.choose(os.path.join(base, P["source"]), " ".join(re.findall(r"[\u0900-\u09ff]+|[A-Za-z]{3,}", json.dumps([s.get("captions", []) for s in P["scenes"]], ensure_ascii=False))), th.get("topic", ""), th.get("brand"), os.path.join(base, th["logo"]) if th.get("logo") else None)
            json.dump({**r, "key": key}, open(c, "w", encoding="utf-8"), ensure_ascii=False)
        th = {**{k: v for k, v in th.items() if k not in ("topic", "brand", "logo")}, "accent": r["accent"], "mode": th.get("mode", r["mode"])}; log(f"colour: {r['accent']} ({'; '.join(r['why'])}), {th['mode']} graphics")
    st = P.get("style", "kinetic"); st in ("kinetic", *palette.STYLES) or die(f"style must be one of: kinetic, {', '.join(palette.STYLES)}")
    if st != "kinetic": own = th.get("accent", "signature") == "signature"; th = {**th, "mode": th.get("mode", palette.STYLE_MODE[st]), **({"accent": palette.STYLES[st]} if own else {})}
    P["_theme"] = palette.resolve(th); P["_style"] = {**palette.style_colors("canvas" if st == "kinetic" else st, P["_theme"]["hue"] if st == "kinetic" or not own else None), **(th.get("style") or {})}; dur = P["duration"] = validate(P); prep_source(P, base, work)
    if P.get("source") and dur > P["_dur"] + .1: log(f"note: scenes run to {dur}s but the footage is {P['_dur']:.2f}s; the last frame will hold")
    fps = P["fps"]; lo, hi = map(float, a.range.split("-")) if a.range else (0, dur); hi = min(hi, dur); times = None
    if a.stills: times = [float(x) for x in a.stills.split(",")]
    elif a.sheet: times = [(k + .5) * dur / a.sheet for k in range(a.sheet)]
    elif not a.out: die("give an output file, --stills or --sheet")
    if times: times = [round(t * fps) / fps for t in times]
    import matte; cut = any(s["type"] == "talk" or (s["type"] == "stage" and spoken(s)) for s in P["scenes"]) and matte.ready()
    for s in P["scenes"]:
        if s["type"] == "talk": top = any(c.get("y", .18) == "head" or c.get("y", .18) < .45 for c in s.get("captions", [])) or any(e["type"] == "tag" for e in s.get("elements", [])); s["_matte"] = cut and s.get("matte", True) and (any(c.get("depth") for c in s.get("captions", []) + s.get("elements", [])) or (top and s.get("scrim") is not False and st == "kinetic") or (st in MATTE_STYLES and s.get("grade") is not False))
    for s in P["scenes"]:
        if s["type"] in ("talk", "wave") and not s.get("_matte") and cut and st != "kinetic": s["_look"] = True
        if s["type"] == "stage" and spoken(s): s["_matte"] = s["speaker"].get("mode", "cut") != "card" and matte.ready(); s["_look"] = not s["_matte"] and cut
    if P.get("_base"):
        rng = [r for r in frame_ranges(P, times) if times or (r[0]["start"] < hi and r[0]["end"] > lo - 1)]; d = extract(P, work, rng); P["_work"] = url(d); ROOTS.append(os.path.realpath(d)); t0 = time.time(); import matte
        matte.matte_all([(f"{d}/frames", f"{d}/matte", x, y) for s, x, y in rng if s.get("_matte")])
        heads(P, d)
        if P.get("_voice"):
            v = np.abs(readwav(P["_voice"])).max(1)
            for s in P["scenes"]:
                if s["type"] == "wave": x = v[int(s["start"] * 48000):int(s["end"] * 48000)]; k = max(1, len(x) // 130); e = np.array([x[i * k:(i + 1) * k].max() for i in range(130)]); s["_env"] = [round(float(z), 3) for z in np.clip(e / (e.max() + 1e-6), 0, 1) ** .7]
        log(f"footage ready ({time.time()-t0:.0f}s)")
    assets(P, base, work); P["_font"] = pick_fonts(json.dumps(P["scenes"], ensure_ascii=False), {k: os.path.join(base, v) if k == "hero" else v for k, v in ({"hero": P["font"]} if isinstance(P["font"], str) else P["font"]).items()} if P.get("font") else None)
    ROOTS.extend(os.path.realpath(p) for p in (f"{SKILL}/engine", f"{SKILL}/assets", os.path.join(CACHE, "fonts")))
    for f in P["_font"]["faces"]: ROOTS.append(os.path.realpath(f["file"])); f["url"] = url(f["file"])
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b, g, cdp, r = open_page(pw, serve(), P)
        for w in dict.fromkeys(r["warnings"]): log("WARNING:", w)
        if times:
            ims = []
            for t in times:
                im = cv2.imdecode(np.frombuffer(shot(g, cdp, t), np.uint8), 1); k = (1920 if len(times) == 1 else 640) / im.shape[0]; im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); cv2.putText(im, f"{t:.2f}", (8, 24), 0, .7, (0, 0, 0), 4); cv2.putText(im, f"{t:.2f}", (8, 24), 0, .7, (255, 255, 255), 2); ims.append(cv2.copyMakeBorder(im, 0, 0, 0, 6, 0, value=(120, 120, 120)))
            per = min(len(ims), 6 if ims[0].shape[1] < 500 else 3)
            while len(ims) % per: ims.append(ims[0] * 0)
            o = a.out or os.path.join(work, "sheet.jpg"); cv2.imwrite(o, np.vstack([np.hstack(ims[i:i + per]) for i in range(0, len(ims), per)]), [1, 90]); print(o); return
        b.close()
    f0, f1 = round(lo * fps), round(hi * fps); J = max(1, min(a.jobs, (f1 - f0) // 30 or 1)); E = np.linspace(f0, f1, J + 1).astype(int); t0 = time.time(); log(f"rendering {f1-f0} frames with {J} workers")
    jobs = [(P, ROOTS, int(E[i]), int(E[i + 1]), f"{work}/seg{i}.mp4") for i in range(J)]
    with ProcessPoolExecutor(J) as ex: fs = [ex.submit(worker, j) for j in jobs]; bad = [i for i, f in enumerate(fs) if f.exception()]
    if bad and J > 1:  # usually too little memory for them all at once
        log(f"{len(bad)} of {J} parts failed ({(str(fs[bad[0]].exception()) or 'no reason given').splitlines()[0][:90]}); making them again one at a time")
        for i in bad:
            with ProcessPoolExecutor(1) as ex: fs[i] = ex.submit(worker, jobs[i])
    segs = [f.result() for f in fs]
    open(f"{work}/segs.txt", "w", encoding="utf-8").write("".join(f"file '{s}'\n" for s in segs)); cues = sounds.arrange(P, r["sfx"], base); mix(P, cues, dur, base, work, f"{work}/mix.wav")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", 0, "-i", f"{work}/segs.txt", "-ss", lo, "-t", hi - lo, "-i", f"{work}/mix.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-shortest", a.out])
    json.dump(cues, open(f"{work}/sfx_used.json", "w", encoding="utf-8")); print(f"{a.out}  {probe(a.out)['duration']:.2f}s, {len(cues)} sound cues{sounds.about(cues)}, rendered in {time.time()-t0:.0f}s")
if __name__ == "__main__": main()
