"""The director's playbook for the style packs (neon, glow, canvas, studio, aqua). Used by direct.py --style.
It keeps nearly every spoken word on screen, as these styles do, and rotates each style's own graphics so that
no two neighbouring shots use the same idea."""
import re
from lexicon import is_stop, NUM
from collections import Counter

SERIOUS = re.compile(r"\b(die|dying|death|afraid|god|faith|grief|pray\w*|regret|forgive\w*|struggle\w*|cancer|funeral)\b|মৃত্যু|আল্লাহ", re.I)
# the glowing styles only draw a picture when the sentence says the word for it
GLOW = [("moonrise", r"\b(nights?|sleep\w*|asleep|moon|dreams?|midnight)\b|রাত|ঘুম", {"y": .56}), ("dial", r"\b(minutes?|hours?|clock|o'clock|waiting)\b|মিনিট|ঘণ্টা", {"y": .57, "w": .66}), ("trend", r"\b(grow\w*|increas\w*|improv\w*|progress)\b|বাড়", {"y": .58}),
        ("maze", r"\b(confus\w*|stuck|figure out|complicated|find (a|the|your) way)\b|বিভ্রান্ত", {"solved": True, "y": .60}), ("doorway", r"\b(opportunit\w*|doors?|way out|go through|new beginning|fresh start)\b|সুযোগ|দরজা", {"y": .57}), ("crowd", r"\b(people|everyone|everybody|society)\b|মানুষ|সবাই", {"share": 1, "y": .60}), ("pulse", r"\b(heart\w*|alive|die|dying)\b|হৃদয়|হার্ট", {"y": .56})]
TURN = r"\b(solution|solved?|answer|fix(ed)?|instead|finally|that's why|flip)\b|সমাধান|অবশেষে"

def choose_style(foot, mode, text, seconds, has_props):
    """a fair default when nobody asked for a style: footage first, then the subject"""
    t = text.lower(); s = {"neon": 0., "glow": 0., "canvas": 0., "studio": 0., "aqua": 0., "verdant": 0., "ember": 0., "kinetic": .15}; why = {k: [] for k in s}
    def add(k, v, w): s[k] += v; why[k].append(w)
    L = foot.get("brightness", .5); C = foot.get("colourfulness", .05)
    if L < .33: add("neon", .7, "dark room"); add("studio", .45, "dark room")
    if L > .62: add("glow", .5, "bright daylight footage"); add("kinetic", .2, "bright footage")
    if C > .075: add("glow", .35, "colourful location")
    if re.search(r"\b(food|cafe|restaurant|travel|city|event|festival|shop|visit|tour|fashion|street)\b|খাবার|ভ্রমণ|দোকান", t): add("glow", .5, "a place or an outing")
    if re.search(r"\b(ai|software|app|creator|content|edit\w*|brand|growth|algorithm|followers|crypto|code|coding|startup)\b", t): add("neon", .5, "online or tech topic")
    if re.search(r"\b(tips?|steps?|\w+ ways|tools?|shortcut\w*|features?|tutorial|how to|(two|three|four|five|six|seven|ten|[2-9]|10) (websites|apps|tips|tools|things you|steps|ways|mistakes|rules|reasons))\b", t) or (re.search(r"\bfirst\b", t) and re.search(r"\bsecond\b", t)): add("canvas", .65, "a list of tips or features"); add("studio", .25, "points to count through")
    if re.search(r"\b(advice|lesson|mindset|learn|mistake\w*|discipline|success|career|business|invest\w*)\b|শেখ|ব্যবসা", t): add("studio", .5, "advice or a lesson")
    if re.search(r"\b(universit\w*|colleges?|degrees?|diplomas?|courses?|students?|stud(y|ying)|scholarships?|visas?|admissions?|exams?|clinics?|healthcare|patients?|recruit\w*)\b|বিশ্ববিদ্যালয়|ভর্তি", t): add("aqua", .7, "a course, a school or a professional service")
    if len(re.findall(r"[^\W\d_a-zA-Z\u00c0-\u024f]", text)) > len(text) * .3: add("kinetic", .5, "its lettering is drawn for this script")
    if re.search(SERIOUS, t): add("studio", .6, "a serious personal story, so the calmest style")
    if re.search(r"\b(health\w*|organic|natural|herbal|garden|trees?|skin ?care|vitamins?|digesti\w*|nutrition)\b|স্বাস্থ্য|প্রাকৃতিক|ভেষজ", t): add("verdant", .75, "health, nature or a natural product")
    if re.search(r"\b(problems?|struggl\w*|enemy|afraid|fear|pain)\b|সমস্যা|কষ্ট", t) and re.search(TURN + r"|\b(change|better)\b", t): add("ember", 1. if re.search(TURN, t, re.I) else .75, "a problem that turns into an answer")
    if has_props > 3: add("canvas", .2, "many objects to show")
    k = max(s, key=s.get); return k, why[k] or ["no strong signal"], s

def plan(style, F, bounds, H):
    """H: helpers from direct.py: analyse, show, clean, pickp, is_stop, NEG"""
    an, show, clean = H["analyse"], H["show"], H["clean"]; N = len(F); S = []; log = []; used = Counter(box_at=-9); r2 = lambda x: round(max(0, x), 2)
    W = lambda ws, off=.02: {"words": [[clean(w["w"]) + ("?" if w["w"].endswith("?") else ""), r2(w["s"] - off)] for w in ws]}
    def chunks(ws):
        if len(ws) <= 5 or ws[-1]["s"] - ws[0]["s"] < 1.1: return [ws]
        c = [i for i in range(2, len(ws) - 1)]; mid = (ws[0]["s"] + ws[-1]["s"]) / 2
        i = max(c, key=lambda i: (ws[i]["s"] - ws[i - 1]["e"]) * 3 + (.35 if ws[i - 1]["w"][-1:] in ",.?!।" else 0) + (.5 if clean(ws[i]["w"]).lower() in H["CONJ"] else 0) - abs(ws[i]["s"] - mid) * .45 - (.25 if H["is_stop"](clean(ws[i - 1]["w"])) else 0) - 2 * any(all(H["is_stop"](clean(w["w"])) for w in x) for x in (ws[:i], ws[i:]))); return chunks(ws[:i]) + chunks(ws[i:])
    def caps(f, end, **k):
        o = []; C = chunks(f["ws"])
        for j, ws in enumerate(C):
            a = an(ws)
            weak = lambda w: H["is_stop"](clean(w["w"])) or bool(H["NEG"].match(clean(w["w"])))
            if all(weak(w) for w in a["hero"]) and len(ws) > 1:
                good = [w for w in ws if not weak(w)]; a = {**a, "hero": [max(good, key=lambda w: len(clean(w["w"])))] if good else ws[-2:] if len(show(ws[-2:])) < 12 else ws[-1:]}
            i = ws.index(a["hero"][0]); n = len(a["hero"])
            if i + n < len(ws) and (clean(ws[i + n]["w"]).lower() in NUM or re.fullmatch(r"[0-9০-৯]+", clean(ws[i + n]["w"]))) and n < 3: n += 1; a = {**a, "hero": ws[i:i + n]}  # "day two" stays together
            c = {"at": r2(ws[0]["s"] - .02), **k, "_a": a}
            if ws[:i]: c["lead"] = W(ws[:i])
            c["hero"] = W(a["hero"])
            if ws[i + n:]: c["tail"] = W(ws[i + n:])
            if j + 1 < len(C): c["out"] = r2(C[j + 1][0]["s"] - .05)
            o.append(c)
        return o
    def talk(k, C=(), E=(), **x):
        z = [[1.0, 1.08], [1.18, 1.1], [1.04, 1.13], [1.22, 1.28]][sum(s["type"] == "talk" for s in S) % 4]
        for c in C: c.pop("_a", None)
        s = {"type": "talk", "start": bounds[k], "end": bounds[k + 1], "captions": list(C), "elements": list(E), "zoom": z, "focus": [.5, .36], **x}; S.append(s); return s
    def scene(k, type_, **x): s = {"type": type_, "start": bounds[k], "end": bounds[k + 1], **x}; S.append(s); return s
    prop = lambda f: (lambda p: "prop:" + p if p else None)(H["pickp"](f["props"], f["txt"])) if f["props"] else None
    pool = []; serious = bool(SERIOUS.search(" ".join(f["txt"] for f in F)))
    for f in F:
        for p in f["props"]:
            if p not in pool: pool.append(p)
    def broken(f):  # a long line on the orbit disc breaks in two
        w = W(f["ws"])["words"]
        if len(f["txt"]) > 14 and len(w) > 2: h = sum(len(x) for x, _ in w) / 2; i = min(range(1, len(w)), key=lambda i: abs(sum(len(x) for x, _ in w[:i]) - h) + (4 if H["is_stop"](w[i - 1][0]) else 0)); w = w[:i] + [["\n", 0]] + w[i:]
        return {"words": w}
    words = lambda f: W(f["ws"]); cyc = 0; full = 0  # full = full-screen scenes since the last speaker shot
    for k, f in enumerate(F):
        a, b = bounds[k], bounds[k + 1]; d = b - a; last = k == N - 1; n = len(f["ws"]); ch = len(f["txt"]); room = full == 0 and k > 0 and not last; why = ""
        if style == "neon":
            C = caps(f, b); num = re.sub(r"[^0-9০-৯.,%$€£]", "", show(f["hero"])) if f["num"] else ""
            if k == 0:
                p = prop(f)
                if p and d > 1.6 and len(C) > 1: talk(k, C[1:], [{"type": "cards", "at": r2(a + .12), "out": C[0].get("out"), "items": [{"src": p}] * 3}]); why = "hook: three cards slide in under the speaker"
                else: talk(k, C, [{"type": "arcs", "at": r2(a + .2)}]); why = "hook on the speaker"
            elif num and 0 < len(num) <= 5:
                rest = [w for w in f["ws"] if w not in f["hero"]]; i = f["ws"].index(f["hero"][0]); after = f["ws"][i + len(f["hero"]):]; C = caps({"ws": after}, b) if len(after) > 1 else ([{"at": r2(rest[0]["s"]), "hero": W(rest[-3:])}] if rest else []); talk(k, C, [{"type": "giant", "at": r2(f["hero"][0]["s"] - .05), "text": num, "depth": True}]); why = f"the number {num} stands behind the head"
            elif room and n <= 5 and d < 2.6 and used["orbit"] < 3: scene(k, "orbit", **broken(f), closeAt=r2(min(f["ws"][-1]["s"] + .15, b - .6))); why = "a short line gets the orbit"; used["orbit"] += 1
            elif room and len(pool) >= 4 and not used["wall"] and k > N * .4 and d > 1.4: scene(k, "wall", items=[{"src": "prop:" + p} for p in pool[:6 if len(pool) >= 6 else 4]], captions=[]); used["wall"] += 1; why = "everything mentioned so far, as posters"
            elif room and f["props"] and used["orbit_p"] < 2: p = prop(f); p and scene(k, "orbit", src=p, **broken(f), y=.46, closeAt=r2(a + .55)); used["orbit_p"] += 1; why = f"object: {p}"; p or talk(k, C)
            else:
                m = ["bar", "cap", "scatter", "cap", "box"][cyc % 5]; cyc += 1
                if m == "bar" and ch <= 30: talk(k, [], [{"type": "glassbar", "at": r2(max(a + .05, f["ws"][0]["s"] - .2)), **words(f)}, {"type": "arcs", "at": r2(a + .2)}]); why = "typed into the glass bar"
                elif m == "scatter" and 4 <= n <= 9: g = chunk_even(f["ws"], 4 if n >= 7 else 3 if n > 4 else 2); talk(k, [], [{"type": "scatter", "items": [{"text": show(x), "at": r2(x[0]["s"] - .02), **({"size": 104} if x is g[-1] and len(show(x)) < 12 else {})} for x in g]}]); why = "words light up around the speaker"
                elif (m == "box" or ch > 44) and k - used["box_at"] > 2: used["box_at"] = k; talk(k, [], [{"type": "glassbox", "at": r2(max(a + .05, f["ws"][0]["s"] - .2)), **words(f)}]); why = "typed into the glass note"
                else: talk(k, C); why = "caption"
        elif style == "glow":
            C = caps(f, b); fr = ["box", "rules", "script", "corners", "box", "bold"]; E = []; dep = False
            for c in C:
                A = c["_a"]; L = len(show(A["hero"])); m = fr[cyc % len(fr)]; cyc += 1
                top = (k == 0 and c is C[0]) or (A["num"] and L <= 6)
                if top and c.get("tail"):  # nothing may hide behind the hair: the last words become the big ones
                    t = c["tail"]["words"]
                    if len(t) <= 2 and len(" ".join(w for w, _ in t)) <= 12 and not A["num"]: c["lead"] = {"words": c.get("lead", {"words": []})["words"] + c["hero"]["words"]}; c["hero"] = {"words": t}; L = 8
                    else: E.append({"_after": c["tail"]})
                    c.pop("tail")
                if top: c.update(depth=True, y="head"); c["hero"].update(font="tall", size=520 if L <= 4 else 300); c.get("lead") and c["lead"].update(font="sans", size=92); dep = True
                elif m == "script" and c.get("lead") and len(c["lead"]["words"]) == 1 and L < 15 and not c.get("tail"): c["inline"] = True; c["lead"].update(font="script", size=150); c["hero"]["font"] = "bold"
                elif m in ("script", "bold"): c["hero"]["font"] = "bold"
                else: c["frame"] = m
                if m == "rules" and L > 12: c["frame"] = "box"
            for x in [e for e in E if "_after" in e]:
                E.remove(x); w = x["_after"]["words"]; C.append({"at": w[0][1], "hero": {"words": w[-3:], "font": "bold"}, **({"lead": {"words": w[:-3]}} if w[:-3] else {}), **({"out": next((c["at"] - .05 for c in C if c["at"] > w[-1][1]), None)} if any(c["at"] > w[-1][1] for c in C) else {})})
            if f["props"] and not dep:
                p = prop(f)
                if p: E.append({"type": "popup", "at": r2(f["hero"][0]["s"] - .1), "src": p, "bare": True, "depth": True, "y": .15, "w": .5}); why = f"{p} drops in behind the head"
            s = talk(k, C, E); s["zoom"] = [[1, 1.05], [1.22, 1.3], [1.04, 1.1], [1.26, 1.18]][k % 4] if not (dep or E) else [1, 1.05]; s["transition"] = ["flare", "cut", "whip", "cut"][k % 4]; why = why or "footage first, words on the chest"
        elif style == "canvas":
            C = caps(f, b); m = None
            if room and d > 1.3:
                p = prop(f) if f["props"] else None
                if p:
                    hw = f["hero"]; o = [w for w in f["ws"] if w not in hw]; st = [{"at": r2(a + .1), "title": show(hw).capitalize(), "titleAt": r2(hw[0]["s"] - .02), "src": p}]
                    if len(o) >= 2 and f["ws"][-1]["s"] - a > 1.5: i = f["ws"].index(hw[-1]) + 1; t2 = f["ws"][i:][:4]; t2 and b - t2[0]["s"] > .8 and st.append({"at": r2(max(a + .7, t2[0]["s"] - .1)), "lines": [[show(x).capitalize(), r2(x[0]["s"] - .02)] for x in chunk_even(t2, 2)], "cube": True})
                    scene(k, "world", bg="white" if used["world"] % 2 else None, stops=st); S[-1]["bg"] or S[-1].pop("bg"); used["world"] += 1; m = f"the canvas travels to {p}"
                elif not used["wave"] or k - used["wave_at"] > 5: scene(k, "wave", **W(f["hero"])); used["wave"] += 1; used["wave_at"] = k; m = "the voice itself as a clip"
                elif d > 1.6 and n >= 3: g = chunk_even(f["ws"], 3 if n > 4 else 2); scene(k, "world", bg="white" if used["world"] % 2 else None, stops=[{"at": r2(a + .1), "lines": [[show(x).capitalize(), r2(x[0]["s"] - .02)] for x in g], "cube": True}]); S[-1]["bg"] or S[-1].pop("bg"); used["world"] += 1; m = "words on the canvas"
            if m: why = m
            else:
                E = []; p = prop(f) if f["props"] else None
                if len(C) > 1 and used["bars"] < 2 and k and all(len(show(c["_a"]["ws"])) < 22 for c in C): E = [{"type": "bars", "at": r2(a + .1), "numbers": False, "items": [[show(c["_a"]["ws"]).capitalize(), c["at"]] for c in C]}]; C = []; used["bars"] += 1; why = "list bars"
                elif p: E = [{"type": "popup", "at": r2(f["hero"][0]["s"] - .05), "src": p, "depth": True, "y": .17, "w": .36}]; why = f"{p} flies up in a tile"
                talk(k, C, E); why = why or "caption"
        elif style == "aqua":
            C = caps(f, b); num = re.sub(r"[^0-9.,]", "", show(f["hero"])).strip(".,") if f["num"] else ""; hw = f["hero"]; i = f["ws"].index(hw[0]); pre, post = f["ws"][:i][-4:], f["ws"][i + len(hw):][:3]; hl = show(hw); scr = room and d > 1.3 and len(hl) <= 16
            hwords = W(hw); lead = {"lead": W(pre)} if pre else {}; tr = ["over", "dots", "mosaic"][used["cut"] % 3]
            if scr and re.fullmatch(r"\d{1,6}", num) and num not in ("19", "20") and not re.fullmatch(r"(19|20)\d\d", num) and b - hw[0]["s"] > .9:
                rest = [w for w in hw if not re.search(r"\d", w["w"])] + post; scene(k, "clean", mode="big", **lead, big={"count": [0, int(num)], "at": r2(hw[0]["s"] - .05), "dur": round(min(.7, b - hw[0]["s"] - .5), 2)}, size=236); p = prop(f); p and S[-1].update(obj=p, objAt=r2(a + .15)); why = f"the number {num} counts up"
                if rest: S[-1]["sub"] = W(rest[:3])
            elif scr and 4 <= n <= 7 and ch <= 34 and used["scenic"] < 2 and k - used["scenic_at"] > 4 and k > 1:
                g = chunk_even(f["ws"], 2); view = ["garden", "window"][used["scenic"] % 2]; used["scenic"] += 1; used["scenic_at"] = k; scene(k, "scenic", view=view, top=W(g[0])); p = prop(f); p and S[-1].update(obj=p, objAt=r2(a + .2), objSize=.44)
                if len(g) > 1: S[-1]["bottom"] = W(g[1])
                why = f"the line stands in the {view}"
            elif scr and (f["props"] or used["clean"] < N / 4):
                p = prop(f); m = ["box", "card", "big"][used["clean"] % 3] if p else ["box", "big"][used["clean"] % 2]; used["clean"] += 1; why = f"white scene, {m}" + (f", object {p}" if p else "")
                if m == "box": scene(k, "clean", mode="box", **lead, box={**hwords, "hold": hw[0]["s"] - a > .6}); post and S[-1].update(tail=W(post)); p and S[-1].update(obj=p, objAt=r2(hw[0]["s"] + .25))
                elif m == "card" and not post: scene(k, "clean", mode="card", **lead, name=hwords, src=p, cardAt=r2(a + .15))
                else: scene(k, "clean", mode="big", **lead, big=hwords); post and S[-1].update(sub=W(post)); p and S[-1].update(obj=p, objAt=r2(a + .15))
            else:
                E = []
                if len(f["props"]) > 1 and d > 1.6: E = [{"type": "minicards", "at": r2(hw[0]["s"] - .1), "items": [{"src": "prop:" + q, "text": q.capitalize(), "at": r2(hw[0]["s"] - .1 + j * .3)} for j, q in enumerate(f["props"][:3])]}] if all(re.search(r"\b" + q, f["txt"], re.I) for q in f["props"][:3]) else []
                if E: C = []; why = "a picture card for each thing named"
                elif k == 0 or (used["talk"] % 3 == 2 and len(hl) <= 12): E = [{"type": "focus", "at": r2(hw[0]["s"] - .1)}] + ([{"type": "behind", "at": r2(hw[0]["s"] - .03), "words": hwords["words"], "depth": True}] if k and len(hl) <= 12 else []); why = "camera brackets lock on to the speaker"
                used["talk"] += 1; talk(k, C, E); why = why or "caption"
            if not last: S[-1]["transition"] = tr if S[-1]["type"] != "talk" or used["cut"] % 2 else "over"; used["cut"] += 1
        elif style in ("verdant", "ember"):
            C = caps(f, b); num = re.sub(r"[^0-9.,]", "", show(f["hero"])).strip(".,") if f["num"] else ""; no = any(H["NEG"].match(clean(w["w"])) or re.search("n['\u2019]t$", clean(w["w"])) for w in f["ws"]); p = None if no else prop(f); g = None if no else next((x for x in GLOW if re.search(x[1], f["txt"], re.I) and used["g_" + x[0]] < 1), None); t0 = r2(a + .12)
            if style == "ember" and k > N * .35 and re.search(TURN, f["txt"], re.I): used["solved"] = 1
            tone = {"tone": "solve"} if used["solved"] else {}; E = []; scr = room and d > 1.2 and (len(C) == 1 or d > 2.2)
            if scr and re.fullmatch(r"\d{1,6}", num) and not re.fullmatch(r"(19|20)\d\d", num): hw = f["hero"]; i = f["ws"].index(hw[0]); pre, post = show(f["ws"][:i][-4:]), show([w for w in hw if not re.search(r"\d", w["w"])] + f["ws"][i + len(hw):][:3]); E = [{"type": "stat", "count": [0, int(num)], "at": r2(hw[0]["s"] - .05), "dur": round(min(.7, max(.3, b - hw[0]["s"] - .5)), 2), "y": .5, **({"lead": pre} if pre else {}), **({"tail": post} if post else {})}]; C = []; why = f"the number {num} counts up"
            elif scr and p and used["pack_" + p] < 1: used["pack_" + p] += 1; E = [{"type": "pack", "src": p, "at": t0, "w": .56, "y": .54}]; why = f"object on a glowing ring: {p}"
            elif scr and g and not (serious and g[0] in ("crowd", "trend")): used["g_" + g[0]] += 1; E = [{"type": g[0], "at": t0, **g[2]}]; why = f"picture for the words: {g[0]}"
            if E:
                for c in C: c["y"] = .15
                bg = {"bg": "paper"} if style == "verdant" and used["stage"] % 2 and E[0]["type"] in ("pack", "dial", "stat") else {}; used["stage"] += 1; scene(k, "stage", captions=C, elements=E, **bg, **tone)
            else:
                if style == "ember" and used["talk"] % 3 == 1 and C: C[-1]["box"] = True
                used["talk"] += 1; talk(k, C, **tone); why = "caption on the speaker"
            if not last: S[-1]["transition"] = {"verdant": ("bloom", "sweep", "bloom"), "ember": ("ignite", "sweep", "dive")}[style][used["cut"] % 3]; used["cut"] += 1
        else:  # studio
            C = caps(f, b); num = re.sub(r"[^0-9০-৯.,%$€£]", "", show(f["hero"])) if f["num"] else ""
            if room and d > 1.4 and (f["props"] or num or used["studio"] < N / 4):
                hw = f["hero"] if not num else ([w for w in f["ws"] if w not in f["hero"] and not H["is_stop"](clean(w["w"]))] or f["hero"])[:1]; i = f["ws"].index(hw[0]); used["studio"] += 1; ordn = next((i + 1 for i, rx in enumerate((r"\b(first|firstly|number one)\b|প্রথম", r"\b(second|secondly|number two)\b|দ্বিতীয়", r"\b(third|thirdly|number three)\b|তৃতীয়", r"\bfourth\b", r"\bfifth\b")) if re.search(rx, f["txt"], re.I)), None); s = scene(k, "studio", **({"num": num or ordn} if num or ordn else {})); num and s.update(numAt=r2(f["hero"][0]["s"] - .05)); pre = [w for w in f["ws"][:i] if not (num and w in f["hero"])][-4:]; post = f["ws"][i + len(hw):][:4]
                if pre: s["lead"] = W(pre)
                s["title"] = W(hw)
                if post: s["sub"] = W(post)
                p = prop(f)
                if p: s.update(src=p, srcAt=r2(max(a + .3, f["hero"][0]["s"] - .2)), srcY=.48, w=.64)
                elif not used["layers"] and not serious and (f["num"] or re.search(r"\b(many|every\w*|all|layers?|parts|features|several|steps|pieces|combin\w*)\b|অনেক|সব", f["txt"], re.I)): used["layers"] = 1; s["items"] = [{"text": "", "at": r2(a + .45 + q * min(.42, (d - 1.2) / 4))} for q in range(4)]
                why = f"white studio, {'object ' + p if p else 'layers stack up' if 'items' in s else 'words only'}"
            else: talk(k, C); why = "caption on the speaker"
            if last and S[-1]["type"] == "talk": S[-1]["zoom"] = [1, 1.12]
        full = 0 if S[-1]["type"] == "talk" else full + 1; log.append((S[-1], why))
    for s in S:
        for c in s.get("captions", []): c.pop("_a", None); c["at"] = round(max(c["at"], s["start"]), 2)
        s["captions"] = [c for c in s.get("captions", []) if c["at"] < s["end"] - .1 and c.get("out", 99) - c["at"] > .2]
    return S, log

def chunk_even(ws, n):
    """n groups of roughly equal speaking time, cut at the longest pauses"""
    n = min(n, len(ws)); g = [ws]
    while len(g) < n:
        x = max((y for y in g if len(y) > 1), key=lambda y: y[-1]["e"] - y[0]["s"], default=None)
        if not x: break
        mid = (x[0]["s"] + x[-1]["e"]) / 2; i = min(range(1, len(x)), key=lambda i: abs(x[i]["s"] - mid) - (x[i]["s"] - x[i - 1]["e"]) * 1.5 + (.45 if is_stop(x[i - 1]["w"].strip(" ,.?!।")) else 0) - (.35 if x[i]["w"].lower() in ("that", "which", "and", "so", "but", "because", "to", "for", "with", "যে", "আর", "কিন্তু") else 0)); q = g.index(x); g[q:q + 1] = [x[:i], x[i:]]
    i = 0
    while i < len(g) - 1:  # a lone "a" or "the" joins its neighbour
        if len(g[i]) == 1 and is_stop(g[i][0]["w"].strip(" ,.?!।")): g[i] += g.pop(i + 1)
        else: i += 1
    return g
