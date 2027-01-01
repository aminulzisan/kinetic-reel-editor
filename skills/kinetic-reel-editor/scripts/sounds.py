#!/usr/bin/env python3
"""Choose the sound effects. The best match for each cue is picked from the sound library (assets/sounds): by name, by how it was
measured, by the style of the edit, and by the word being said. Your own sound pack comes first when there is one: any folder of short
wav, mp3, ogg, flac or m4a files named after what they are, like "Soft Air Whoosh.mp3". The library fills whatever the pack lacks.

  sounds.py add FOLDER     use this pack for every reel from now on (copied to the cache)
  sounds.py list [STYLE]   show what would be picked for each cue
  sounds.py remove         go back to the library alone

A pack is looked for in the plan ("sounds": {"pack": "folder"}), then in assets/sfx-pack of the skill, then in the cache."""
import glob, json, os, re, shutil, subprocess, sys
import numpy as np
from common import CACHE, SKILL, die, log
SR = 48000; EXT = (".wav", ".mp3", ".ogg", ".flac", ".m4a", ".aif", ".aiff"); HOME = os.path.join(CACHE, "sfx-pack"); LIB = f"{SKILL}/assets/sounds"

# What each cue wants: words in the file name and their weight; "line" is the moment that must meet the picture (the loudest point of a
# movement, the start of a hit); "pre" and "len" are the seconds kept before that moment and after it; "n" is how many sounds take turns.
def R(words, line="start", pre=.02, len=.5, n=1, need=3): return dict(words=words, line=line, pre=pre, len=len, n=n, need=need)
ROLES = {
 "tap": R("pop3 tap3 crisp2 single2 snappy1 soft1", n=3), "tap_soft": R("soft3 pop3 bubble1 tap2", len=.4, n=2),
 "tick": R("click3 mouse2 single2 crisp2", len=.25), "click": R("click3 mouse2 crisp2 single1", len=.25), "clack": R("tap3 wood2 snappy2 snap2 crisp1", len=.4),
 "flick": R("flip3 page2 swish2 click1", len=.4), "blip": R("ui3 notification2 soft1 bloop1 message1", len=.5), "zip": R("pop3 quick2 crisp1 liquid1 snappy1", len=.35, n=3),
 "bubble": R("bubble3 pop2 bloop1 drop1", len=.5, n=2), "bloop": R("bloop4 liquid1 drop2 ui1", len=.6), "climb": R("rapid2 pops4 bubble2", len=.9, need=6), "drop": R("bass3 drop3 deep1 sub1", len=1.1, n=2, need=5),
 "glint": R("sparkle3 chime2 magic2 magical2 ding1 synth1 soft1", len=1.1, n=3), "bell": R("bell3 ding2 ping2 bright1", len=1.1), "arp": R("arpeggio4 success2 ascending2 chime1", len=1.2, need=4), "accept": R("success4 chime2 ding1", len=1.1), "reject": R("wrong4 error4 buzzer2 fail3", len=.8, need=4),
 "whoosh": R("whoosh3 swoosh3 transition2 fast1 cinematic1 air1", "peak", .5, .75, 4), "swish": R("swish4 whoosh2 soft2 air1 fast1", "peak", .3, .45, 3), "air": R("air2 whoosh2 soft2 wind2 swish1 deep1", "peak", .5, .8, 2), "whip": R("whip4 snap1 swoosh2 fast1 slash1", "peak", .3, .5, 2),
 "riser": R("riser5 rising4 rise4 build3 charge1", "peak", 1.2, .25, need=4), "riseboom": R("hit3 cinematic2 reveal2 boom2 sting1 whoosh1", "peak", .5, 1.7, 2, 5), "impact": R("boom3 impact3 cinematic2 deep1 bass1 slam2 heavy1", "peak", .06, 1.2, 3),
 "scan": R("scan4 beeps3 counter2 digital1", len=.9), "ratchet": R("ratchet4 clicks2 scroll2 spinning2 wheel1", len=.7), "dust": R("scatter3 fizzing3 debris2 dust1 spray2 hiss1", len=1.0), "flutter": R("shutter4 camera2 flip1", len=.6), "scribble": R("scribble4 marker4 pencil4 pen4 writing3", len=.9)}
MOVES = {"swoosh": "whoosh", "woosh": "whoosh", "swooosh": "whoosh", "whooshes": "whoosh", "pops": "pops", "btn": "ui", "button": "ui", "interface": "ui", "sparkles": "sparkle", "magical": "magic", "riser": "riser", "uplifter": "riser", "thud": "impact", "braam": "boom"}
STYLE = {  # what suits each look
 "kinetic": "cinematic crisp transition", "neon": "digital cinematic bass deep glitch", "glow": "soft magic synth air", "canvas": "crisp paper click snappy", "studio": "crisp cinematic transition soft", "aqua": "soft water bubble liquid air drop", "verdant": "soft magic shimmer bubble air", "ember": "cinematic deep warm air impact"}
JOKE = set("cartoon comic funny foghorn honk boing crickets squeak slap smack fart meme awkward bouncy gulp punch".split())
OFTEN = {"tick", "tap_soft", "click", "type1", "type2", "type3"}; SMALL = OFTEN | {"tap", "flick", "blip", "zip", "swish", "clack", "bubble"}
CROWD = [({"whoosh", "swish", "air", "whip", "flick"}, .3), ({"tap", "tap_soft", "zip", "bubble", "bloop", "blip"}, .09)]  # sounds of one kind this close together blur into noise: the strongest stays
MEANS = [  # a word being said -> a sound that shows it. Only on emphasised words, once each
 ("cash", "cash register coin money", "money cash price dollar dollars taka paid salary income profit earn sales টাকা টাকার আয় দাম বেতন লাভ dinero precio पैसा पैसे"),
 ("camera", "shutter camera", "photo photos camera picture selfie screenshot ছবি ক্যামেরা foto फोटो"),
 ("chat", "message chat", "message messages comment comments chat reply inbox মেসেজ কমেন্ট ইনবক্স"),
 ("bell", "notification bell", "notification notifications subscribe reminder alert নোটিফিকেশন সাবস্ক্রাইব"),
 ("keys", "keyboard typing", "typing type writing write code coding লিখুন টাইপ"),
 ("wrong", "wrong buzzer error", "wrong mistake mistakes error fail failed ভুল ব্যর্থ error गलत"),
 ("glass", "glass shatter", "break broke broken shatter smash ভেঙে"),
 ("cut", "scissors snip", "cut trim cutting কাট"),
 ("paper", "paper tear rip", "contract certificate document tear ripped সার্টিফিকেট")]

def words(s): return [MOVES.get(w, w) for w in re.findall(r"[^\W\d_]+", re.sub(r"([a-z])([A-Z])", r"\1 \2", s).lower())]
def read(p):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True); return np.frombuffer(r.stdout, np.float32).reshape(-1, 2).copy()
def loud(x):
    """how loud it is heard: the loudest 0.1 s after the ear weighting of ITU-R BS.1770"""
    from scipy.signal import lfilter
    y = x.mean(1); y = lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585], y); y = lfilter([1, -2, 1], [1, -1.99004745483398, .99007225036621], y) ** 2
    c = np.cumsum(np.concatenate([np.zeros(4801), y, np.zeros(4801)])); return float(np.sqrt(max((c[4800:] - c[:-4800]).max() / 4800, 1e-12)))
def measure(p):
    x = read(p)
    if not len(x) or np.abs(x).max() < 1e-3: return None
    a = np.abs(x).max(1); k = a.max(); on = int(np.argmax(a > k * .05)); end = len(a) - int(np.argmax(a[::-1] > k * .02)); e = np.sqrt(np.convolve(a ** 2, np.ones(480) / 480, "same"))
    return dict(on=on / SR, peak=int(np.argmax(e)) / SR, end=end / SR, loud=loud(x), top=float(k))

def folder(P=None, base="."):
    s = (P or {}).get("sounds"); s = {"pack": s} if isinstance(s, str) else s or {}; k = s.get("pack", "auto")
    if k in ("none", "classic", None, False): return None
    if k == "library": return LIB
    if k != "auto":
        d = os.path.join(base, os.path.expanduser(k))
        if not os.path.isdir(d): die(f"no sound pack at {d}")
        return d
    return next((d for d in (f"{SKILL}/assets/sfx-pack", HOME) if os.path.isdir(d) and files(d)), LIB)
def files(d): return sorted(p for p in glob.glob(os.path.join(glob.escape(d), "**", "*"), recursive=True) if p.lower().endswith(EXT))

def catalog(d):
    """every sound there is to choose from, measured once: the pack first, then the library"""
    from concurrent.futures import ThreadPoolExecutor
    c = os.path.join(CACHE, "sfx-pack.json")
    try: K = json.load(open(c, encoding="utf-8"))
    except (OSError, ValueError): K = {}
    F = files(d) + (files(LIB) if d != LIB else []); key = {p: f"{os.path.basename(p)}|{os.path.getsize(p)}" for p in F}; new = [p for p in F if key[p] not in K]
    if new:
        log(f"measuring {len(new)} new sounds ...")
        with ThreadPoolExecutor(4) as ex: K.update({key[p]: m for p, m in zip(new, ex.map(measure, new))})
        json.dump(K, open(c, "w", encoding="utf-8"), ensure_ascii=False)
    out = []
    for p in F:
        m = K[key[p]]
        if m and m["end"] - m["on"] < 6: n = os.path.splitext(os.path.basename(p))[0]; out.append({**m, "path": p, "name": n, "words": set(words(n)), "own": not p.startswith(LIB)})  # longer ones are music or compilations
    return out

def rank(cat, want, style="", avoid=(), need=3, jokes=False, length=None):
    W = {re.sub(r"\d", "", w): int(re.search(r"\d", w)[0]) for w in want.split()}; S = set(STYLE.get(style, "").split()); L = []
    for c in cat:
        hit = sum(k for w, k in W.items() if w in c["words"])
        if hit < need or c["name"].lower() in avoid or (not jokes and c["words"] & JOKE): continue
        d = c["end"] - c["on"]; extra = len(c["words"] - set(W) - S)
        L.append((hit + 1.2 * min(1, len(c["words"] & S)) - .7 * extra - (max(0, d - length * 1.6) if length else 0), c["name"], c))
    if any(c["own"] for *_, c in L): L = [x for x in L if x[2]["own"]]  # the library only fills what the pack lacks
    L.sort(key=lambda x: (-x[0], x[1])); return L

def choose(cat, style, s):
    """the sounds each cue will use in this edit"""
    avoid = {a.lower() for a in s.get("avoid", [])}; use = s.get("use", {}); by = {c["name"].lower(): c for c in reversed(cat)}; out = {}; seen = {}
    for r, k in ROLES.items():
        if r in use:
            if use[r] in ("classic", "built-in"): continue
            u = [use[r]] if isinstance(use[r], str) else use[r]
            for n in u:
                if n.lower() not in by: die(f'no sound called "{n}". See them all in assets/sounds')
            out[r] = [by[n.lower()] for n in u]; continue
        L = rank(cat, k["words"], style, avoid, k["need"], length=k["pre"] + k["len"])
        if not L: continue
        L = [(q - .8 * seen.get(n, 0), n, c) for q, n, c in L]; L.sort(key=lambda x: (-x[0], x[1])); L = [x for x in L if x[0] > L[0][0] - 3.5]  # turns are only shared by near equals
        pick = []
        for _, n, c in L:  # the same recording is often in a pack twice under two names
            if len(pick) < k["n"] and not any(abs(c["loud"] - p["loud"]) < 1e-3 * p["loud"] and abs(c["peak"] - p["peak"]) < .003 for p in pick): pick.append(c); seen[n] = seen.get(n, 0) + 1
        out[r] = pick
    return out

def spoken(P):
    """emphasised words and when they are said"""
    out = []
    def go(x, at=None):
        if isinstance(x, dict):
            t = x.get("at", at) if isinstance(x.get("at", at), (int, float)) else at
            for k, v in x.items():
                if k in ("words", "lines") and isinstance(v, list):
                    for w in v: go(w, t)
                elif k in ("text", "hero") and isinstance(v, str) and t is not None: out.extend((w, t) for w in v.split())
                elif isinstance(v, (dict, list)) and k not in ("lead", "tail", "clips"): go(v, t)
        elif isinstance(x, list):
            if len(x) == 2 and isinstance(x[0], str) and isinstance(x[1], (int, float)): out.extend((w, x[1]) for w in x[0].split())
            else:
                for v in x: go(v, at)
    for s in P["scenes"]: go({k: v for k, v in s.items() if k in ("captions", "elements", "items", "lines", "words", "text", "hero")}, s["start"])
    return sorted(((re.sub(r"[^\w\u0900-\u09ff]", "", w.lower()), t) for w, t in out), key=lambda x: x[1])

def fit(c, r, target):
    k = ROLES.get(r) or R("", len=1.2); mark = c["peak"] if k["line"] == "peak" else c["on"]; a = max(0, c["on"] - .005, mark - k["pre"]); b = min(c["end"] + .03, mark + k["len"])
    return dict(path=c["path"], label=c["name"], a=a, b=b, mark=mark - a, k=min(target / c["loud"], .95 / c["top"], 8))

def arrange(P, cues, base="."):
    """[{t, name, gain}] -> the same list, with a file, a cut, a start and a level for each cue"""
    s = P.get("sounds") or {}; s = {} if isinstance(s, str) else s; d = folder(P, base); cues = [dict(c) for c in sorted(cues, key=lambda c: c["t"])]
    if not d: return cues
    cat = catalog(d); by = {c["name"].lower(): c for c in reversed(cat)}; style = P.get("style", "kinetic"); pick = choose(cat, style, s); B = {}; turn = {}; last = None; out = []
    def builtin(n):
        if n not in B: p = f"{SKILL}/assets/sfx/{n}.wav"; B[n] = measure(p) if os.path.exists(p) else None
        return B[n] or builtin("glint")
    def put(c, x, r, ref): m = builtin(ref); f = fit(x, r, m["loud"]); c.update(f, start=c["t"] + (m["peak"] if (ROLES.get(r) or {}).get("line") == "peak" else m["on"]) - f["mark"]); return c
    # a run of single key presses becomes one real recording of typing
    keys = rank(cat, "keyboard3 typing3 mechanical1 fast1", style, {a.lower() for a in s.get("avoid", [])}, 4); run = []; runs = []
    for c in cues:
        if not re.match(r"type\d$", c["name"]): continue
        if run and c["t"] - run[-1]["t"] > .3: runs.append(run); run = []
        run.append(c)
    gone = set()
    for q in runs + [run]:
        if len(q) < 4 or not keys or s.get("typing") is False: continue
        need = q[-1]["t"] - q[0]["t"] + .1; x = next((k[2] for k in keys if k[2]["end"] - k[2]["on"] >= need), None)
        if x: gone |= {id(c) for c in q}; out.append(dict(t=q[0]["t"], name="typing", gain=q[0]["gain"], path=x["path"], label=x["name"], a=x["on"], b=x["on"] + need, mark=0, start=q[0]["t"], k=min(1.3 * builtin("type1")["loud"] / x["loud"], .95 / x["top"], 8)))
    big = [c["t"] for c in cues if c["name"] not in SMALL]; rolls = [c["t"] for c in cues if c["name"] == "clack"]; tap = -1  # a clack ends a rolling number, whose ticks stay
    asked = {(round(x["t"], 2), x["name"]) for x in P["sfx"]} if isinstance(P.get("sfx"), list) else set()  # cues written in the plan always play
    if not s.get("busy"):
        for kind, near in CROWD:
            keep = None
            for c in cues:
                if c["name"] not in kind or id(c) in gone: continue
                if keep and c["t"] - keep["t"] < near:
                    a, b = [((round(x["t"], 2), x["name"]) in asked, x["gain"] * (1.3 if x["name"] == "whoosh" else 1)) for x in (keep, c)]
                    if a[0] and b[0]: keep = c
                    elif b > a: gone.add(id(keep)); keep = c
                    else: gone.add(id(c))
                else: keep = c
    for c in cues:
        r = c["name"]
        if id(c) in gone: continue
        if os.path.exists(os.path.join(base, "sfx", r + ".wav")): out.append(c); continue  # the user's own file wins
        if r in OFTEN and any(0 <= c["t"] - t < .05 for t in big): continue  # hidden under a bigger sound, only makes it muddy
        if not s.get("busy"):  # recordings are heavier than the built-in ticks: one for every spoken word would rattle
            if r in ("tick", "click") and c["gain"] <= .5 and not any(0 < t - c["t"] < 1 for t in rolls): continue
            if r == "tap" and c["t"] - tap < .3: continue
            if r == "tap": tap = c["t"]
        if r in pick:
            L = pick[r]; i = turn.get(r, 0); x = L[i % len(L)]
            if len(L) > 1 and x["name"] == last: i += 1; x = L[i % len(L)]
            turn[r] = i + 1; last = x["name"]; put(c, x, r, r)
        elif r.lower() in by: put(c, by[r.lower()], "", "glint")
        out.append(c)
    if s.get("meaning", True):
        used, t0 = set(), -9
        for w, t in spoken(P):
            for kind, want, say in MEANS:
                if kind in used or t - t0 < 4 or w not in say.split(): continue
                L = rank(cat, " ".join(f"{q}2" for q in want.split()), style, {a.lower() for a in s.get("avoid", [])}, 2)
                if not L: continue
                near = [c for c in out if c["name"] in SMALL and -.12 < c["t"] - t < .2]; x = L[0][2]; c = near[0] if near else dict(t=t, gain=.8)
                if not near: out.append(c)
                put(c, x, "", "glint"); c.update(name=kind, said=w, gain=max(.7, min(.9, c["gain"]))); c["start"] = c["t"] - c["mark"]; used.add(kind); t0 = t; break
    return sorted(out, key=lambda c: c["t"])

def clip(c, C):
    """the samples of a chosen sound, cut, levelled and faded"""
    k = (c["path"], round(c["a"], 4), round(c["b"], 4))
    if k not in C:
        x = read(c["path"])[int(c["a"] * SR):int(c["b"] * SR)] * c["k"]; i = min(int((.05 if c["mark"] > .1 else .002) * SR), len(x)); o = min(int(.09 * SR), len(x) // 3); x[:i] *= np.linspace(0, 1, i, dtype=np.float32)[:, None]
        if o: x[-o:] *= np.linspace(1, 0, o, dtype=np.float32)[:, None] ** 2
        C[k] = x
    return C[k]

def about(cues):
    n = {c["label"] for c in cues if c.get("path")}; o = {c["label"] for c in cues if c.get("path") and not c["path"].startswith(LIB)}
    return f" ({len(n)} different sounds{f', {len(o)} from your pack' if o else ''})" if n else ""

def main():
    a = sys.argv[1:]
    if a[:1] == ["add"] and len(a) == 2:
        F = files(a[1]) if os.path.isdir(a[1]) else []
        if not F: die(f"no sound files in {a[1]}")
        os.makedirs(HOME, exist_ok=True)
        for p in F: shutil.copy2(p, HOME)
        print(f"{sum(c['own'] for c in catalog(HOME))} sounds ready to use. Check that their licence allows your use; do not share the files themselves.")
    elif a == ["remove"]: shutil.rmtree(HOME, ignore_errors=True); print("Using the sound library.")
    elif a[:1] == ["list"]:
        cat = catalog(folder()); L = choose(cat, a[1] if len(a) > 1 else "kinetic", {}); o = sum(c["own"] for c in cat); print(f"{len(cat) - o} sounds in the library" + (f", {o} in your pack ({folder()})" if o else ""))
        for r in ROLES: print(f"  {r:9}", ", ".join(c["name"] + ("*" if o and c["own"] else "") for c in L[r]) if r in L else "(classic)")
        if o: print("  * from your pack")
    else: print(__doc__)
if __name__ == "__main__": main()
