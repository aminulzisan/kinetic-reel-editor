"""Show a finished reel inside a presentation frame: handle, rounded video, its own timeline with a moving playhead, follow line.

  python3 present.py plan.json reel.mp4 out.mp4 --work DIR --handle name --line1 'Follow and comment "SKILL"' --line2 "TO GET ..."
  add --still 5 to write one picture instead (out.png)

The timeline is drawn from the real edit: scenes, voice level, music and every sound cue.
"""
import argparse, json, math, os, random, subprocess, sys
import numpy as np
SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1080, 1920
VX, VY, VW, VH, VR = 275, 260, 530, 942, 34          # the video
PX, PY, PW, PH, PR = 240, 1233, 600, 311, 36         # the timeline panel
INK, FILL, LINE, WAVE = "#0f1a1a", "#274744", "#3f716b", "#7fc4b8"


def readwav(p, sr=8000):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"], capture_output=True)
    return np.abs(np.frombuffer(r.stdout, np.float32))


def cut_points(P, dur):
    """Where the edit joins two pieces of footage, plus the scene changes."""
    c, t = {0.0, dur}, 0
    for k in P.get("clips", []): t += k["out"] - k["in"] if isinstance(k, dict) else k[1] - k[0]; c.add(min(t, dur))
    for s in P["scenes"]: c.add(float(s["start"]))
    c = sorted(c); return [x for i, x in enumerate(c) if i == 0 or x - c[i - 1] > .25]


def tracks(sfx, n=6, gap=.12):
    """Put every sound cue on the first free track, like an editor does."""
    rnd = random.Random(4); rows = [[] for _ in range(n)]
    for s in sorted(sfx, key=lambda s: s["t"]):
        d = s.get("d", .5)
        order = list(range(n)); k = rnd.randint(0, 2); order = order[k:] + order[:k]
        for r in order:
            if not rows[r] or rows[r][-1][0] + rows[r][-1][1] + gap < s["t"]: rows[r].append((s["t"], d, s["name"])); break
    return rows


def timeline(P, dur, voice, sfx, title, x0, pps, y0, k, c, clip=None):
    """SVG of the timeline. x0 = time zero, pps = pixels per second, k = scale of the rows, c = colours."""
    o = []; X = lambda t: x0 + t * pps; x1 = X(dur); rnd = random.Random(7)
    R = lambda x, y, w, h, f, op=1, s="": o.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w, .8):.1f}" height="{h:.1f}" fill="{f}" opacity="{op}" {s}/>')
    T = lambda x, y, t, z, op=.9, st="": o.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{z:.1f}" fill="{c["text"]}" opacity="{op}" {st}>{t}</text>')
    fx = lambda x, y, z: T(x, y, "fx", z, .85, 'font-style="italic" font-family="Inter" text-anchor="end"')
    t = 0; step = 1
    while X(t) < c["right"]:                                                   # ruler
        big = t % 5 == 0; R(X(t), y0, 1 * k ** .3, (9 if big else 5) * k, c["wave"], .75 if big else .4)
        if big and c.get("codes") and t % c["codes"] == 0: T(X(t), y0 - 8 * k, f"00:00:{t:02d}:00", 11 * k, .9, 'text-anchor="middle"')
        t += step
    y = y0 + 23 * k                                                            # the linked edit
    half = min((s["start"] for s in P["scenes"] if s["start"] > dur * .6), default=dur * .66)
    for a, b in ((0, half), (half, dur)):
        R(X(a), y, (b - a) * pps - 1, 20 * k, c["fill"]); T(X(a) + 5 * k, y + 10 * k, title, 8 * k, .9); fx(X(b) - 6 * k, y + 10 * k, 8 * k)
    y += 25 * k; cp = cut_points(P, dur); h = 29 * k                           # the voice
    for a, b in zip(cp, cp[1:]):
        w = (b - a) * pps - 1; R(X(a), y, w, h, c["fill"])
        if w > 26 * k: fx(X(b) - 6 * k, y + 9 * k, 8 * k)
    R(X(0), y + 20 * k, dur * pps, 1 * k ** .3, c["wave"], .7)
    n = int(dur * pps / 1.5); L = max(1, int(dur * 8000 / n)); e = np.array([voice[i * L:(i + 1) * L].max() if i * L < len(voice) else 0 for i in range(n)]); e = e / (e.max() + 1e-6)
    for base, z in ((19 * k, 9 * k), (h - .5 * k, 8 * k)):
        pts = " ".join(f"{X(0) + i * 1.5:.1f},{y + base - v ** .7 * z:.1f}" for i, v in enumerate(e)); o.append(f'<polygon points="{X(0):.1f},{y + base:.1f} {pts} {x1:.1f},{y + base:.1f}" fill="{c["wave"]}"/>')
    y += h + 1; h = 26 * k                                                     # the music
    R(X(0), y, dur * pps, h, c["fill"]); T(x1 - 22 * k, y + 10 * k, "&#9834;", 9 * k); fx(x1 - 6 * k, y + 10 * k, 8 * k)
    for q in (.52, .80): R(X(0), y + h * q, dur * pps, 3.4 * k, c["wave"], .95)
    y += h + 2; h = 27 * k                                                     # the sounds
    for row in tracks(sfx):
        R(c["left"], y + h + .5, c["right"] - c["left"], .8, c["line"], .35)
        for t, d, name in row:
            x, w = X(t), max(d * pps, 4 * k); w = min(w, x1 - x); R(x, y, w, h, c["fill"], 1, f'stroke="{c["line"]}" stroke-width=".8"')
            if w > 20 * k: fx(x + w - 4 * k, y + 9 * k, 8 * k)
            m = max(3, int(w / 1.6)); sd = random.Random(name)
            for b0, z in ((.68, 7), (1, 6)):
                R(x, y + h * b0 - 1, w, 1, c["wave"], .9)
                pts = " ".join(f"{x + w * i / m:.1f},{y + h * b0 - z * k * math.exp(-3 * i / m) * sd.uniform(.25, 1) * min(1, (i + 1) / (m * .15 + 1)):.1f}" for i in range(m + 1)); o.append(f'<polygon points="{x:.1f},{y + h * b0:.1f} {pts} {x + w:.1f},{y + h * b0:.1f}" fill="{c["wave"]}"/>')
        y += h + 2.2 * k
    R(c["left"], y + 6 * k, c["right"] - c["left"], 1.4 * k ** .4, c["wave"], .75)
    return "".join(o)


def leaf(x, y, L, w, a, op=1):
    return f'<path transform="translate({x:.0f} {y:.0f}) rotate({a:.0f})" opacity="{op}" d="M0 0 C {L*.2:.0f} {-w:.0f}, {L*.62:.0f} {-w*.95:.0f}, {L} 0 C {L*.62:.0f} {w*.7:.0f}, {L*.22:.0f} {w*.8:.0f}, 0 0 Z"/>'


def shadows():
    """Soft leaf shadows, as if a plant stood between the window and the wall."""
    a = ['<g fill="#77797c" filter="url(#soft1)" opacity=".5">', '<path d="M1120 -20 C 930 40, 760 60, 520 -30" stroke="#77797c" stroke-width="13" fill="none"/>', '<path d="M1110 60 C 960 150, 800 170, 610 150" stroke="#77797c" stroke-width="11" fill="none"/>']
    for q in ((980, 40, 260, 62, 152), (860, 60, 210, 56, 128), (1000, 90, 230, 60, 118), (900, 160, 230, 60, 96), (1040, 60, 250, 66, 78), (760, 60, 170, 44, 165), (690, 160, 170, 46, 200), (930, 0, 230, 52, 196)): a.append(leaf(*q))
    a.append('</g><g fill="#7c7e81" filter="url(#soft2)" opacity=".42">')
    for q in ((470, 215, 190, 62, 200), (470, 215, 170, 58, 255), (470, 215, 190, 62, 150), (470, 215, 160, 54, 300), (470, 215, 150, 50, 95)): a.append(leaf(*q))
    a.append('</g><g fill="#4b4d50" filter="url(#soft2)" opacity=".62">')
    for i in range(7): a.append(leaf(-8 + 46 * i, 1300 - 14 * i, 270 - 9 * abs(i - 3), 15, -99 + 4 * i))          # palm: blades standing up
    for i in range(8): a.append(leaf(228 - 9 * i, 1200 + 50 * i, 300 - 12 * i, 15, 132 - 2 * i, .95))            # and blades falling to the edge
    a.append("</g>")
    return "".join(a)


def build(P, dur, voice, sfx, A):
    faces = "".join(f'@font-face{{font-family:"{n}";src:url("{A["font"](f)}");font-weight:100 900;font-stretch:50% 150%}}' for n, f in (("Anybody", "Anybody.ttf"), ("Montserrat", "Montserrat.ttf"), ("Inter", "Inter.ttf")))
    esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;"); ttl = esc(A["title"])
    bigx, bigp = -14.0, (W + 90) / dur; px0, pps = PX + 25, (PW - 50) / dur
    big = timeline(P, dur, voice, sfx, ttl, bigx, bigp, 1233, 2.05, dict(fill="#ffffff2e", line="#ffffff80", wave="#ffffffc8", text="#ffffff", left=0, right=W, codes=max(5, math.ceil(dur / 22) * 5)))
    small = timeline(P, dur, voice, sfx, ttl, px0, pps, PY + 3, 1.0, dict(fill=FILL, line=LINE, wave=WAVE, text="#a5d8cf", left=PX, right=PX + PW))
    defs = '<defs><filter id="soft1" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="15"/></filter><filter id="soft2" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="10"/></filter></defs>'
    head = f'<style>{faces}*{{margin:0;box-sizing:border-box}}html,body{{width:{W}px;height:{H}px;overflow:hidden;background:transparent}}svg{{position:absolute;left:0;top:0;font-family:Inter;font-weight:500}}div{{position:absolute}}.c{{left:0;width:100%;text-align:center;white-space:nowrap}}.g{{background:linear-gradient(90deg,#2f7f7f 14%,#1f5557 38%,#10292b 62%,#071010 84%);-webkit-background-clip:text;color:transparent}}</style>'
    back = f'{head}<div style="inset:0;background:linear-gradient(180deg,#fff 0,#fdfdfd 44%,#f1f1f1 50%,#dedede 62%,#d5d5d5 76%,#d7d7d7 100%)"></div><svg width="{W}" height="{H}">{defs}{shadows()}</svg><svg width="{W}" height="{H}" style="opacity:.62;filter:blur(.6px);-webkit-mask-image:linear-gradient(180deg,transparent 56%,#000 66%)">{big}</svg>'
    fr = f'''{head}
<div class="c" style="top:{A.get("hy", 200)}px;font:500 38px Montserrat;color:#141616;letter-spacing:-.01em">{esc(A["handle"])}</div>
<div style="left:{VX}px;top:{VY}px;width:{VW}px;height:{VH}px;border-radius:{VR}px;background:#0b1112;box-shadow:0 14px 34px rgba(20,28,30,.42),0 3px 9px rgba(20,28,30,.30)"></div>
<div style="left:{PX}px;top:{PY}px;width:{PW}px;height:{PH}px;border-radius:{PR}px;background:{INK};box-shadow:10px 20px 44px rgba(20,28,30,.46),0 4px 10px rgba(20,28,30,.3)"></div>
<svg width="{W}" height="{H}" style="clip-path:inset({PY}px {W-PX-PW}px {H-PY-PH}px {PX}px round {PR}px)">{small}</svg>
<div class="c" id="l1" style="top:1571px"><span class="g" style="display:inline-block;font:600 50px/1.45 Montserrat;letter-spacing:-.035em">{"".join(f'<b style="font-weight:850">"{esc(x)}"</b>' if i % 2 else esc(x) for i, x in enumerate(A["line1"].split('"')))}</span></div>
<div class="c" id="l2" style="top:1632px"><span class="g" style="display:inline-block;font:900 31px/1.3 Montserrat;letter-spacing:-.02em">{esc(A["line2"])}</span></div>'''
    mask = f'{head}<div style="inset:0;background:#000"></div><div style="left:0;top:0;width:{VW}px;height:{VH}px;border-radius:{VR}px;background:#fff"></div>'
    lay = {"back": back, "frame": fr, "mask": mask}
    lay["head"] = f'{head}<svg width="20" height="{PH}"><rect x="7.4" y="8" width="1.4" height="{PH-8}" fill="#a9dcd3"/><path d="M3 2h10v7l-5 5-5-5z" fill="#8fcabf"/></svg>'
    lay["bighead"] = f'{head}<svg width="6" height="700"><rect x="2" y="0" width="2" height="700" fill="#fff" opacity=".72"/></svg>'
    return lay, (px0, pps, bigx, bigp)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plan"); ap.add_argument("video"); ap.add_argument("out"); ap.add_argument("--work", required=True); ap.add_argument("--handle", required=True)
    ap.add_argument("--line1", default='Follow and comment "EDIT"'); ap.add_argument("--line2", default="TO GET MORE VIDEOS LIKE THIS ONE!"); ap.add_argument("--title", default="Final edit / Linked Comp 01"); ap.add_argument("--voice"); ap.add_argument("--still", type=float)
    a = ap.parse_args(); P = json.load(open(a.plan, encoding="utf-8")); dur = max(s["end"] for s in P["scenes"]); w = os.path.abspath(a.work); d = os.path.join(w, "present"); os.makedirs(d, exist_ok=True)
    sfx = json.load(open(os.path.join(w, "sfx_used.json"), encoding="utf-8")); D = {}
    for s in sfx:
        n = s["name"]; p = f"{SKILL}/assets/sfx/{n}.wav"
        if n not in D: D[n] = min(3.0, len(readwav(p)) / 8000) if os.path.exists(p) else .5
        s["d"] = D[n]
        if s.get("path"): s.update(d=s["b"] - s["a"], t=max(0, s["start"]), name=s["label"])  # came from a sound pack
    voice = readwav(a.voice or a.video); from playwright.sync_api import sync_playwright
    A = dict(handle=a.handle, line1=a.line1, line2=a.line2, title=a.title, font=lambda f: "file:///" + f"{SKILL}/assets/fonts/{f}".replace(os.sep, "/").replace(" ", "%20"))
    lay, (px0, pps, bx, bp) = build(P, dur, voice, sfx, A)
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=["--force-color-profile=srgb", "--disable-lcd-text"]); g = b.new_page(viewport={"width": W, "height": H})
        for n, h in lay.items():
            f = os.path.join(d, n + ".html"); open(f, "w", encoding="utf-8").write("<!doctype html><meta charset=utf-8>" + h); g.goto("file:///" + f.replace(os.sep, "/")); g.evaluate("document.fonts.ready.then(()=>1)")
            if n == "frame":
                for i in ("l1", "l2"):
                    x = g.evaluate(f"document.querySelector('#{i} span').getBoundingClientRect().width")
                    if x > W * .9: print(f"WARNING: the text in {i} is wider than the frame ({x:.0f} px); shorten it")
            clip = {"mask": (VW, VH), "head": (20, PH), "bighead": (6, 700)}.get(n, (W, H)); g.screenshot(path=os.path.join(d, n + ".png"), omit_background=n != "back", clip={"x": 0, "y": 0, "width": clip[0], "height": clip[1]})
        b.close()
    p = lambda n: os.path.join(d, n + ".png"); loop = lambda n: ["-loop", "1", "-framerate", "30", "-i", p(n)]
    fc = (f"[1:v]scale=out_color_matrix=bt709:out_range=tv,format=yuv444p[bk];[2:v]scale=out_color_matrix=bt709:out_range=tv,format=yuva444p[fr];[4:v]scale=out_color_matrix=bt709:out_range=tv,format=yuva444p[ph];[5:v]scale=out_color_matrix=bt709:out_range=tv,format=yuva444p[bh];[bk][bh]overlay=x='{bx-3:.2f}+{bp:.4f}*t':y=1240:eval=frame:format=yuv444[a];[a][fr]overlay=0:0:format=yuv444[b];"
          f"[0:v]scale={VW}:{VH}:flags=lanczos:in_color_matrix=bt709:out_color_matrix=bt709,format=yuva444p[v];[3:v]format=gray[m];[v][m]alphamerge[vm];[b][vm]overlay={VX}:{VY}:shortest=1:format=yuv444[c];[c][ph]overlay=x='{px0-8:.2f}+{pps:.4f}*t':y={PY}:eval=frame:format=yuv444,format=yuv420p[o]")
    src = ["-i", a.video, *loop("back"), *loop("frame"), *loop("mask"), *loop("head"), *loop("bighead")]
    if a.still is not None: cmd = ["ffmpeg", "-v", "error", "-y", *src, "-filter_complex", fc, "-map", "[o]", "-ss", str(a.still), "-frames:v", "1", a.out]
    else: cmd = ["ffmpeg", "-v", "error", "-y", *src, "-filter_complex", fc, "-map", "[o]", "-map", "0:a?", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-r", "30", "-c:a", "copy", "-t", f"{dur:.3f}", "-movflags", "+faststart", a.out]
    subprocess.run(cmd, check=True); print(a.out)


if __name__ == "__main__": main()
