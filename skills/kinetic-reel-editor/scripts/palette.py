#!/usr/bin/env python3
"""palette.py video.mp4 [--topic "money business"] [--brand "#0a63e6" | --logo logo.png] [--preview out.jpg]
Studies the footage and ranks accent colours for it. Prints JSON: the pick, the reasons, and runners-up.
--preview renders the top three on a real frame so you can choose with your own eyes.
Used automatically when the plan says "theme": {"accent": "auto"}."""
import argparse, json, os, re, sys
import numpy as np, cv2
from common import *

# ---------- OKLCH colour maths ----------
M1 = np.array([[.4122214708, .5363325363, .0514459929], [.2119034982, .6806995451, .1073969566], [.0883024619, .2817188376, .6299787005]])
M2 = np.array([[.2104542553, .793617785, -.0040720468], [1.9779984951, -2.428592205, .4505937099], [.0259040371, .7827717662, -.8086757660]])
I1, I2 = np.linalg.inv(M1), np.linalg.inv(M2)
def to_lch(rgb):
    c = np.asarray(rgb, float) / 255; c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
    o = np.cbrt(np.clip(c @ M1.T, 0, None)) @ M2.T; return o[..., 0], np.hypot(o[..., 1], o[..., 2]), np.degrees(np.arctan2(o[..., 2], o[..., 1])) % 360
def lin_rgb(L, C, h):
    a, b = C * np.cos(np.radians(h)), C * np.sin(np.radians(h)); return ((np.stack([L, a, b], -1) @ I2.T) ** 3) @ I1.T
def enc(c): c = np.clip(c, 0, 1); return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)
def hexc(L, C, h):
    """OKLCH -> hex, giving up chroma (never lightness) to stay inside sRGB"""
    lo, hi = 0, C
    for _ in range(18):
        m = (lo + hi) / 2; r = lin_rgb(np.float64(L), np.float64(m), h); lo, hi = (m, hi) if (r > -.0005).all() and (r < 1.0005).all() else (lo, m)
    return "#%02x%02x%02x" % tuple(int(round(v * 255)) for v in enc(lin_rgb(np.float64(L), np.float64(lo), h)))
def rgb(h): return [int(h[i:i + 2], 16) for i in (1, 3, 5)]
def contrast(a, b):
    def Y(h): c = np.array(rgb(h)) / 255; c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); return float(c @ [.2126, .7152, .0722])
    x, y = sorted((Y(a), Y(b)), reverse=True); return (x + .05) / (y + .05)

# ---------- a complete theme from one hue ----------
# hand-tuned anchors: hue, deep tone (L, C), bright tone L, hue shift of the bright tone
ANCH = [(25, .575, .215, .715, 14), (42, .653, .205, .796, 27), (77, .62, .135, .834, 11), (112, .67, .18, .87, 5), (140, .692, .218, .846, -6.5), (175, .66, .14, .83, -6), (215, .62, .14, .80, -7),
        (259, .537, .213, .738, -18), (289, .478, .25, .67, 13), (328, .55, .25, .73, 10), (358, .58, .23, .745, 10)]
NAMES = {"red": 25, "orange": 42, "gold": 77, "lime": 118, "green": 140, "teal": 175, "cyan": 215, "blue": 259, "violet": 289, "magenta": 328, "pink": 358}
def interp(h):
    A = ANCH + [(ANCH[0][0] + 360,) + ANCH[0][1:]]; h = h % 360; h = h + 360 if h < A[0][0] else h
    for a, b in zip(A, A[1:]):
        if a[0] <= h <= b[0]: t = (h - a[0]) / (b[0] - a[0]); return [a[i] + (b[i] - a[i]) * t for i in range(1, 5)]
def dh(a, b): return abs((a - b + 180) % 360 - 180)

def make_theme(h, mode="light", alt=None):
    L, C, HL, sh = interp(h); hh = h + sh
    while contrast(hexc(L, C, h), "#ffffff") < 2.45: L -= .01      # deep tone must read on white
    # on footage the text sits on a near-black gradient: lift the same hue until it glows
    fL, fH = L, HL
    while contrast(hexc(fL, C, h), "#171b1c") < 4.9 and fL < .8: fL += .01
    fH = max(HL, min(.93, fL + .135))
    alt = alt if alt is not None else (h + 150) % 360; near_red = dh(h, 22) < 40
    t = {"hi": hexc(HL, .24, hh), "lo": hexc(L, C, h), "fhi": hexc(fH, .22, hh), "flo": hexc(fL, C, h), "pill": hexc(.87, .2, hh), "pillhi": hexc(.915, .15, hh), "ink": hexc(.42, .14, h), "leak": [hexc(.80 if 60 < h < 230 else .62, .32, h), hexc(.965, .06, hh)], "leak2": [hexc(.45, .32, alt), hexc(.93, .05, alt)],
         "alert": ["#3a3f3c", "#0e1210"] if near_red else ["#ff4d63", "#c4092e"], "alertPill": ("#ffffff" if mode == "dark" else "#14181a") if near_red else "#c4092e", "alertText": "#14181a" if near_red and mode == "dark" else "#ffffff", "mode": mode, "hue": round(h, 1)}
    if mode == "dark":
        t.update(band=hexc(.36, .13, h), bg1=hexc(.235, .045, h), bg2=hexc(.18, .035, h), bg3=hexc(.13, .02, h), land=hexc(.33, .06, h), landline=hexc(.44, .08, h), route=hexc(.88, .15, hh), split=[hexc(.34, .07, h - 30), hexc(.30, .07, h + 20), hexc(.36, .07, h + 60)], sketch=hexc(.82, .16, hh), shadow="0,0,0")
    else:
        t.update(band=hexc(.90 if 60 < h < 220 else .85, .115 if 155 < h < 235 else .19, hh), bg1=hexc(.955, .055, hh), bg2=hexc(.985, .026, hh), bg3="#ffffff", land=hexc(.905, .072, h), landline=hexc(.82, .095, h), route=hexc(.44, .13, h), split=[hexc(.91, .06, h + 80), hexc(.92, .05, h + 150), hexc(.91, .05, h + 215)], sketch=hexc(.60, .17, h), shadow=",".join(map(str, rgb(hexc(.33, .06, h)))))
    return t

def resolve(theme, analysis=None):
    """plan theme -> full set of colours. accent: a name, '#hex', or missing/'green' for the original look"""
    theme = dict(theme or {}); a = theme.get("accent", "green"); mode = theme.get("mode", "light")
    if a == "green" and mode == "light": full = make_theme(140, mode); full.update(hi="#8bea2f", lo="#3cba12", fhi="#8bea2f", flo="#3cba12", pill="#a9ec3c", pillhi="#c4f76a", band="#bdfb5e", bg1="#e0fcd6", bg2="#f1ffed", land="#cbedbb", landline="#a9d897", leak=["#4dff00", "#eaffd0"], leak2=["#3a00ff", "#e9e2ff"], split=["#bfe4ff", "#ead9fc", "#fdd3e0"], route="#1d6b0c")
    elif isinstance(a, str) and a.startswith("#"): full = make_theme(float(to_lch(rgb(a))[2]), mode)
    elif isinstance(a, (int, float)): full = make_theme(float(a), mode)
    elif a in NAMES: full = make_theme(NAMES[a], mode)
    else: die(f"theme accent must be auto, a hex colour, or one of: {', '.join(NAMES)}")
    return {**full, **{k: v for k, v in theme.items() if k not in ("why",)}}

# ---------- style packs: signature hue, and every colour as OKLCH relative to it ----------
STYLES = {"neon": 250, "glow": 102, "canvas": 312, "studio": 38, "aqua": 195, "verdant": 138, "ember": 70}
STYLE_MODE = {"neon": "dark", "glow": "dark", "canvas": "light", "studio": "light", "aqua": "light", "verdant": "dark", "ember": "dark"}
_BASE = dict(c0=(.95, .06, 200), c1=(.84, .135, 218), c2=(.55, .24, 262), c3=(.45, .2, 275), tint=(.42, .25, 282), tint2=(.30, .20, 285), deep=(.20, .10, 275), deep2=(.26, .05, 260), cool=(.80, .05, 275), boxFill=(.24, .06, 265), world=(.55, .19, 262), w1=(.55, .24, 262), w2=(.90, .15, 200), p1=(.90, .12, 200), p2=(.62, .2, 255))
_OWN = {"neon": {},
        "verdant": dict(c0=(.93, .18, 126), c1=(.83, .25, 137), c2=(.70, .23, 141), c3=(.46, .16, 141), tint=(.62, .18, 140), tint2=(.62, .06, 140), deep=(.16, .05, 141), deep2=(.42, .145, 139), cool=(.93, .05, 135), boxFill=(.18, .05, 140), world=(.40, .13, 140), w1=(.70, .23, 141), w2=(.93, .18, 126), p1=(.90, .19, 130), p2=(.64, .21, 141)),
        "ember": dict(c0=(.90, .15, 86), c1=(.80, .175, 70), c2=(.70, .18, 56), c3=(.46, .12, 52), tint=(.60, .16, 60), tint2=(.45, .06, 60), deep=(.145, .03, 62), deep2=(.34, .085, 62), cool=(.95, .04, 85), boxFill=(.17, .03, 60), world=(.34, .085, 62), w1=(.80, .175, 70), w2=(.90, .15, 86), p1=(.88, .15, 84), p2=(.66, .17, 52)),
        "glow": dict(c0=(.97, .10, 102), c1=(.925, .192, 102), c2=(.82, .17, 88), c3=(.70, .16, 70), tint=(.60, .13, 90), tint2=(.40, .09, 85), deep=(.22, .04, 95), deep2=(.27, .045, 95), cool=(.95, .03, 95), boxFill=(.27, .055, 105), world=(.93, .185, 102), w1=(.86, .17, 92), w2=(.30, .02, 95), p1=(.95, .17, 102), p2=(.83, .17, 82)),
        "canvas": dict(c0=(.90, .07, 312), c1=(.71, .20, 310), c2=(.55, .27, 312), c3=(.42, .2, 312), tint=(.35, .18, 305), tint2=(.25, .12, 305), deep=(.19, .06, 305), deep2=(.25, .06, 305), cool=(.92, .02, 305), boxFill=(.22, .06, 305), world=(.545, .185, 31), w1=(.55, .285, 320), w2=(.93, .19, 104), p1=(.94, .185, 104), p2=(.83, .17, 80)),
        "studio": dict(c0=(.87, .15, 78), c1=(.755, .18, 56), c2=(.64, .225, 36), c3=(.55, .22, 28), tint=(.30, .03, 250), tint2=(.22, .02, 250), deep=(.18, .03, 40), deep2=(.24, .03, 40), cool=(.9, .02, 250), boxFill=(.22, .04, 40), world=(.62, .21, 36), w1=(.64, .22, 36), w2=(.87, .15, 78), p1=(.87, .15, 78), p2=(.66, .21, 40)),
        "aqua": dict(c0=(.965, .055, 178), c1=(.885, .125, 193), c2=(.725, .145, 232), c3=(.56, .10, 205), ink2=(.36, .065, 205), tint=(.62, .045, 205), tint2=(.40, .04, 205), deep=(.185, .035, 200), deep2=(.42, .075, 192), cool=(.965, .022, 205), boxFill=(.22, .04, 200), world=(.62, .12, 200), w1=(.86, .155, 184), w2=(.95, .055, 203), p1=(.90, .11, 192), p2=(.62, .13, 225))}
def style_colors(style, hue=None):
    d = 0 if hue is None else hue - STYLES[style]; o = {k: hexc(L, C, (h + d) % 360) for k, (L, C, h) in {**_BASE, **_OWN[style]}.items()}
    o["cards"] = [o["c2"], "#c41f2c", "#d99a1b", "#7a2be0", "#15936e", "#d1408f"]; o["layers"] = ["#2f63cc", "#bf2430", "#36b39b", "#9ccb28", "#e07a1f"]; return o

def recolor_prop(src, out, hue, lo):
    """turn the lime parts of a bundled prop into the theme colour; everything else stays as it is"""
    im = cv2.imread(src, cv2.IMREAD_UNCHANGED); f = im[..., 2::-1].astype(float); L, C, h = to_lch(f); w = np.clip((C - .07) / .05, 0, 1) * np.clip((24 - np.abs((h - 133 + 180) % 360 - 180)) / 9, 0, 1) * (L > .38)
    tl, tc, _ = to_lch(np.array(rgb(lo))); nL = np.clip(L + (tl - .715) * .8, .06, .97); nC = C * (tc / .2); nh = hue + (h - 133) * .4
    c = lin_rgb(nL, nC, nh)
    for _ in range(6):
        bad = ((c < -.001) | (c > 1.001)).any(-1)
        if not bad.any(): break
        nC = np.where(bad, nC * .85, nC); c = lin_rgb(nL, nC, nh)
    im[..., 2::-1] = (f * (1 - w[..., None]) + enc(c) * 255 * w[..., None]).round().clip(0, 255).astype(np.uint8); cv2.imwrite(out, im, [cv2.IMWRITE_WEBP_QUALITY, 92])
KEEP_COLOR = {"globe", "cash", "house", "passport", "gradcap", "coins", "hourglass", "burger", "ice", "camera", "folder", "rope", "wand", "nib"}

# ---------- reading the footage ----------
TOPICS = [("money and growth", {"green": 1, "gold": .7, "teal": .5}, r"টাকা|আয়|ইনকাম|ব্যবসা|বিজনেস|সেল|লাভ|money|cash|income|earn|business|profit|sales|invest|finance|revenue|पैसा|dinero"),
          ("learning and careers", {"blue": .8, "green": .8, "violet": .5, "orange": .4}, r"পড়|শেখ|শিক্ষা|ইউনিভার্সিটি|কোর্স|ইংলিশ|স্কিল|university|student|learn|course|english|skill|career|study|exam|school"),
          ("technology", {"blue": 1, "violet": .9, "cyan": .8}, r"সফটওয়্যার|অ্যাপ|ওয়েবসাইট|এআই|software|app\b|website|\bai\b|code|tech|computer|automation|crypto"),
          ("health and calm", {"teal": 1, "green": .7, "cyan": .7}, r"স্বাস্থ্য|ডাক্তার|ওজন|ঘুম|health|doctor|weight|sleep|wellness|fitness|yoga|skin"),
          ("food and energy", {"orange": 1, "red": .7, "gold": .6}, r"খাবার|রেস্টুরেন্ট|রান্না|food|restaurant|recipe|cook|coffee|burger|gym|sport|energy"),
          ("beauty and lifestyle", {"pink": 1, "magenta": .8, "violet": .6}, r"মেকআপ|ফ্যাশন|সৌন্দর্য|beauty|makeup|fashion|style|wedding|skincare|dress"),
          ("property and premium", {"gold": 1, "teal": .5, "blue": .4}, r"ফ্ল্যাট|জমি|বাড়ি|লাক্সারি|property|real estate|apartment|luxury|premium|villa|jewel"),
          ("travel", {"cyan": 1, "blue": .8, "orange": .5}, r"ভ্রমণ|ভিসা|ফ্লাইট|travel|visa|flight|trip|tour|abroad|beach"),
          ("warning or loss", {"orange": .6, "red": .5}, r"সাবধান|বিপদ|প্রতারণা|warning|danger|scam|risk")]
def sample(video, n=12):
    import onnxruntime as ort, matte
    c = cv2.VideoCapture(video); N = int(c.get(cv2.CAP_PROP_FRAME_COUNT)); ok_ = matte.ready(); s = ort.InferenceSession(matte.model(), providers=["CPUExecutionProvider"]) if ok_ else None; B, S, Ls = [], [], []; best = None
    for k in range(n):
        c.set(cv2.CAP_PROP_POS_FRAMES, int((k + .5) * N / n)); ok, f = c.read()
        if not ok: continue
        q = 384 / max(f.shape[:2]); im = cv2.resize(f, (int(f.shape[1] * q / 4) * 4, int(f.shape[0] * q / 4) * 4), interpolation=cv2.INTER_AREA); x = im[..., ::-1].astype(np.float32).transpose(2, 0, 1)[None] / 255; z = [np.zeros((1, 1, 1, 1), np.float32)] * 4
        if not ok_: g = np.zeros(im.shape[:2]); g[im.shape[0] // 4:, im.shape[1] // 3: im.shape[1] * 2 // 3] = 1; r = [None, g[None, None]]
        for _ in range(2 if ok_ else 0): r = s.run(None, {"src": x, "r1i": z[0], "r2i": z[1], "r3i": z[2], "r4i": z[3], "downsample_ratio": np.array([1.], np.float32)}); z = r[2:]
        a = r[1][0, 0]; p = np.stack(to_lch(im[..., ::-1]), -1); B.append(p[a < .2]); S.append(p[a > .8]); Ls.append(np.median(p[..., 0]))
    return np.concatenate(B), np.concatenate(S) if sum(map(len, S)) else np.zeros((0, 3)), float(np.median(Ls))

def choose(video, text="", topic="", brand=None, logo=None):
    B, S, Lm = sample(video); mode = "dark" if Lm < .27 else "light"; why = []
    if logo:
        im = cv2.imread(logo, cv2.IMREAD_UNCHANGED); px = im[..., :3][..., ::-1].reshape(-1, 3) if im.shape[2] == 3 else im[im[..., 3] > 128][:, 2::-1]; L, C, h = to_lch(px); m = C > .06
        if m.any(): H = np.histogram(h[m], 72, (0, 360), weights=C[m])[0]; H = H + .5 * (np.roll(H, 1) + np.roll(H, -1)); brand = hexc(.6, .2, H.argmax() * 5 + 2.5)
    if brand: h = float(to_lch(rgb(brand))[2]); return {"accent": brand, "hue": round(h, 1), "mode": mode, "why": ["brand colour given"], "ranked": []}
    def hist(P):
        if not len(P): return np.zeros(72), 0
        skin = (dh_v(P[:, 2], 55) < 24) & (P[:, 1] > .03) & (P[:, 1] < .15) & (P[:, 0] > .35); m = (P[:, 1] > .035) & ~skin; return np.histogram(P[m, 2], 72, (0, 360), weights=P[m, 1])[0] / len(P), float(P[:, 1].mean())
    hb, cb = hist(B); hs, cs = hist(S); allh = hb + .6 * hs; cen = np.arange(72) * 5 + 2.5; mass = lambda H, h, w: float(H[dh_v(cen, h) <= w].sum()); tot = allh.sum() + 1e-6
    sm = np.convolve(np.r_[allh[-3:], allh, allh[:3]], np.ones(7) / 7, "valid"); dom = float(cen[sm.argmax()]); vivid = np.concatenate([B, S]); v = vivid[(vivid[:, 1] > .11) & (dh_v(vivid[:, 2], 55) > 24)]; vs = len(v) / max(1, len(vivid)); vh = None
    if .003 < vs < .3: H = np.histogram(v[:, 2], 36, (0, 360))[0]; H = H + np.roll(H, 1) + np.roll(H, -1); vh = float(H.argmax() * 10 + 5)
    T = {}; hit = []
    for name, pr, rx in TOPICS:
        n = len(re.findall(rx, f"{text} {topic} {topic}", re.I))
        if n: hit.append((n, name)); [T.__setitem__(k, T.get(k, 0) + w * min(n, 6)) for k, w in pr.items()]
    mx = max(T.values()) if T else 1; hit = [n for _, n in sorted(hit, reverse=True)[:2]]; R = []
    for name, h in NAMES.items():
        camo = min(1, mass(allh, h, 28) / .05); share = mass(allh, h, 28) / tot; comp = max(np.exp(-(dh(h, (dom + o) % 360) / 26) ** 2) * w for o, w in ((180, 1), (150, .85), (210, .85), (120, .6), (240, .6))); echo = float(np.exp(-(dh(h, vh) / 24) ** 2)) if vh is not None else 0
        wear = min(1, mass(hs, h, 32) / (hs.sum() + 1e-6)) * min(1, hs.sum() / .012); chroma = min(1, float(to_lch(rgb(make_theme(h)["flo"]))[1]) / .22); kc = min(1, cb / .035); s = .22 * kc * max(comp, echo * .9) + .16 * (1 - kc * min(1, 1.6 * camo * share)) + .44 * (T.get(name, 0) / mx if T else .4) + .10 * chroma - .14 * wear + (.04 if name == "green" else 0) - (.10 if name == "red" else 0) - (.05 if name in ("gold", "lime") else 0)
        w = [];
        if comp * kc > .6: w.append("contrasts with the background")
        if echo > .6: w.append("picks up a colour already in the shot")
        if T.get(name, 0) / mx > .6: w.append("suits the topic: " + ", ".join(hit))
        if wear > .45: w.append("but close to the speaker's clothes")
        if camo * share > .4: w.append("but blends into the footage")
        R.append((round(float(s), 3), name, w or ["neutral fit"]))
    R.sort(reverse=True)
    return {"accent": R[0][1], "hue": NAMES[R[0][1]], "mode": mode, "why": R[0][2], "footage": {"dominant_hue": round(dom), "vivid_accent_hue": vh, "colourfulness": round(cb, 3), "brightness": round(Lm, 2)}, "ranked": [{"accent": n, "score": s, "why": w} for s, n, w in R[:5]]}
def dh_v(a, b): return np.abs((a - b + 180) % 360 - 180)

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("video"); p.add_argument("--topic", default=""); p.add_argument("--brand"); p.add_argument("--logo"); p.add_argument("--analysis"); p.add_argument("--preview"); a = p.parse_args()
    J = json.load(open(a.analysis, encoding="utf-8")) if a.analysis else {}; r = choose(a.video, " ".join(w["w"] for w in J.get("words", [])), a.topic, a.brand, a.logo); print(json.dumps(r, ensure_ascii=False, indent=1))
    if a.preview:
        import subprocess, tempfile
        I = probe(a.video); t = min(I["duration"] - 2, max(.5, I["duration"] * .3)); sh = (J.get("subjects") or [{}]); cx = next((s["cx"] for s in sh if s.get("from", 0) <= t < s.get("to", 1e9) and "cx" in s), .5); ims = []; d = tempfile.mkdtemp()
        for x in (r["ranked"] or [r])[:3]:
            P = {"source": os.path.abspath(a.video), "clips": [[t, t + 1.5]], "crop": {"cx": cx}, "theme": {"accent": x["accent"], "mode": r["mode"]}, "music": "none", "scenes": [{"type": "talk", "start": 0, "end": .8, "transition": "cut", "captions": [{"at": 0, "y": .75, "lead": x["accent"], "hero": "Headline"}]}, {"type": "props", "start": .8, "end": 2.4, "items": [{"src": "prop:target", "at": .8}], "captions": [{"at": .8, "y": .16, "lead": x["accent"], "hero": "Headline"}], "elements": [{"type": "pill", "at": .9, "text": "badge", "y": .8}]}]}
            f = f"{d}/{x['accent'].strip('#')}"; json.dump(P, open(f + ".json", "w")); q = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "render.py"), f + ".json", f + ".jpg", "--stills", "0.7,2.2", "--work", d + "/w"], capture_output=True, text=True)
            if q.returncode: die(q.stderr[-800:])
            ims.append(cv2.imread(f + ".jpg"))
        cv2.imwrite(a.preview, np.hstack(ims)); print("preview:", a.preview)
