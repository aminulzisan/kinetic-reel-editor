#!/usr/bin/env python3
"""tighten.py work/analysis.json [--max-pause 0.25] [--drop "12.4-13.9,20-21.5"]
Jump-cuts dead air (and any ranges you name). Writes <dir>/clips.json: the `clips` list for the plan,
plus every word re-timed to the shortened video. Use those word times in the plan."""
import argparse, json, os
p = argparse.ArgumentParser(); p.add_argument("analysis"); p.add_argument("--max-pause", type=float, default=.25); p.add_argument("--drop", default=""); a = p.parse_args()
A = json.load(open(a.analysis, encoding="utf-8")); D = A["duration"]; cut = [tuple(map(float, x.split("-"))) for x in a.drop.split(",") if x.strip()]
for s, e in A.get("silences", []):
    k = a.max_pause / 2; s2, e2 = (0 if s <= .05 else s + k), (D if e >= D - .1 else e - k)
    if e2 - s2 > .12: cut.append((s2, e2))
clips = []; t = 0
for s, e in sorted(cut):
    if s > t + .05: clips.append([round(t, 3), round(s, 3)])
    t = max(t, e)
if D > t + .05: clips.append([round(t, 3), round(D, 3)])
def m(x):
    o = 0
    for s, e in clips:
        if x < s: return round(o, 2)
        if x <= e: return round(o + x - s, 2)
        o += e - s
    return round(o, 2)
inside = lambda x: any(s - .05 <= x <= e + .05 for s, e in clips)
W = [{"w": w["w"], "s": m(w["s"]), "e": m(w["e"])} for w in A.get("words", []) if inside(w["s"])]
o = {"clips": clips, "duration": round(sum(e - s for s, e in clips), 2), "cuts": [m(c) for c in A.get("cuts", []) if inside(c)], "words": W}
json.dump(o, open(os.path.join(os.path.dirname(a.analysis) or ".", "clips.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"{D:.1f}s -> {o['duration']}s, {len(clips)} clips\nclips: {json.dumps(clips)}\n" + "  ".join(f"{w['w']}@{w['s']:.2f}" for w in W))
