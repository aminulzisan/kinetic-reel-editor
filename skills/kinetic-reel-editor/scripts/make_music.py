#!/usr/bin/env python3
"""Compose the two bundled music beds (112 BPM, seamless loops). Original, royalty-free.
soft  = plucked keys + pad only (for the first, tense part)
drive = the same harmony with kick, hat and bass (for the pay-off / CTA part)"""
import os, sys
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, fftconvolve
R = 48000; BPM = 112; B = 60 / BPM; BARS = 8
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "assets", "music")
N = int(round(BARS * 4 * B * R)); rng = np.random.default_rng(3)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
f_ = lambda x, k, f: sosfilt(butter(2, f, k, fs=R, output="sos"), x)
def add(buf, x, t, g=1.0, pan=0.0):
    i = int(t * R) % N; idx = (i + np.arange(len(x))) % N
    np.add.at(buf[:, 0], idx, x * g * np.sqrt((1 - pan) / 2) * 1.414); np.add.at(buf[:, 1], idx, x * g * np.sqrt((1 + pan) / 2) * 1.414)
def key(m, d=1.1):
    t = np.arange(int(d * R)) / R; f = hz(m)
    x = np.sin(2*np.pi*f*t + 1.1*np.sin(2*np.pi*f*2*t)*np.exp(-t*9)) * np.exp(-t*4.2) + .18*np.sin(2*np.pi*f*4*t)*np.exp(-t*16)
    return x * np.minimum(1, t / .004)
def pad(ms, d):
    t = np.arange(int(d * R)) / R; x = sum(np.sin(2*np.pi*hz(m)*(1+dt)*t + ph) for m in ms for dt, ph in ((.0012, 0), (-.0013, 1.7)))
    return x / len(ms) * np.minimum(1, t / .5) * np.minimum(1, (d - t) / .5)
# Am9 - Fmaj9 - C(add9) - G6
CH = [(45, [57, 64, 67, 71]), (41, [57, 60, 64, 67]), (48, [55, 62, 64, 67]), (43, [55, 59, 62, 64])]
soft = np.zeros((N, 2)); drums = np.zeros((N, 2))
for bar in range(BARS):
    root, ch = CH[(bar // 2) % 4]; t0 = bar * 4 * B
    if bar % 2 == 0: add(soft, pad([root + 12] + ch, 8 * B + .5), t0, .10)
    for k, (beat, i, o) in enumerate([(0, 0, 12), (.75, 2, 12), (1.5, 1, 12), (2.25, 3, 12), (3, 2, 12), (3.5, 1, 24)]):
        if bar % 4 == 3 and k == 5: i = 3
        add(soft, key(ch[i] + o), t0 + beat * B, .17 * (1 if k in (0, 3) else .7), [-.35, .3, -.15, .4, 0, .2][k])
    for beat in range(4):
        t = np.arange(int(.28 * R)) / R
        kick = np.sin(2*np.pi*np.cumsum(46 + 120*np.exp(-t*38))/R) * np.exp(-t*11)
        if beat in (0, 2): add(drums, kick, t0 + beat * B, .62)
        if beat in (1, 3):
            th = np.arange(int(.16 * R)) / R; cl = f_(rng.standard_normal(len(th)), "bandpass", [1100, 5200]) * np.exp(-th * 30)
            add(drums, cl, t0 + beat * B, .10, .08)
        for h in (0, .5):
            th = np.arange(int(.05 * R)) / R
            add(drums, f_(rng.standard_normal(len(th)), "highpass", 8000) * np.exp(-th * (110 if h == 0 else 70)), t0 + (beat + h) * B, .05 if h else .025, .25)
    for beat, l in ((0, .9), (1.5, .4), (2.5, .8)):
        t = np.arange(int(l * B * 1.6 * R)) / R
        b = np.tanh(1.5*np.sin(2*np.pi*hz(root)*t)) * np.exp(-t*3.2) * np.minimum(1, t/.006) * np.minimum(1, (t[-1]-t)/.03)
        add(drums, b, t0 + beat * B, .20)
t = np.arange(int(.9 * R)) / R; ir = rng.standard_normal((len(t), 2)) * np.exp(-t * 5)[:, None]
wet = np.stack([np.fft.irfft(np.fft.rfft(soft[:, c]) * np.fft.rfft(f_(ir[:, c], "highpass", 350), N), N) for c in (0, 1)], 1)
soft += .10 * wet / np.abs(wet).max()
os.makedirs(OUT, exist_ok=True)
for name, x in (("soft", soft), ("drive", soft * .85 + drums)):
    x = np.tanh(x / np.abs(x).max() * 1.1) * .7
    wavfile.write(os.path.join(OUT, name + ".wav"), R, (x * 32767).astype(np.int16))
    os.system(f'ffmpeg -v error -y -i "{OUT}/{name}.wav" -c:a flac -compression_level 8 "{OUT}/{name}.flac" && rm "{OUT}/{name}.wav"')
print("music:", os.listdir(OUT), "loop", round(N / R, 3), "s")

# ---------------------------------------------------------------- beds for the style packs: <style>_a (light) and <style>_b (full)
class Bed:
    def __init__(s, bpm, bars=8): s.B = 60 / bpm; s.bars = bars; s.N = int(round(bars * 4 * s.B * R)); s.L = {}
    def put(s, layer, x, beat, g=1.0, pan=0.0):
        b = s.L.setdefault(layer, np.zeros((s.N, 2))); i = int(beat * s.B * R) % s.N; idx = (i + np.arange(len(x))) % s.N
        np.add.at(b[:, 0], idx, x * g * np.sqrt((1 - pan) / 2) * 1.414); np.add.at(b[:, 1], idx, x * g * np.sqrt((1 + pan) / 2) * 1.414)
    def reverb(s, layer, amt, d=1.1, hp=350):
        x = s.L[layer]; t = np.arange(int(d * R)) / R; ir = rng.standard_normal((len(t), 2)) * np.exp(-t * 6 / d)[:, None]
        w = np.stack([np.fft.irfft(np.fft.rfft(x[:, c]) * np.fft.rfft(f_(ir[:, c], "highpass", hp), s.N), s.N) for c in (0, 1)], 1); s.L[layer] = x + amt * w / (np.abs(w).max() + 1e-9) * np.abs(x).max()
    def duck(s, layer, beats, depth=.6, d=.28):
        e = np.ones(s.N); t = np.arange(int(d * R)) / R; c = 1 - depth * (1 - t / d) ** 1.6
        for b in beats: i = int(b * s.B * R) % s.N; idx = (i + np.arange(len(c))) % s.N; e[idx] = np.minimum(e[idx], c)
        s.L[layer] *= e[:, None]
    def save(s, name, mix):
        x = sum(s.L[k] * g for k, g in mix.items()); x = np.tanh(x / np.abs(x).max() * 1.15) * .72; p = os.path.join(OUT, name)
        wavfile.write(p + ".wav", R, (x * 32767).astype(np.int16)); os.system(f'ffmpeg -v error -y -i "{p}.wav" -c:a libvorbis -q:a 6 "{p}.ogg" && rm "{p}.wav"')
def T_(d): return np.arange(int(d * R)) / R
def kick(d=.3, lo=46, hi=130, dec=10): t = T_(d); return np.sin(2*np.pi*np.cumsum(lo + hi*np.exp(-t*36))/R) * np.exp(-t*dec) * np.minimum(1, (d - t) / .02)
def nz(d, k, f, dec): t = T_(d); return f_(rng.standard_normal(len(t)), k, f) * np.exp(-t * dec)
def snare(): x = nz(.2, "bandpass", [900, 9000], 24); t = T_(.2); return x * .7 + .6 * np.sin(2*np.pi*190*t) * np.exp(-t*30)
def clap(): x = np.zeros(int(.22 * R)); [x.__setitem__(slice(int(o*R), int(o*R)+int(.16*R)), x[int(o*R):int(o*R)+int(.16*R)] + nz(.16, "bandpass", [1000, 6500], q)) for o, q in ((0, 90), (.011, 90), (.023, 26))]; return x
def hat(dec=90): return nz(.06, "highpass", 8500, dec)
def sub(m, d, drive=1.6, dec=1.6, glide=0): t = T_(d); f = hz(m) * 2 ** (glide / 12 * np.exp(-t * 14)); return np.tanh(drive * np.sin(2*np.pi*np.cumsum(f)/R)) * np.exp(-t*dec) * np.minimum(1, t/.006) * np.minimum(1, (d - t)/.03)
def rhodes(m, d=1.6): t = T_(d); f = hz(m); return (np.sin(2*np.pi*f*t + .9*np.sin(2*np.pi*f*t)*np.exp(-t*3)) + .22*np.sin(2*np.pi*f*7*t)*np.exp(-t*22)) * np.exp(-t*2.1) * np.minimum(1, t/.006) * np.minimum(1, (d - t)/.05)
def pluck(m, d=.6, br=6): t = T_(d); f = hz(m); return sum(np.sin(2*np.pi*f*k*t) / k ** 1.3 * np.exp(-t*(5 + k*br)) for k in range(1, 7)) * np.minimum(1, t/.002)
def mallet(m, d=.7): t = T_(d); f = hz(m); return (np.sin(2*np.pi*f*t)*np.exp(-t*7) + .35*np.sin(2*np.pi*f*3.93*t)*np.exp(-t*26)) * np.minimum(1, t/.002)
def piano(m, d=2.4): t = T_(d); f = hz(m); return sum(np.sin(2*np.pi*f*k*np.sqrt(1 + .0004*k*k)*t) / k ** 1.5 * np.exp(-t*(1.4 + k*.9)) for k in range(1, 9)) * np.minimum(1, t/.003) * np.minimum(1, (d - t)/.05)
def stab(ms, d=.22): t = T_(d); return sum(np.sign(np.sin(2*np.pi*hz(m)*t)) * .5 + np.sin(2*np.pi*hz(m)*t) for m in ms) / len(ms) * np.exp(-t*16) * np.minimum(1, t/.002)
# aqua: 110, bright glassy plucks, clean and optimistic. Fmaj9 C(add9) G6 Am7
b = Bed(110)
for bar, (r, ch) in enumerate([(41, [60, 64, 67, 69]), (48, [60, 62, 67, 71]), (43, [59, 62, 67, 69]), (45, [60, 64, 67, 72])] * 2):
    o = bar * 4; b.put("pad", pad([r + 12] + ch, 4 * b.B + .6), o, .11)
    for k, (bt, i) in enumerate(((0, 0), (.5, 2), (1, 3), (1.75, 1), (2.5, 2), (3, 3), (3.5, 1))): b.put("plk", pluck(ch[(i + bar // 4) % 4] + 12, .7, 4), o + bt, .15 * (1 if k in (0, 4) else .7), [-.4, .35, -.1, .45, -.3, .15, 0][k])
    for bt, i in ((0, 3), (1.5, 2), (2.75, 3)): b.put("mal", mallet(ch[i] + 24, .8), o + bt, .06, .3 if bt else -.3)
    for bt in range(4):
        b.put("kick", kick(.28, 48, 120, 12), o + bt, .52 if bt in (0, 2) else .34); b.put("hat", hat(80), o + bt + .5, .045, .25)
        if bt in (1, 3): b.put("clap", clap(), o + bt, .085, -.08)
    for bt, d in ((0, .9), (1.5, .4), (2.5, .8)): b.put("bass", sub(r, d * b.B * 1.4, 1.4, 2.2), o + bt, .20)
b.reverb("plk", .16); b.reverb("mal", .22, 1.4); b.duck("pad", range(32), .45); b.save("aqua_a", {"plk": 1, "pad": 1, "mal": 1, "hat": .5}); b.save("aqua_b", {"plk": .95, "pad": .85, "mal": 1, "kick": .85, "hat": 1, "clap": 1, "bass": .85})
# neon: 120, warm keys, soft four-on-the-floor. Dm9 Bbmaj7 F C
b = Bed(120)
for bar in range(8):
    root, ch = [(38, [53, 57, 60, 64]), (34, [53, 57, 58, 62]), (41, [53, 57, 60, 67]), (36, [52, 55, 60, 62])][(bar // 2) % 4]; o = bar * 4
    for k, m in enumerate(ch):
        b.put("keys", rhodes(m, 2.6), o + k * .03, .17, [-.3, .3, -.1, .15][k]); b.put("keys", rhodes(m, 1.1), o + 2.5 + k * .02, .10, [.3, -.3, .1, -.15][k])
    if bar % 2 == 0: b.put("pad", pad([root + 12] + ch, 8 * b.B + .4), o, .2)
    for k in range(4): b.put("kick", kick(.3, 48, 110, 11), o + k, .62)
    for k in range(8): b.put("hat", hat(120 if k % 2 == 0 else 60), o + k * .5, .03 if k % 2 == 0 else .07, .2)
    for k in (1, 3): b.put("clap", clap(), o + k, .16)
    for k, l in ((0, .9), (1.5, .45), (2, .45), (3.5, .45)): b.put("bass", sub(root, l * b.B * 1.4, 1.4, 2.4), o + k, .3)
    for k in range(16): b.put("arp", pluck(ch[[0, 2, 1, 3][k % 4]] + 12, .35, 9), o + k * .25, .05 * (1 if k % 4 == 0 else .7), .5 * np.sin(k))
b.reverb("keys", .16); b.reverb("arp", .3); b.duck("pad", range(32), .7); b.duck("bass", range(32), .5, .16)
b.save("neon_a", {"keys": 1, "pad": .9, "kick": .55}); b.save("neon_b", {"keys": .85, "pad": .8, "kick": .9, "hat": 1, "clap": 1, "bass": .8, "arp": 1})
# glow: 100, bright vlog bounce with an 808. C Am F G
b = Bed(100)
for bar in range(8):
    root, ch = [(36, [60, 64, 67, 71]), (33, [60, 64, 69, 72]), (29, [60, 65, 69, 72]), (31, [59, 62, 67, 74])][bar % 4]; o = bar * 4
    for k, i in ((0, 0), (.75, 2), (1.5, 1), (2, 3), (2.75, 2), (3.5, 1)): b.put("mal", mallet(ch[i] + 12), o + k, .22, [-.4, .4, 0, .3][i]); b.put("mal", pluck(ch[i], .4), o + k, .07)
    b.put("pad", pad(ch, 4 * b.B + .3), o, .12)
    for k in (0, 1.75, 2.5): b.put("kick", kick(.26, 50, 160, 13), o + k, .75)
    for k, l, g in ((0, 1.5, 0), (1.75, .7, 0), (2.5, 1.3, 12 if bar % 4 == 3 else 0)): b.put("808", sub(root, l * b.B, 2.4, 1.2, g), o + k, .4)
    b.put("sn", snare() , o + 2, .30); b.put("sn", clap(), o + 2, .2)
    for k in range(8): b.put("hat", hat(100), o + k * .5, .07 if k % 2 else .10, .15)
    if bar % 2: [b.put("hat", hat(150), o + 3.5 + k / 6 * .5, .04 + .012 * k, -.2) for k in range(6)]
    for k in (.0, 1, 2, 3): b.put("snap", nz(.05, "bandpass", [1800, 5200], 90), o + k + .0, .10 if k % 2 else .0, -.2)
b.reverb("mal", .16); b.save("glow_a", {"mal": 1, "pad": .8, "snap": 1, "808": .35}); b.save("glow_b", {"mal": .8, "pad": .7, "kick": .9, "808": .95, "sn": 1, "hat": 1})
# canvas: 113, playful and punchy, off-beat stabs. Em G A C
b = Bed(113)
for bar in range(8):
    root, ch = [(40, [64, 67, 71]), (43, [62, 67, 71]), (45, [64, 69, 73]), (36, [64, 67, 72])][bar % 4]; o = bar * 4
    for k in (.5, 1.5, 2.5, 3.25, 3.5): b.put("stab", stab(ch), o + k, .13, .25 * (-1) ** int(k * 2))
    for k, m in ((0, 0), (.5, 12), (1, 0), (1.75, 7), (2, 0), (2.5, 12), (3, 0), (3.5, 10)): b.put("bass", sub(root + m, .42 * b.B, 2.2, 5), o + k, .36)
    for k in (0, 1.5, 2, 3.75): b.put("kick", kick(.24, 52, 150, 15), o + k, .7 if k in (0, 2) else .4)
    for k in (1, 3): b.put("sn", snare(), o + k, .36)
    for k in range(16): b.put("hat", hat(140 if k % 4 != 2 else 50), o + k * .25, .035 if k % 4 != 2 else .09, .2)
    for k, i in ((0, 0), (1.5, 2), (3, 1)): b.put("lead", mallet(ch[i] + 12, .4), o + k, .16, .3)
b.reverb("stab", .10, .6); b.reverb("lead", .2); b.save("canvas_a", {"stab": .7, "bass": .55, "hat": 1, "lead": 1}); b.save("canvas_b", {"stab": 1, "bass": .85, "kick": .9, "sn": 1, "hat": 1, "lead": .8})
# studio: 96, sparse piano over a deep bass. Cm Ab Eb Bb
b = Bed(96)
for bar in range(8):
    root, ch = [(36, [60, 63, 67, 70]), (32, [60, 63, 68, 70]), (39, [58, 63, 67, 70]), (34, [58, 62, 65, 72])][(bar // 2) % 4]; o = bar * 4
    for k, i in (((0, 0), (0, 2), (1.5, 1), (3, 3)) if bar % 2 == 0 else ((.5, 2), (2, 3), (3.5, 1))): b.put("pno", piano(ch[i]), o + k, .2, [-.25, .1, .3, -.1][i])
    for k, l in ((0, 1.7), (2.5, 1.2)): b.put("bass", sub(root - (0 if root > 33 else 0), l * b.B, 1.9, 1.0), o + k, .42)
    if bar % 2 == 0: b.put("pad", pad([root + 12] + ch, 8 * b.B + .4), o, .14)
    for k in (0, 2.5): b.put("kick", kick(.34, 42, 95, 9), o + k, .72)
    for k in (1, 3): b.put("rim", nz(.05, "bandpass", [1500, 7000], 130), o + k, .22, .15); b.put("rim", clap(), o + k, .12)
    for k in range(8): b.put("shk", nz(.08, "bandpass", [6000, 13000], 45), o + k * .5 + (.04 if k % 2 else 0), .05 if k % 2 else .025, -.25)
b.reverb("pno", .24, 1.6); b.reverb("rim", .1); b.save("studio_a", {"pno": 1, "bass": .75, "pad": 1}); b.save("studio_b", {"pno": .9, "bass": .95, "pad": .9, "kick": .85, "rim": 1, "shk": 1})
print("style beds:", sorted(f for f in os.listdir(OUT) if f.endswith(".ogg")))
