#!/usr/bin/env python3
"""direct.py work/analysis.json --out plan.json [--accent auto] [--photos dir] [--logo logo.png] [--topic "..."] [--home Bangladesh] [--mode light|dark] [--style auto|kinetic|neon|glow|canvas|studio|aqua|verdant|ember]
The director. Reads the timed transcript and plans the whole edit: which words to put on screen, which scene
suits each phrase, which prop, animation, position and transition. Prints one line per scene with the reason.
Treat the result as a strong first cut: then fix spelling, sharpen headlines and swap anything you can beat."""
import argparse, json, math, os, re, sys
from collections import Counter
from common import *
from lexicon import *

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("analysis"); ap.add_argument("--clips", help="clips.json from tighten.py"); ap.add_argument("--out", default="plan.json"); ap.add_argument("--accent"); ap.add_argument("--style", default="kinetic", choices=["auto", "kinetic", "neon", "glow", "canvas", "studio", "aqua", "verdant", "ember"]); ap.add_argument("--mode"); ap.add_argument("--photos"); ap.add_argument("--logo"); ap.add_argument("--topic", default=""); ap.add_argument("--home"); ap.add_argument("--size", default="1080x1920"); ap.add_argument("--music", default="auto"); ap.add_argument("--fix", default="", help='spelling fixes: "wrong=right; two words=right; filler="'); a = ap.parse_args()
A = json.load(open(a.analysis, encoding="utf-8")); T = json.load(open(a.clips, encoding="utf-8")) if a.clips else None
W = [w for w in (T or A)["words"] if w["w"].strip()]; W or die("no words in the analysis: the clip has no speech, so write the plan by hand"); dur = (T or A)["duration"]; cuts = (T or A).get("cuts", []); OW, OH = map(int, a.size.split("x")); base = os.path.dirname(os.path.abspath(a.out)); home = a.home or HOME.get(A.get("lang"))
def fix(W, rules):
    for r in filter(None, (x.strip() for x in re.split(r"[;\n]", rules))):
        x, _, y = r.partition("="); x = [q.strip(" ,.?!।") for q in x.split()]; y = y.split(); i = 0; hit = 0
        while x and i <= len(W) - len(x):
            if [q["w"].strip(" ,.?!।") for q in W[i:i + len(x)]] == x:
                s0, s1 = W[i]["s"], W[i + len(x) - 1]["e"]; W[i:i + len(x)] = [{"w": w, "s": W[i + j]["s"] if j < len(x) else round(s0 + (s1 - s0) * j / len(y), 2), "e": W[i + j]["e"] if j < len(x) else s1} for j, w in enumerate(y)]; hit += 1; i += len(y)
            else: i += 1
        hit or log(f"note: --fix '{' '.join(x)}' was not found in the transcript")
    return W
W = digits(fix([{**w, "w": nfc(w["w"])} for w in W], nfc(open(a.fix, encoding="utf-8").read() if os.path.isfile(a.fix) else a.fix)))
clean = lambda w: w.strip(" ,.;:।!\"'“”()[]…"); show = lambda ws: " ".join(clean(w["w"]) for w in ws)
freq = Counter(re.sub(r"\W+", "", w["w"].lower()) for w in W); rnd = lambda x: round(x * 30) / 30

# ---------- 1. phrases ----------
P = []; cur = []
for i, w in enumerate(W):
    if cur:
        gap = w["s"] - cur[-1]["e"]; d = cur[-1]["e"] - cur[0]["s"]; stopm = cur[-1]["w"][-1:] in ".?!।" or cur[-1].get("cut"); new = clean(w["w"]).lower() in CONJ or re.match(r"(দেখেন|আপনি|look|you)$", clean(w["w"]), re.I)
        yr = re.compile(r"20\d\d|২০[০-৯][০-৯]"); verb = (ENDV.match(clean(cur[-1]["w"])) or (len(cur) > 1 and NEG.match(clean(cur[-1]["w"])) and ENDV.match(clean(cur[-2]["w"])))) and not re.match(r"^(না|নি|নাই)$", clean(w["w"])) and len(cur) > 2 and d > .75
        two = yr.search(show(cur)) and any(yr.search(q["w"]) for q in W[i:i + 2]) and d > .7
        if gap > .32 or stopm or verb or two or (d > 1.0 and new and len(cur) > 2) or d > 2.5 or len(cur) >= 7: P.append(cur); cur = []
    cur.append(w)
P.append(cur); i = 0
while i < len(P):  # nothing shorter than 0.8 s stands alone
    nx = P[i + 1][0]["s"] if i + 1 < len(P) else dur
    if nx - P[i][0]["s"] < .8 and len(P) > 1:
        if i and P[i][0]["s"] - P[i - 1][0]["s"] + nx - P[i][0]["s"] < 3.2: P[i - 1] += P.pop(i); continue
        if i + 1 < len(P): P[i + 1] = P[i] + P[i + 1]; P.pop(i); continue
    i += 1

style = a.style; import style_direct
if style == "auto":
    import palette; B_, S_, L_ = palette.sample(A["video"], 6); import numpy as np
    style, sw, sc_ = style_direct.choose_style({"brightness": L_, "colourfulness": float(B_[:, 1].mean())}, None, show(W), dur, sum(bool(rx.search(show(W))) for _, rx in PROPS)); print(f"style: {style} because of " + ", ".join(sw) + ". Scores: " + ", ".join(f"{k} {v:.2f}" for k, v in sorted(sc_.items(), key=lambda x: -x[1])) + "\n")
if style != "kinetic":  # these styles show whole sentences, so join pieces of one sentence back together
    if sum(w["w"][-1:] in ".?!।," for w in W) > len(W) / 16:  # the transcript has punctuation: follow it
        Q = [[]]
        for i, w in enumerate(W):
            Q[-1].append(w)
            if i + 1 < len(W) and (w["w"][-1:] in ".?!।," or W[i + 1]["s"] - w["e"] > .4): Q.append([])
        i = 0
        while i < len(Q):
            nx = Q[i + 1][0]["s"] if i + 1 < len(Q) else dur; d = nx - Q[i][0]["s"]; stop_ = Q[i][-1]["w"][-1:] in ".?!।"
            if d < 1.05 and len(Q) > 1:
                fwd = i + 1 < len(Q) and not stop_ and Q[i + 1][-1]["e"] - Q[i][0]["s"] < 3.4
                if fwd: Q[i] += Q.pop(i + 1); continue
                if i and Q[i][-1]["e"] - Q[i - 1][0]["s"] < 3.4: Q[i - 1] += Q.pop(i); i -= 1; continue
            if Q[i][-1]["e"] - Q[i][0]["s"] > 3.6 and len(Q[i]) > 5: Q[i:i + 1] = style_direct.chunk_even(Q[i], 2); continue
            i += 1
        P = Q
    i = 0
    while i < len(P) - 1:
        x, y = P[i], P[i + 1]
        if x[-1]["w"][-1:] not in ".?!।," and y[0]["s"] - x[-1]["e"] < .3 and y[-1]["e"] - x[0]["s"] < 3.3 and len(x) + len(y) <= 10: P[i] = x + P.pop(i + 1)
        else: i += 1

# ---------- 2. understand each phrase ----------
def concept(t): return [p for p, rx in PROPS if rx.search(t)]
def analyse(ws, pos=""):
    txt = show(ws); best = (-9, 0, 1)
    for n in (1, 2, 3):
        for i in range(len(ws) - n + 1):
            g = ws[i:i + n]; t = show(g); c = [clean(x["w"]) for x in g]; big = [bool(BIG.match(x)) for x in c]
            if n == 3 and not (big[0] and not big[-1]): continue
            if len(t) > 17 or g[-1]["s"] - g[0]["s"] > .9: continue
            s = sum(-.9 if is_stop(x) else min(1.2, len(x) / 6) for x in c) / n ** .55 + (1.7 if concept(t) else 0) + (3.6 if re.search(r"[0-9০-৯]", t) else 0) + (2.3 if SHOCK.search(t) else 0) - (3 if pos == "first" and g[0]["s"] > ws[0]["s"] + 1.0 else 0) + (.8 if pos == "last" and i + n >= len(ws) - 1 and not is_stop(c[-1]) else 0) + .25 * min(3, max(freq[re.sub(r'\W+', '', x.lower())] for x in c)) + (.8 if any(r.search(t) for r in COUNTRIES.values()) else 0) - (.8 if NEG.match(c[0]) and n == 1 and not SHOCK.search(t) else 0)
            s += (1.5 if any(big) and not big[-1] else -1.6 if big[-1] and n > 1 else 0)
            if n == 2 and any(is_stop(x) and not NEG.match(x) for x in c): s -= 1
            if s > best[0]: best = (s, i, n)
    score, i, n = best
    if i + n == len(ws) - 1 and NEG.match(clean(ws[i + n]["w"])) and len(show(ws[i:i + n + 1])) <= 17 and ws[i + n]["s"] - ws[i]["s"] < 1.2: n += 1  # never cut a "not" off its verb
    trim = lambda x, k: x[-k:] if len(x) > k else x
    lead = trim(ws[:i], 3); tail = ws[i + n:][:3]
    strip = lambda x: [] if all(is_stop(clean(w['w'])) or clean(w['w']).lower() in CONJ for w in x) and len(x) < 2 else x
    return dict(weak=score < .35, ws=ws, txt=txt, hero=ws[i:i + n], lead=lead, tail=tail, props=concept(show(ws[i:i + n])) or concept(txt) or (["calendar"] if re.search(r"20[2-9]\d|২০[২-৯][০-৯]", txt) else []), direct=bool(concept(show(ws[i:i + n]))), num=bool(re.search(r"[0-9০-৯]", show(ws[i:i + n]))), neg=any(NEG.match(clean(w["w"])) for w in ws), hneg=any(NEG.match(clean(w["w"])) for w in ws[i:i + n]), shock=bool(SHOCK.search(show(ws[i:i + n]))), cta=bool(CTA.search(txt)), q="?" in txt or bool(re.search(r"\b(কেন|কি|কীভাবে|why|how|what|do you)\b", txt, re.I)), country=next((k for k, r in COUNTRIES.items() if r.search(txt) and k != home), None))
F = [analyse(p, "first" if j == 0 else "last" if j == len(P) - 1 else "") for j, p in enumerate(P)]; st = [0.0] + [max(0, p[0]["s"] - .08) for p in P[1:]]
end = max(W[-1]["e"] + .35, 0); fade = (A.get("damage") or {}).get("fadesToBlackFrom") if not T else None
end = min(dur, end) if not fade else max(W[-1]["e"] + .1, fade); hold = end + (.7 if fade or dur - W[-1]["e"] < .5 else .2)
if style != "kinetic" and not fade: hold = min(hold, max(dur, W[-1]["e"] + .3))
bounds = st + [hold]
for k in range(1, len(bounds) - 1):  # sit scene changes on the camera's own cuts when one is close
    c = min(cuts, key=lambda c: abs(c - bounds[k]), default=None)
    if c is not None and abs(c - bounds[k]) < .16: bounds[k] = c
for k in range(N_ := len(F)):  # give every headline time to be read: hand it a little of the next phrase's quiet start
    if k == N_ - 1 or style != "kinetic": break
    h = F[k]["hero"][-1]["s"]; nx = F[k + 1]["hero"][0]["s"] - .06; want = h + .66
    if bounds[k + 1] < want: bounds[k + 1] = max(bounds[k + 1], min(want, nx, bounds[k + 2] - .95, bounds[k + 1] + .55))
if style != "kinetic":  # fast speech: let the last word breathe a moment over the next phrase's first one
    for k in range(len(F) - 1): bounds[k + 1] = max(bounds[k + 1], min(F[k]["ws"][-1]["s"] + .3, F[k + 1]["ws"][0]["s"] + .1))
bounds = [rnd(b) for b in bounds]

# ---------- 3. scenes ----------
photos = [os.path.relpath(os.path.join(a.photos, f), base) for f in sorted(os.listdir(a.photos)) if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp", ".mp4", ".mov"))] if a.photos else []
land = A["width"] * OH > A["height"] * OW * 1.25; used = Counter(); S = []; log_ = []; gr = 0; tk = 0; sp = {"letters": -9, "slam": -9, "wipe": -9, "head": 0}; ent = ["pop", "slide", "rise", "drop", "spin"]; ei = 0; N = len(F)
subj = lambda t: next((s for s in A.get("subjects", []) if s["from"] <= t < s["to"] and "cx" in s), None) if not T else next((s for s in A.get("subjects", []) if "cx" in s), None)
def part(ws): return {"words": [[clean(w["w"]), round(max(0, w["s"] - .02), 2)] for w in ws]} if ws else None
def pickp(c, txt=""):
    y = re.search(r"2026|2027|২০২৬|২০২৭", txt)
    if y: return "calendar" + y[0].translate(str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789"))
    for p in c + [q for p in c for q in SWAP.get(p, [])]:
        if used[p] == 0: used[p] += 1; return p
    return None
def cap(f, y, k, light=False, depth=False, cta=False):
    c = {"at": round(max(bounds[k], f["ws"][0]["s"] - .02), 2), "y": y}
    if f["lead"]: c["lead"] = part(f["lead"])
    h = part(f["hero"]); L = len(show(f["hero"])); anim = "rise"
    room = bounds[k + 1] - f["hero"][0]["s"]; year = re.search(r"(19|20)\d\d|(১৯|২০)[০-৯][০-৯]", show(f["hero"]))
    if f["num"] and not year and room > 1.0: anim = "count"; room < 1.5 and h.update(dur=round(room - .65, 2))
    elif f["shock"] and k - sp["slam"] >= 4: anim = "slam"; sp["slam"] = k
    elif 7 <= L <= 13 and len(f["hero"]) == 1 and k - sp["letters"] >= 4: anim = "letters"; sp["letters"] = k
    elif k - sp["wipe"] >= 6 and k > 1: anim = "wipe"; sp["wipe"] = k
    h["anim"] = anim
    if anim == "letters": h["step"] = round(min(.095, .55 / max(4, L)), 3)
    c["hero"] = h
    if f["tail"]: c["tail"] = part(f["tail"])
    if f["hneg"] or (f["shock"] and f["neg"]): c["tone"] = "alert"
    if depth: c["depth"] = True
    return c
def talk(f, k, why):
    global gr, tk
    s0, s1 = bounds[k], bounds[k + 1]; sb = subj((s0 + s1) / 2) or {}; ht = sb.get("headTop", .3); sc = {"type": "talk", "start": s0, "end": s1}; can = "headTop" in sb and (ht > .2 or land); top = can and (k == 0 or sp["head"] % 2 == 0); sp["head"] += 1
    hold_text = s1 - f["hero"][-1]["s"] < .35
    if k and (f["weak"] or (hold_text and not f["shock"] and k - sp.get("quiet", -9) > 4)) and k < N - 1: sp["quiet"] = k; why += "; no text, a breath before the next headline"
    else:
        sc["captions"] = [cap(f, "head" if top else .75, k, depth=top)]
        if k == 0 and f["num"] and len(show(f["hero"])) <= 5: sc["captions"][0]["size"] = "xl"
        if f["shock"]: sc["punch"] = [round(f["hero"][0]["s"] + .1, 2)]
    if top and ht <= .2 and "captions" in sc: sc["_fit"] = .82
    sc["zoom"] = [1, 1.06] if top else ([1.1, 1.0] if k % 3 == 2 else [1, 1.1]); sc["focus"] = [.5, .34]; S.append(sc); log_.append((sc, why)); gr = 0; tk += 1
def negpill(f, sc, y=.79):
    n = next((w for w in f["ws"] if NEG.match(clean(w["w"])) and w not in f["hero"]), None)
    if n and n is f["ws"][-1] and f["ws"][-2] not in f["hero"]:  # a badge must carry the whole negative ("won't come"), never a lone "not"
        i = f["ws"].index(n); g = f["ws"][max(0, i - 1):i + 1] if n is f["ws"][-1] and i and f["ws"][i - 1] not in f["hero"] else [n]; sc["elements"] = [{"type": "pill", "at": round(g[0]["s"], 2), "text": show(g), "tone": "red", "x": .5, "y": y, "fontSize": 78}]; c = sc["captions"][0]
        if c.get("tail"): c["tail"]["words"] = [w for w in c["tail"]["words"] if w[0] not in show(g).split()] or None; c["tail"] or c.pop("tail"); c.get("tail") and (c["tail"]["words"] or c.pop("tail"))
        return True
if style != "kinetic": S, log_ = style_direct.plan(style, F, bounds, dict(analyse=analyse, show=show, clean=clean, is_stop=is_stop, CONJ=CONJ, NEG=NEG, pickp=lambda c, t="": next((p for p in c if used[p] == 0 and not used.update([p])), None)))
a.accent = a.accent or ("auto" if style == "kinetic" else "signature")
k = 0
while k < N and style == "kinetic":
    f = F[k]; s0, s1 = bounds[k], bounds[k + 1]; d = s1 - s0; last = k == N - 1
    if k == 0: talk(f, k, "hook: the speaker first, biggest word behind the head"); k += 1; continue
    if last and not (f["cta"] and photos): talk(f, k, "close on the speaker" + (", freeze the last frame" if fade else "")); k += 1; continue
    seen = sum(x["end"] - x["start"] for x in S if x["type"] == "talk"); force = gr >= 2 or (gr >= 1 and seen < .44 * s0 and not re.search(r"20[2-9]\d|২০[২-৯][০-৯]", f["txt"]))
    if f["cta"] and photos and not force: sc = {"type": "cta", "start": s0, "end": s1, "post": {"name": a.topic.title()[:22] or "Your Page", "image": photos[-1]}, "captions": [cap(f, .72, k)]}; S.append(sc); log_.append((sc, "call to action")); gr += 1; k += 1; continue
    if f["country"] and home and d > 1.3 and not force: sc = {"type": "map", "start": s0, "end": s1, "from": home, "to": f["country"], "captions": [cap(f, .72, k)]}; S.append(sc); log_.append((sc, f"a place: {f['country']}")); gr += 1; k += 1; continue
    if f["props"] and not force and not f["weak"] and d > .95:
        # neighbouring short phrases with their own ideas become one list scene
        run_ = [k]
        while len(run_) < 3 and run_[-1] + 1 < N - 1 and F[run_[-1] + 1]["direct"] and set(F[run_[-1] + 1]["props"]) - set(sum((F[r]["props"] for r in run_), [])) and bounds[run_[-1] + 2] - bounds[run_[-1] + 1] < 1.9 and d < 1.9 and bounds[run_[-1] + 2] - s0 < 4.3: run_.append(run_[-1] + 1)
        if len(run_) >= 2:
            its = []
            for r in run_:
                p = pickp(F[r]["props"], show(F[r]["hero"]))
                if p: g = [w for w in F[r]["hero"] if not NEG.match(clean(w["w"]))][:2] or F[r]["hero"]; its.append({"src": "prop:" + p, "at": round(max(bounds[r] + .05, g[0]["s"] - .1), 2), "label": {"text": show(g), "words": part(g)["words"], "anim": "letters" if len(g) == 1 and len(show(g)) < 9 else "rise"}})
            if len(its) >= 2:
                e = bounds[run_[-1] + 1]; sc = {"type": "props", "start": s0, "end": e, "items": its}; lead = next((F[r]["lead"] for r in run_ if F[r]["lead"]), None)
                if lead and not all(is_stop(clean(w['w'])) or clean(w['w']).lower() in CONJ for w in lead[-2:]): sc["captions"] = [{"at": round(lead[0]["s"], 2), "y": .15, "hero": part(lead[-2:])}]
                S.append(sc); log_.append((sc, "a list: one object per idea")); gr += 1; k = run_[-1] + 1; continue
            for x in its: used[x["src"][5:]] -= 1
        p = pickp(f["props"], f["txt"])
        if p:
            en = ent[ei % len(ent)]; ei += 1; it = {"src": "prop:" + p, "at": round(s0 + .08, 2), "size": .72, "y": .53, "enter": en}; sc = {"type": "props", "start": s0, "end": s1, "items": [it], "captions": [cap(f, .17, k)]}
            if ei % 2 == 0: sc["band"] = False
            if f["neg"] and d > 1.2:
                n = next(w for w in f["ws"] if NEG.match(clean(w["w"]))); 
                if n["s"] - s0 > .7: it.update(out=round(min(n["s"] + .3, s1 - .35), 2), exit="dust")
                negpill(f, sc)
            S.append(sc); log_.append((sc, f"'{show(f['hero'])}' reads as {p}" + (", turns to dust on the negative" if it.get("exit") else ""))); gr += 1; k += 1; continue
    if photos and not force and (k % 3 == 1) and d > 1.2: ph = photos[used["photo"] % len(photos)]; used["photo"] += 1; sc = {"type": "photo", "start": s0, "end": s1, "src": ph, "fx": "rain" if f["neg"] else "dust", "captions": [cap(f, .16, k)]}; S.append(sc); log_.append((sc, "b-roll photo: check it fits the words")); gr += 1; k += 1; continue
    if S[-1]["type"] == "talk" and len(S) > 1 and S[-2]["type"] == "talk" and d > .95 and not force and not f["weak"]: sc = {"type": "plain", "start": s0, "end": s1, "captions": [cap(f, .47, k)]}; S.append(sc); log_.append((sc, "text only: breaks up a run of speaker shots")); gr += 1; k += 1; continue
    talk(f, k, "back to the speaker"); k += 1

# ---------- 4. transitions ----------
lt = 0; ls = 0
for i, s in enumerate(S[:-1] if style == "kinetic" else []):
    n = S[i + 1]; g = lambda x: x["type"] != "talk"; ls += 1
    if n["type"] == "cta" or (g(n) and ls >= 6 and i > 2): t = "slide"; ls = 0
    elif not g(s) and not g(n): t = "cut" if any(abs(c - s["end"]) < .05 for c in cuts) else "zoom"
    elif g(s) and g(n): t = "zoom" if i % 2 else "orb"
    elif g(n): t = "orb"
    else: t = "leak"
    if n["end"] - n["start"] < 1.1 and t == "orb": t = "leak"
    late = max([w[1] for c in s.get("captions", []) for w in (c["hero"]["words"])] + [w[1] for x in s.get("items", []) if x.get("label") for w in x["label"]["words"]] + [0])
    if t == "orb" and s["end"] - late < .62: t = "leak"  # the orb covers the last 0.3 s, the leak only 0.14 s
    s["transition"] = t
    if t == "leak": lt += 1; lt % 3 == 0 and s.update(tint="alt")
    for x, y in (A.get("damage") or {}).get("flicker", []) if not T else []:
        if x - .3 < s["end"] < y + .3 and s["type"] == "talk": s.update(transition="leak", freezeAt=round(x - .06, 2)); e = rnd(min(y, x + .16)); n["start"] = s["end"] = e
if fade: S[-1]["freezeAt"] = round(fade - .06, 2)

# ---------- 5. framing ----------
C = []; vid = (T or {}).get("clips") or [[0, min(dur, end)]]
if T: crop = {"cx": (subj(0) or {}).get("cx", .5)}; clips = vid
else:
    E = sorted({0.0, rnd(min(dur, end)), *[rnd(s["start"]) for s in S if s["start"] < end], *[rnd(c) for c in cuts if c < end]}); clips = []; crop = None
    for x, y in zip(E, E[1:]):
        if y - x < .034: continue
        sc = next((s for s in S if s["start"] - .01 <= x < s["end"]), S[-1]); sb = subj((x + y) / 2) or {}; c = {"in": round(x, 4), "out": round(y, 4), "cx": sb.get("cx", .5)}
        if sc.get("_fit"): c.update(fit=sc["_fit"], headTop=min([q["headTop"] for q in A.get("subjects", []) if q["from"] < y and q["to"] > x and "headTop" in q] or [.05]))
        if clips and {q: v for q, v in clips[-1].items() if q not in ("in", "out")} == {q: v for q, v in c.items() if q not in ("in", "out")}: clips[-1]["out"] = c["out"]
        else: clips.append(c)
for s in S: s.pop("_fit", None)
turn = next((f["ws"][0]["s"] for f in F if f["ws"][0]["s"] > dur * .42 and TURN.search(f["txt"])), dur * .55)
theme = {"accent": a.accent}; a.mode and theme.update(mode=a.mode)
if a.accent == "auto":
    import palette; r = palette.choose(A["video"], show(W), a.topic, None, a.logo); theme = {"accent": r["accent"], "mode": a.mode or r["mode"], "why": r["why"]}; print(f"colour: {r['accent']} because it " + ", ".join(r["why"]) + (". Runners-up: " + ", ".join(x["accent"] for x in r["ranked"][1:3]) if r["ranked"] else "") + "\n")
Z = {"source": os.path.relpath(A["video"], base), **({"style": style} if style != "kinetic" else {}), "clips": clips, "size": [OW, OH], "theme": theme, "music": {"file": a.music, "switchAt": round(turn, 1)} if a.music != "none" else "none", "scenes": S}
if crop: Z["crop"] = crop
json.dump(Z, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for s, w in log_: h = (s.get("captions") or [{}])[0].get("hero") or s.get("title") or s.get("box") or s.get("big") or s.get("name") or s.get("top") or s; print(f"{s['start']:6.2f}-{s['end']:5.2f} {s['type']:<9} {(' '.join(x[0] for x in h.get('words', [])) or '-')[:22]:<22} {h.get('anim',''):<8} -> {s.get('transition','end'):<6} {w}")
g = sum(s["end"] - s["start"] for s in S if s["type"] == "talk") / S[-1]["end"]; print(f"\n{a.out}: {len(S)} scenes, speaker on screen {g:.0%}, music turns at {turn:.1f}s\nNow run review.py, then read every headline aloud and fix spelling.")
