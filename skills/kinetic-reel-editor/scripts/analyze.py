#!/usr/bin/env python3
"""analyze.py video.mp4 --lang bn [--out work/]
Transcribes with word times, finds cuts, pauses and where the speaker's head is, and makes a contact sheet.
Writes <out>/analysis.json, <out>/words.txt and <out>/sheet.jpg. Read words.txt first.
  --lang   auto (guess), or bn en hi ar es fr de it pt ru zh ja ko id vi th ... (ISO code of the speech)
  --srt    captions.srt   use existing subtitles instead of speech recognition
  --script file.txt   the exact script: fixes spelling, keeps the measured times"""
import argparse, difflib, json, os, re, sys
import numpy as np, cv2
from common import *

STREAM = {"bn": "sherpa-onnx-streaming-zipformer-bn-vosk-2026-02-09", "en": "sherpa-onnx-streaming-zipformer-en-kroko-2025-08-06"}
SENSE = {"zh", "ja", "ko", "yue"}
PARA = set("bg hr cs da nl et fi fr de el hu it lv lt mt pl pt ro sk sl es sv ru uk".split())

def pick(d, *names):
    fs = [os.path.join(r, f) for r, _, fl in os.walk(d) for f in fl if f.endswith(".onnx") and "test" not in r]
    for n in names:
        m = [f for f in fs if re.search(n, os.path.basename(f))]
        if m: return sorted(m, key=lambda f: ("int8" not in f, len(f)))[0]
    die(f"model file {names} not found in {d}")

def transcribe(wav, lang):
    import soundfile as sf
    return recognise(*sf.read(wav, dtype="float32"), lang)
def recognise(a, sr, lang):
    import sherpa_onnx
    T = os.cpu_count() or 2
    def words(tokens, times, shift, off=0):
        out = []
        for t, s in zip(tokens, times):
            new = t[:1] in (" ", "\u2581") or not out or lang in ("zh", "ja", "yue"); x = t.strip().strip("\u2581")
            if new and not x: out.append(["", None, None]); continue
            if re.fullmatch(r"<\|.*\|>", x): continue
            if new and not re.fullmatch(r"[\W_]+", x) : out.append(["", None, None])
            if out[-1][1] is None: out[-1][1] = s + off - shift
            out[-1][0] += x; out[-1][2] = s + off - shift + .18
        return [{"w": w, "s": round(max(0, s), 2), "e": round(e, 2)} for w, s, e in out if w and s is not None]
    if lang in STREAM:
        d = fetch_model(STREAM[lang]); r = sherpa_onnx.OnlineRecognizer.from_transducer(tokens=pick_txt(d), encoder=pick(d, "encoder"), decoder=pick(d, "decoder"), joiner=pick(d, "joiner"), num_threads=T, decoding_method="modified_beam_search")
        out = []
        for off, seg in chunks(a, sr, 60):
            st = r.create_stream(); st.accept_waveform(sr, np.concatenate([seg, np.zeros(sr, np.float32)])); st.input_finished()
            while r.is_ready(st): r.decode_stream(st)
            out += words(r.tokens(st), r.timestamps(st), .15, off)  # streaming models report ~150 ms late
        return second_opinion(a, sr, out, lang)
    if lang in SENSE:
        d = fetch_model("sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17"); r = sherpa_onnx.OfflineRecognizer.from_sense_voice(model=pick(d, "model"), tokens=pick_txt(d), num_threads=T, language=lang, use_itn=False); sh = .05
    elif lang in PARA:
        d = fetch_model("sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8"); r = sherpa_onnx.OfflineRecognizer.from_transducer(encoder=pick(d, "encoder"), decoder=pick(d, "decoder"), joiner=pick(d, "joiner"), tokens=pick_txt(d), num_threads=T, model_type="nemo_transducer"); sh = .04
    else:
        d = fetch_model("sherpa-onnx-whisper-small"); r = sherpa_onnx.OfflineRecognizer.from_whisper(encoder=pick(d, "encoder"), decoder=pick(d, "decoder"), tokens=pick_txt(d), language=lang.split("-")[0], num_threads=T, enable_token_timestamps=True); sh = .05
    out = []
    for off, seg in chunks(a, sr, 25):
        st = r.create_stream(); st.accept_waveform(sr, seg); r.decode_stream(st); res = st.result
        if len(res.timestamps) != len(res.tokens): log("warning: this model gave no word times for one part; times there are spread evenly")
        ts = res.timestamps if len(res.timestamps) == len(res.tokens) else list(np.linspace(0, len(seg) / sr, len(res.tokens) + 1)[:-1])
        out += words(res.tokens, ts, sh, off)
    return out

def second_opinion(a, sr, W, lang):
    """a fast model can drop a quiet word, most often the very last one. Ask a second model about the ending
    and about any speech that has no word on it."""
    if not W: return W
    h = int(.05 * sr); e = np.sqrt(np.array([(a[i:i + h] ** 2).mean() for i in range(0, len(a) - h, h)]) + 1e-12); loud = e > np.percentile(e, 85) * .16; miss = []; run_ = 0; end = (np.where(loud)[0].max() + 1) * .05
    for i, v in enumerate(np.r_[loud, False]):
        t = i * .05
        if v and not any(w["s"] - .15 <= t <= w["e"] + .15 for w in W): run_ += 1
        else:
            if run_ >= 6: miss.append((t - run_ * .05, t))
            run_ = 0
    for x, y in miss: log(f"note: speech at {x:.1f}-{y:.1f}s has no word in the transcript, listen to it")
    if lang != "en": return W
    import sherpa_onnx; norm = lambda w: re.sub(r"\W+", "", w.lower())
    try: d = fetch_model("sherpa-onnx-whisper-tiny")
    except Unavailable: return W
    r = sherpa_onnx.OfflineRecognizer.from_whisper(encoder=pick(d, "encoder"), decoder=pick(d, "decoder"), tokens=pick_txt(d), language="en", num_threads=2); st = r.create_stream(); st.accept_waveform(sr, a[int(max(0, end - 4.5) * sr):]); r.decode_stream(st); T2 = st.result.text.split(); last = norm(W[-1]["w"]); k = [i for i, w in enumerate(T2) if norm(w) == last]
    if k and 0 < len(T2) - 1 - k[-1] <= 3 and end - W[-1]["s"] > .3:
        new = T2[k[-1] + 1:]; x = W[-1]["s"]; ln = [max(2, len(norm(w))) for w in [W[-1]["w"]] + new]; b = x + np.cumsum(ln) / sum(ln) * (end - x); W[-1]["e"] = round(float(b[0]), 2)
        for w, p, q in zip(new, b, b[1:]): W.append({"w": w, "s": round(float(p), 2), "e": round(float(q), 2)})
        log(f"second model added the ending: '{' '.join(new)}'")
    return W

def detect_lang(wav):
    """spoken-language guess from the middle of the clip. Mixed speech can fool it: always read the transcript"""
    import sherpa_onnx, soundfile as sf
    d = fetch_model("sherpa-onnx-whisper-tiny"); L = sherpa_onnx.SpokenLanguageIdentification(sherpa_onnx.SpokenLanguageIdentificationConfig(whisper=sherpa_onnx.SpokenLanguageIdentificationWhisperConfig(encoder=pick(d, "encoder"), decoder=pick(d, "decoder")), num_threads=2)); a, sr = sf.read(wav, dtype="float32"); V = {}
    for q in (.05, .3, .55, .8):
        x = a[int(q * len(a)):][:12 * sr]
        if len(x) > 2 * sr: s = L.create_stream(); s.accept_waveform(sr, x); l = L.compute(s); V[l] = V.get(l, 0) + 1
    log("language votes:", V); return max(V, key=V.get) if V else "en"

def pick_txt(d): return next(os.path.join(d, f) for f in sorted(os.listdir(d)) if f.endswith("tokens.txt"))

def chunks(a, sr, maxs):
    """split at the quietest point so no word is cut"""
    i = 0
    while i < len(a):
        j = min(len(a), i + int(maxs * sr))
        if j < len(a):
            w = a[j - 6 * sr:j]; e = np.convolve(w ** 2, np.ones(sr // 5) / (sr // 5), "same"); j = j - 6 * sr + int(e[sr // 5:-sr // 5].argmin()) + sr // 5
        yield i / sr, a[i:j]; i = j

def silences(wav, thr=None, mind=.35):
    import soundfile as sf
    a, sr = sf.read(wav, dtype="float32"); h = sr // 50; e = np.array([np.sqrt((a[i:i + h] ** 2).mean() + 1e-12) for i in range(0, len(a) - h, h)]); db = 20 * np.log10(e)
    t = thr or (np.percentile(db, 90) - 26); q = db < t; out = []; i = 0
    while i < len(q):
        if q[i]:
            j = i
            while j < len(q) and q[j]: j += 1
            if (j - i) / 50 >= mind: out.append([round(i / 50, 2), round(j / 50, 2)])
            i = j
        else: i += 1
    return out

def read_srt(path):
    """subtitles (.srt / .vtt) instead of speech recognition: words are spread across each cue by length"""
    T = lambda x: sum(float(v) * m for v, m in zip(reversed(x.replace(",", ".").split(":")), (1, 60, 3600))); out = []
    for m in re.finditer(r"([\d:.,]+)\s*-->\s*([\d:.,]+)[^\n]*\n(.*?)(?:\n\s*\n|\Z)", open(path, encoding="utf-8-sig").read().replace("\r", ""), re.S):
        a, b = T(m[1]), T(m[2]); w = re.sub(r"<[^>]+>", "", m[3]).split(); L = np.cumsum([0] + [len(x) + 1 for x in w])
        out += [{"w": x, "s": round(float(a + (b - a) * L[i] / L[-1]), 2), "e": round(float(a + (b - a) * L[i + 1] / L[-1]), 2)} for i, x in enumerate(w)]
        if w: out[-1]["cut"] = True  # a cue ends here, so a phrase does too
    return out

def align_script(words, script):
    """keep measured times, take spelling from the script"""
    S = script.split(); n = lambda w: re.sub(r"[\W_]+", "", w.lower()); A = [n(w["w"]) for w in words]; B = [n(w) for w in S]; t = [None] * len(S)
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1): t[j1 + k] = (words[i1 + k]["s"], words[i1 + k]["e"])
        elif j2 > j1:
            s = words[i1]["s"] if i1 < len(words) else words[-1]["e"]; e = words[i2 - 1]["e"] if i2 > i1 else (words[i1]["s"] if i1 < len(words) else s + .3 * (j2 - j1))
            L = np.cumsum([0] + [max(1, len(B[j])) for j in range(j1, j2)]); L = L / L[-1] * max(.05, e - s)
            for k in range(j2 - j1): t[j1 + k] = (s + L[k], s + L[k + 1])
    return [{"w": w, "s": round(float(a), 2), "e": round(float(b), 2)} for w, (a, b) in zip(S, t)]

def cuts_and_sheet(video, info, out):
    n = min(24, max(8, int(info["duration"] / 2))); c = cv2.VideoCapture(video); fps = c.get(cv2.CAP_PROP_FPS) or 30; prev = None; D = []; Y = []; BR = []; keep = {}; want = {int((k + .5) * info["duration"] / n * fps): k for k in range(n)}; i = 0
    while True:
        ok, f = c.read()
        if not ok: break
        g = cv2.cvtColor(cv2.resize(f, (64, 64), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2HSV).astype(int); D.append(np.abs(g - prev).mean() if prev is not None else 0); prev = g; m = cv2.resize(f, (32, 18), interpolation=cv2.INTER_AREA).reshape(-1, 3).mean(0); Y.append(m.mean()); BR.append((m[0] + 4) / (m[2] + 4))
        if i in want: keep[want[i]] = f
        i += 1
    D = np.array(D); med = np.median(D) + 1e-3
    cuts = [round(k / fps, 2) for k in range(2, len(D) - 1) if D[k] > max(12, med * 6) and D[k] == D[max(0, k - 5):k + 6].max()]
    # source damage: fade to black at the end, and flicker (frames that jump away and come straight back)
    Y, BR = np.array(Y), np.array(BR); dmg = {}; L = len(Y); body = np.median(Y); e = L - 1
    if L > 60 and Y[-1] < body * .35:
        while e > 0 and Y[e] < body * .93: e -= 1
        if (L - e) / fps < 3: dmg["fadesToBlackFrom"] = round(e / fps, 2)
    fl = [k for k in range(2, L - 2) if abs(BR[k] - BR[k - 1]) > .15 and abs(BR[k + 1] - BR[k]) > .15 and abs(BR[k + 1] - BR[k - 1]) < .1]
    g = []
    for k in fl:
        if g and k - g[-1][1] < 10: g[-1][1] = k
        else: g.append([k, k])
    if g: dmg["flicker"] = [[round((a - 1) / fps, 2), round((b + 2) / fps, 2)] for a, b in g]
    ims = []
    for k in sorted(keep):
        f = keep[k]; h = 360; im = cv2.resize(f, (int(f.shape[1] * h / f.shape[0]), h)); cv2.putText(im, f"{(k+.5)*info['duration']/n:.1f}s", (8, 28), 0, .8, (0, 0, 0), 4); cv2.putText(im, f"{(k+.5)*info['duration']/n:.1f}s", (8, 28), 0, .8, (255, 255, 255), 2); ims.append(im)
    per = 8 if ims[0].shape[1] < 300 else 4
    while len(ims) % per: ims.append(ims[0] * 0)
    cv2.imwrite(f"{out}/sheet.jpg", np.vstack([np.hstack(ims[i:i + per]) for i in range(0, len(ims), per)]), [1, 85]); return cuts, keep, dmg

def subjects(keep, info, cuts):
    """where the person is, per shot: centre x, head top y (0-1 of the source frame)"""
    import onnxruntime as ort, matte
    if not matte.ready(): return [{"from": a, "to": b, "person": False} for a, b in zip([0] + cuts, cuts + [info["duration"]])]
    s = ort.InferenceSession(matte.model(), providers=["CPUExecutionProvider"]); n = max(keep) + 1; R = []
    for k in sorted(keep):
        im = keep[k]; H, W = im.shape[:2]; q = 640 / max(H, W); im = cv2.resize(im, (int(W * q / 4) * 4, int(H * q / 4) * 4)); x = im[..., ::-1].astype(np.float32).transpose(2, 0, 1)[None] / 255; z = [np.zeros((1, 1, 1, 1), np.float32)] * 4
        for _ in range(3): r = s.run(["pha", "r1o", "r2o", "r3o", "r4o"], {"src": x, "r1i": z[0], "r2i": z[1], "r3i": z[2], "r4i": z[3], "downsample_ratio": np.array([.6], np.float32)}); z = r[1:]
        a = r[0][0, 0] > .5; t = (k + .5) * info["duration"] / n
        if a.mean() < .02: R.append((t, None)); continue
        rows = np.where(a.sum(1) > a.shape[1] * .03)[0]; top = rows[0]; hd = a[top:top + max(4, int((rows[-1] - top) * .25))]; R.append((t, (float(np.where(hd)[1].mean() / a.shape[1]), float(top / a.shape[0]), float(a.mean()))))
    B = [0] + cuts + [info["duration"]]; out = []
    for a, b in zip(B, B[1:]):
        v = [p for t, p in R if a <= t < b and p]; out.append({"from": round(a, 2), "to": round(b, 2), **({"cx": round(float(np.median([p[0] for p in v])), 3), "headTop": round(float(np.median([p[1] for p in v])), 3), "area": round(float(np.median([p[2] for p in v])), 2)} if v else {"person": False})})
    return out

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("video"); p.add_argument("--lang", default="auto"); p.add_argument("--out", default="work"); p.add_argument("--script"); p.add_argument("--srt"); a = p.parse_args()
    os.makedirs(a.out, exist_ok=True); info = probe(a.video); r = {"video": os.path.abspath(a.video), **info, "lang": a.lang}
    if info.get("width"): r["cuts"], keep, r["damage"] = cuts_and_sheet(a.video, info, a.out); r["subjects"] = subjects(keep, info, r["cuts"])
    if info["audio"]:
        w = f"{a.out}/asr.wav"; run(["ffmpeg", "-v", "error", "-y", "-i", a.video, "-vn", "-ac", 1, "-ar", 16000, "-af", "highpass=f=80,loudnorm=I=-18", w]); r["silences"] = silences(w); a.lang = r["lang"] = (("bn" if re.search("[\u0980-\u09ff]", open(a.srt, encoding="utf-8-sig").read()) else "en") if a.srt else detect_lang(w)) if a.lang == "auto" else a.lang; r["words"] = read_srt(a.srt) if a.srt else transcribe(w, a.lang)
        if a.script: r["words"] = align_script(r["words"], open(a.script, encoding="utf-8").read())
        with open(f"{a.out}/words.txt", "w", encoding="utf-8") as f:
            line = []
            for i, x in enumerate(r["words"]):
                line.append(f"{x['w']}@{x['s']:.2f}")
                if i + 1 == len(r["words"]) or r["words"][i + 1]["s"] - x["e"] > .28 or len(line) >= 9: f.write("  ".join(line) + "\n"); line = []
    json.dump(r, open(f"{a.out}/analysis.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in r.items() if k != "words"}, ensure_ascii=False)); print(open(f"{a.out}/words.txt", encoding="utf-8").read() if info["audio"] else "no audio track")
