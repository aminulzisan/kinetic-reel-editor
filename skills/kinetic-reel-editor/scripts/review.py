#!/usr/bin/env python3
"""review.py plan.json [--analysis work/analysis.json]
Scores a plan the way a senior editor would, before you spend time rendering. FIX lines are mistakes a viewer
will notice; CONSIDER lines are chances to improve. Aim for 90+ and no FIX lines."""
import argparse, json, re, sys
from collections import Counter
from lexicon import digits, is_stop, NEG, nfc
p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("plan"); p.add_argument("--analysis"); p.add_argument("--clips"); a = p.parse_args()
P = json.load(open(a.plan, encoding="utf-8")); S = P["scenes"]; bad, tip = [], []; end = S[-1]["end"]; norm = lambda w: re.sub(r"[^\w\u0900-\u09ff%]+", "", nfc(w).lower())
def words(x, at):
    if not x: return []
    x = {"text": x} if isinstance(x, str) else x
    return [tuple(w) if isinstance(w, list) else (w, x.get("at", at)) for w in x["words"]] if x.get("words") else [(x.get("text", ""), x.get("at", at))]
def review_style():
    """the style packs show whole sentences in many kinds of graphics, so they are judged on timing, pace and variety"""
    st = P["style"]; bad, tip, use = [], [], []; W = digits(json.load(open(a.clips or a.analysis, encoding="utf-8"))["words"]) if a.analysis else []
    def pairs(x):  # every [text, time] in the scene, wherever it is
        if isinstance(x, dict):
            if isinstance(x.get("text"), str) and isinstance(x.get("at"), (int, float)) and x.get("text"): yield x["text"], x["at"]
            for k, v in x.items():
                if k not in ("zoom", "focus", "corners"): yield from pairs(v)
        elif isinstance(x, list):
            if len(x) == 2 and isinstance(x[0], str) and isinstance(x[1], (int, float)): yield x[0], x[1]
            else:
                for v in x: yield from pairs(v)
    def times(x):  # moments when any object or line arrives
        if isinstance(x, dict):
            for k, v in x.items():
                if re.search(r"(^at|At)$", k) and isinstance(v, (int, float)): yield v
                elif k == "swap" and x.get("swapEnd", 0): yield x["swapEnd"]
                elif isinstance(v, (dict, list)): yield from times(v)
        elif isinstance(x, list):
            for v in x: yield from times(v)
    ev = []
    for i, s in enumerate(S):
        d = s["end"] - s["start"]; n = f"scene {i} ({s['type']} {s['start']:.1f}-{s['end']:.1f})"; T = [(w, t) for w, t in pairs(s) if w.strip()]; ob = list(times(s)); ev += [t for _, t in T] + ob; use.append(s["type"] if s["type"] != "talk" else "+".join(sorted({e["type"] for e in s.get("elements", [])} | {"caption:" + (c.get("frame") or "plain") for c in s.get("captions", [])})) or "talk")
        if d > 4.2: bad.append(f"{n} lasts {d:.1f}s with one picture: split it")
        if d < .8: bad.append(f"{n} is only {d:.2f}s: too short")
        if T and s["end"] - max(t for _, t in T) < .19: bad.append(f"{n}: the last word lands {s['end'] - max(t for _, t in T):.2f}s before the cut: end the scene later")
        if T and min([t for _, t in T] + ob) - s["start"] > .8 and s["type"] != "talk": tip.append(f"{n}: empty for the first {min([t for _, t in T] + ob) - s['start']:.1f}s, bring something in earlier")
        for c in s.get("captions", []):
            h = c.get("hero") or {}; t = " ".join(w for w, _ in words(h, 0))
            if t and all(is_stop(w) for w in t.split()) and not NEG.match(t.split()[0].lower()): tip.append(f"{n}: '{t}' is a filler word as the big word")
            if len(t) > 20: bad.append(f"{n}: '{t}' is too long for the big line")
        for w, t in T:
            f = norm(w.split()[0]) if w.split() else ""; m = [x["s"] - t for x in W if f and norm(x["w"]) == f and abs(x["s"] - t) < 2]
            if m and min(m, key=abs) < -.16: bad.append(f"scene {i}: '{w}' appears {-min(m, key=abs):.2f}s after it is spoken: move it to {t + min(m, key=abs):.2f}")
    ev.sort()
    for x, y in zip(ev, ev[1:]):
        if y - x > 2.6: tip.append(f"nothing new on screen from {x:.1f}s to {y:.1f}s")
    if ev and ev[0] > 1.1: bad.append(f"nothing on screen until {ev[0]:.1f}s: the hook needs words or objects in the first second")
    for x, y, z in zip(use, use[1:], use[2:]):
        if x == y == z: tip.append(f"'{x}' three scenes in a row: change one"); break
    sp = sum(s["end"] - s["start"] for s in S if s["type"] == "talk") / end
    if st in ("neon", "canvas", "studio", "aqua", "verdant", "ember") and not .4 <= sp <= .85: tip.append(f"speaker is on screen {sp:.0%} of the time: 45-80% suits this style")
    score = max(0, 100 - 9 * len(bad) - 3 * len(tip)); [print("FIX      ", b) for b in bad]; [print("CONSIDER ", t) for t in tip]; print(f"\nscore {score}/100   style {st}   scenes {len(S)}   average {end/len(S):.1f}s   speaker {sp:.0%}   graphics {dict(Counter(use))}"); sys.exit(0 if not bad else 2)
if P.get("style", "kinetic") != "kinetic": review_style()
H = []; anims = []
for i, s in enumerate(S):
    d = s["end"] - s["start"]; n = f"scene {i} ({s['type']} {s['start']:.1f}-{s['end']:.1f})"
    if d > 4.6: bad.append(f"{n} lasts {d:.1f}s with one picture: split it, or add a second caption, object or punch")
    elif d > 3.6 and len(s.get("captions", [])) + len(s.get("items", [])) + len(s.get("elements", [])) < 2: tip.append(f"{n} is long for a single idea ({d:.1f}s)")
    if d < .75: bad.append(f"{n} is only {d:.2f}s: too short to read")
    C = list(s.get("captions", [])) + [{"at": x["at"], "hero": x["label"], "_l": 1, "out": x.get("out")} for x in s.get("items", []) if x.get("label")]
    for c in C:
        hw = words(c.get("hero"), c.get("at", s["start"])); allw = hw + words(c.get("lead"), c.get("at", s["start"])) + words(c.get("tail"), c.get("at", s["start"])); out = min(c.get("out") or s["end"], s["end"]); t = " ".join(w for w, _ in hw)
        if not hw: continue
        if not c.get("_l"): anims.append((c["hero"].get("anim", c.get("anim", "rise")) if isinstance(c["hero"], dict) else "rise", n)); H.append((t, n))
        if isinstance(c["hero"], dict) and c["hero"].get("anim", c.get("anim")) == "count": hw = [(w, x + c["hero"].get("dur", .8) * .8) for w, x in hw]  # readable once it stops counting
        lt = max(x for _, x in allw); pre = .3 if s.get("transition", "orb") == "orb" and out == s["end"] else .12
        if out - pre - max(x for _, x in hw) < .28: bad.append(f"{n}: '{t}' is readable for only {max(0, out-pre-max(x for _,x in hw)):.2f}s. Start it earlier, or let the scene run longer")
        elif out - lt < .2: tip.append(f"{n}: the small text next to '{t}' lands just before the cut")
        if len(t.split()) > 3 or len(t) > 22: bad.append(f"{n}: headline '{t}' is too long: keep 1-3 words big, move the rest to lead or tail")
        if all(is_stop(w) for w in t.split()) and t: bad.append(f"{n}: '{t}' is a filler word as a headline: pick the word that carries the meaning")
    if s["type"] == "props" and len({it.get("at") for it in s["items"]}) != len(s["items"]): bad.append(f"{n}: two objects arrive at the same moment")
if a.analysis:
    A = json.load(open(a.clips or a.analysis, encoding="utf-8")); W = digits(A["words"])
    for i, s in enumerate(S):
        for c in s.get("captions", []) + [{"hero": x["label"], "at": x["at"]} for x in s.get("items", []) if x.get("label")]:
            for w, t in words(c.get("hero"), c.get("at", s["start"])):
                m = [x["s"] - t for x in W if norm(x["w"]) and norm(x["w"]) == norm(w.split()[0] if w.split() else w) and abs(x["s"] - t) < 2.5]
                if m:
                    o = min(m, key=abs)
                    if o < -.14: bad.append(f"scene {i}: '{w}' appears {-o:.2f}s after it is spoken: move it to {t+o:.2f}")
                    elif o > .35: tip.append(f"scene {i}: '{w}' appears {o:.2f}s before it is spoken")
    talk0 = min((x["s"] for x in W), default=0); first = min([t for w, t in words((S[0].get("captions") or [{}])[0].get("hero"), 9)] or [9])
    if first > max(1.0, talk0 + 1.0): bad.append(f"no headline until {first:.1f}s: the hook needs a big word in the first second")
T = [s.get("transition", "orb") for s in S[:-1]]
for i in range(len(T) - 3):
    if len(set(T[i:i + 4])) == 1: bad.append(f"transition '{T[i]}' used four times in a row from scene {i}"); break
sp = sum(s["end"] - s["start"] for s in S if s["type"] == "talk") / end
if any(s["type"] == "talk" for s in S) and not .35 <= sp <= .72: tip.append(f"speaker is on screen {sp:.0%} of the time: 40-65% keeps both trust and pace")
run_ = 0
for i, s in enumerate(S):
    run_ = run_ + 1 if s["type"] == "talk" else 0
    if run_ == 4: tip.append(f"four speaker shots in a row at scene {i-3}: put a graphic between them")
pr = Counter(x["src"] for s in S for x in s.get("items", []) if x["src"].startswith("prop:"))
for k, v in pr.items():
    if v > 1: tip.append(f"{k} is used {v} times: swap one")
an = Counter(x for x, _ in anims)
if len(anims) >= 6 and an["rise"] == len(anims): tip.append("every headline uses the same animation: try letters, slam, wipe or count on one in three")
for x in ("letters", "slam", "wipe"):
    if an[x] > max(2, len(anims) * .34): tip.append(f"'{x}' is used on {an[x]} of {len(anims)} headlines: it stops feeling special")
for (x, n1), (y, n2) in zip(H, H[1:]):
    if x == y: tip.append(f"'{x}' is the headline twice in a row ({n1}, {n2})")
if not any(s["type"] != "talk" for s in S if s["start"] < 4): tip.append("no graphic in the first 4 seconds")
score = max(0, 100 - 9 * len(bad) - 3 * len(tip)); [print("FIX      ", b) for b in bad]; [print("CONSIDER ", t) for t in tip]
print(f"\nscore {score}/100   scenes {len(S)}   average {end/len(S):.1f}s   speaker {sp:.0%}   animations {dict(an)}   transitions {dict(Counter(T))}"); sys.exit(0 if not bad else 2)
