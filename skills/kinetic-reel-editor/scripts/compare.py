#!/usr/bin/env python3
"""compare.py before.mp4 after.mp4 out.mp4 [--top "Edited by" --brand "Your name" --cta 'Comment "EDIT" to get the template' --word EDIT --credit "@you" --accent green]
Wraps the finished edit in a before / after showcase frame (small raw clip behind, big edited clip in front)."""
import argparse, html, os, subprocess, tempfile
from common import *
import palette
p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
for k, d in dict(top="Edited with", brand="", cta="", word="", credit="", before_label="Before", after_label="After", accent="green").items(): p.add_argument("--" + k.replace("_", "-"), default=d)
p.add_argument("before"); p.add_argument("after"); p.add_argument("out"); a = p.parse_args()
A = probe(a.after); W, H = 1080, 1920; t = palette.resolve({"accent": a.accent}); hi, lo = t["hi"], t["lo"]; ah = 1056; aw = int(ah * A["width"] / A["height"] / 2) * 2
if aw > 940: aw = 940; ah = int(aw * A["height"] / A["width"] / 2) * 2
ax, ay = (354 if aw <= 620 else (W - aw) // 2), 388 + (1056 - ah) // 2; bh = int(ah * .51 / 2) * 2; bw = int(bh * .5625 / 2) * 2; bx, by = 74, ay + int(ah * .25)
F = pick_fonts(a.top + a.brand + a.cta + a.credit + a.before_label + a.after_label); e = html.escape; cta = e(a.cta); cta = cta.replace(e(a.word), f'<b style="color:{lo}">{e(a.word)}</b>') if a.word else cta
faces = "".join(f'@font-face{{font-family:"{f["family"]}";src:url("file://{f["file"]}");font-weight:{f["weight"]}}}' for f in F["faces"])
pill = lambda x, y, t: f'<div style="position:absolute;left:{x}px;top:{y}px;padding:13px 26px;border-radius:99px;background:linear-gradient(90deg,{lo},{hi});color:#fff;font:600 27px Inter,{html.escape(F["css"])};box-shadow:0 8px 20px rgba(0,0,0,.18)">● {e(t)}</div>'
page = f'''<meta charset=utf-8><style>{faces}*{{margin:0;box-sizing:border-box}}body{{width:{W}px;height:{H}px;background:radial-gradient(120% 70% at 30% 25%,#f6f6f4,#e6e6e3 60%,#dcdcd9);font-family:Inter,{F["css"]};text-align:center;position:relative;letter-spacing:-.03em;color:#141614}}.s{{position:absolute;border-radius:40px;background:#ddd;box-shadow:0 30px 70px rgba(0,0,0,.22)}}</style>
<div style="position:absolute;top:84px;width:100%;font-size:48px;font-weight:450">{e(a.top)}</div><div style="position:absolute;top:146px;width:100%;font-size:98px;font-weight:720;letter-spacing:-.05em">{e(a.brand)}</div>
<div class=s style="left:{bx}px;top:{by}px;width:{bw}px;height:{bh}px"></div><div class=s style="left:{ax}px;top:{ay}px;width:{aw}px;height:{ah}px"></div>{pill(ax+4, ay-76, a.after_label)}{pill(bx+4, by-72, a.before_label)}
<div style="position:absolute;top:{ay+ah+54}px;left:120px;right:120px;font-size:58px;font-weight:480;line-height:1.28;text-wrap:balance">{cta}</div><div style="position:absolute;top:1756px;width:100%;font-size:34px;color:#777;font-weight:450">{e(a.credit)}</div>'''
d = tempfile.mkdtemp(); open(d + "/f.html", "w", encoding="utf-8").write(page)
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    b = pw.chromium.launch(); g = b.new_page(viewport={"width": W, "height": H}); g.goto("file://" + d + "/f.html"); g.evaluate("document.fonts.ready"); g.wait_for_timeout(200); g.screenshot(path=d + "/bg.png")
    for n, w, h in (("a", aw, ah), ("b", bw, bh)): g.set_viewport_size({"width": w, "height": h}); g.set_content(f'<body style="margin:0;background:#000"><div style="width:{w}px;height:{h}px;border-radius:40px;background:#fff">'); g.screenshot(path=f"{d}/{n}.png")
    b.close()
run(["ffmpeg", "-v", "error", "-y", "-loop", 1, "-framerate", 30, "-i", d + "/bg.png", "-i", a.before, "-i", a.after, "-loop", 1, "-i", d + "/a.png", "-loop", 1, "-i", d + "/b.png", "-filter_complex",
     f"[1:v]fps=30,scale={bw}:{bh}:force_original_aspect_ratio=increase,crop={bw}:{bh},format=yuva420p[b0];[4:v]format=gray[bm];[b0][bm]alphamerge[b];[2:v]fps=30,scale={aw}:{ah}:flags=lanczos,format=yuva420p[a0];[3:v]format=gray[am];[a0][am]alphamerge[a];[0:v][b]overlay={bx}:{by}:eof_action=repeat[t];[t][a]overlay={ax}:{ay}:shortest=1,format=yuv420p[v]",
     "-map", "[v]", "-map", "2:a?", "-t", A["duration"], "-c:v", "libx264", "-crf", 18, "-preset", "veryfast", "-c:a", "copy", "-movflags", "+faststart", a.out]); print(a.out)
