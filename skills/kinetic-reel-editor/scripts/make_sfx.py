#!/usr/bin/env python3
"""Synthesise the sound kit (assets/sfx/*.wav). Original synthesis, no samples, so it is
free to use commercially. Shapes were measured from the reference edit.
Run again only if you want to change a sound; the WAVs ship with the skill."""
import os, sys
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, fftconvolve

R = 48000
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "assets", "sfx")
rng = np.random.default_rng(7)
n_ = lambda s: int(s * R)
T = lambda s: np.arange(n_(s)) / R

def filt(x, kind, f, order=2):
    return sosfilt(butter(order, f, kind, fs=R, output="sos"), x)

def sweep(f_pts, dur):
    """sine following log-interpolated (time, hz) points"""
    t = T(dur); ts, fs = zip(*f_pts)
    f = np.exp(np.interp(t, ts, np.log(fs)))
    return np.sin(2 * np.pi * np.cumsum(f) / R)

def env(pts, dur):
    ts, v = zip(*pts)
    return np.interp(T(dur), ts, v)

def noise(dur, pink=False):
    x = rng.standard_normal(n_(dur))
    if pink:
        X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / R); f[0] = f[1]
        x = np.fft.irfft(X / np.sqrt(f), len(x)); x /= np.abs(x).max() / 3
    return x

def room(x, wet=.12, dur=.25, hp=300):
    t = T(dur)
    irL = filt(rng.standard_normal(len(t)) * np.exp(-t * 26), "highpass", hp)
    irR = filt(rng.standard_normal(len(t)) * np.exp(-t * 26), "highpass", hp)
    pad = np.concatenate([x, np.zeros(len(t))])
    out = []
    for ir in (irL, irR):
        w = fftconvolve(pad, ir)[: len(pad)]
        w *= np.abs(x).max() / (np.abs(w).max() + 1e-9)
        out.append(pad + wet * w)
    return np.stack(out, 1)

def swept_noise(dur, cut, lo=0, pink=True, seg=512):
    """noise through a low-pass whose cutoff follows cut(t) - done by STFT masking"""
    x = noise(dur, pink); L = 2048; H = 512
    x = np.concatenate([x, np.zeros(L)]); w = np.hanning(L); y = np.zeros(len(x))
    f = np.fft.rfftfreq(L, 1 / R)
    for i in range(0, len(x) - L, H):
        c = cut(min(i / R, dur)); g = 1 / (1 + (f / c) ** 4)
        if lo: g *= 1 / (1 + (lo / np.maximum(f, 1)) ** 4)
        y[i:i + L] += np.fft.irfft(np.fft.rfft(x[i:i + L] * w) * g, L) * w
    return y[: n_(dur)] / 1.5

def save(name, x, peak_db):
    x = np.asarray(x, float)
    if x.ndim == 1: x = np.stack([x, x], 1)
    x = x / (np.abs(x).max() + 1e-9) * 10 ** (peak_db / 20)
    k = min(n_(.004), len(x)); x[-k:] *= np.linspace(1, 0, k)[:, None]
    wavfile.write(os.path.join(OUT, name + ".wav"), R, (x * 32767).astype(np.int16))

os.makedirs(OUT, exist_ok=True)

# tap: the hero-word hit. 1 kHz -> 50 Hz in 40 ms, short sub tail
def tap(top=1000, sub=52, d=.16):
    s = sweep([(0, top), (.012, top * .55), (.028, 160), (.045, sub), (d, sub * .85)], d)
    e = env([(0, 0), (.002, 1), (.035, .9), (.07, .55), (.12, .16), (d, 0)], d)
    c = filt(noise(d), "bandpass", [900, 4200]) * env([(0, 0), (.001, .5), (.006, .12), (.016, 0), (d, 0)], d)
    return s * e + .35 * c
save("tap", room(tap(), .10), -5)
save("tap_soft", room(tap(820, 60, .13), .08), -7)

# tick: UI step / selector move. 2-4 kHz body falling to 80 Hz in 20 ms
d = .09
tick = sweep([(0, 2600), (.006, 1100), (.018, 220), (d, 90)], d) * env([(0, 0), (.001, 1), (.012, .6), (.03, .12), (d, 0)], d)
tick += .5 * filt(noise(d), "bandpass", [1500, 6000]) * env([(0, 0), (.0008, 1), (.006, .15), (.012, 0), (d, 0)], d)
save("tick", room(tick, .08), -7)

# glint: object pop. 10k -> 8k -> 6k grains, then 800 Hz and 330 Hz body
d = .30; g = np.zeros(n_(d))
for t0, f, a, l in [(.000, 10000, .55, .014), (.030, 8000, .50, .014), (.037, 6200, .50, .016),
                    (.062, 850, .75, .030), (.078, 335, .70, .050), (.180, 1150, .18, .02)]:
    t = T(l * 4); i = n_(t0); y = np.sin(2 * np.pi * f * t) * np.exp(-t / l * 2.2) * np.minimum(1, t / .0015)
    g[i:i + len(y)] += a * y[: len(g) - i]
save("glint", room(g, .22, .35), -11)

# whoosh: orb wipe / panel slide. low rumble that opens to ~600 Hz at the peak, 0.38 s in
d = .85; pk = .38
bell = lambda t, w1=.13, w2=.16: np.where(t < pk, np.exp(-((t - pk) / w1) ** 2 / 2), np.exp(-((t - pk) / w2) ** 2 / 2))
low = swept_noise(d, lambda t: 90 + 900 * float(bell(np.array(t))), lo=28)
air = swept_noise(d, lambda t: 400 + 5200 * float(bell(np.array(t))), lo=350)
sub = sweep([(0, 38), (pk, 74), (d, 34)], d)
w = low * 1.0 + .22 * air + .30 * sub
save("whoosh", room(w * bell(T(d)), .10, .3), -5)

# air: light-leak transition. broadband, longer, brighter
d = 1.05; pk = .45
b2 = lambda t: np.where(t < pk, np.exp(-((t - pk) / .19) ** 2 / 2), np.exp(-((t - pk) / .24) ** 2 / 2))
L_ = swept_noise(d, lambda t: 300 + 9000 * float(b2(np.array(t))), lo=60); R_ = swept_noise(d, lambda t: 300 + 9000 * float(b2(np.array(t))), lo=60)
pan = np.clip((T(d) - .1) / .8, 0, 1)
sh = sweep([(0, 1400), (pk, 3000), (d, 2600)], d) * .03
save("air", np.stack([(L_ + sh) * (1.15 - .5 * pan), (R_ + sh) * (.65 + .5 * pan)], 1) * b2(T(d))[:, None], -4)

# riser: tension while a selector roams (330 Hz pulse + 1 kHz edge)
d = 1.0; t = T(d)
rz = (np.sin(2 * np.pi * 330 * t) * (.75 + .25 * np.sin(2 * np.pi * 7 * t)) + .3 * np.sin(2 * np.pi * 990 * t) + .12 * np.sin(2 * np.pi * 1980 * t)) * (t / d) ** 1.6
rz += .25 * swept_noise(d, lambda t: 300 + 5000 * (t / d) ** 2, lo=200) * (t / d) ** 2
rz *= env([(0, 0), (.02, 1), (d - .02, 1), (d, 0)], d)
save("riser", room(rz, .15), -10)

# reject / accept: grid verdicts
d = .42
rj = sum(sweep([(0, f), (d, f * .93)], d) * a for f, a in [(196, .8), (207, .6), (392, .25)])
rj = np.tanh(rj * 1.6) * env([(0, 0), (.004, 1), (.11, .8), (.13, .05), (.15, .9), (.30, .5), (d, 0)], d)
z = tap(700, 48, .2); rj[: len(z)] += z * .8
save("reject", room(filt(rj, "lowpass", 3800), .12), -6)
d = .55; ac = np.zeros(n_(d))
for t0, f in [(0, 784), (.075, 1175)]:
    t = T(.42); i = n_(t0); y = (np.sin(2 * np.pi * f * t) + .25 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t * 20)) * np.exp(-t * 9) * np.minimum(1, t / .003)
    ac[i:i + len(y)] += y[: len(ac) - i]
save("accept", room(ac, .2, .4), -8)

# scan: digital shimmer for blueprint / scan-line reveal (7-10 kHz grains)
d = .75; sc = np.zeros(n_(d))
for k in range(26):
    i = n_(.02 + k * .026); l = n_(.02); f = rng.uniform(5200, 9800)
    y = np.sin(2 * np.pi * f * np.arange(l) / R) * np.hanning(l) * (.4 + .6 * rng.random()); sc[i:i + l] += y[: len(sc) - i]
sc = sc * env([(0, .3), (.4, 1), (d, .1)], d) + .5 * swept_noise(d, lambda t: 500 + 3000 * t / .75, lo=200) * env([(0, 0), (.4, 1), (d, 0)], d)
save("scan", room(sc, .25, .35, 2000), -13)

# dust: particle disintegration
d = .8; du = filt(noise(d), "bandpass", [2500, 9000]) * (rng.random(n_(d)) > .985).astype(float)
du = fftconvolve(du, np.exp(-T(.01) * 500))[: n_(d)] * env([(0, 0), (.15, 1), (.45, .6), (d, 0)], d)
du = du / np.abs(du).max() + .3 * swept_noise(d, lambda t: 5000 - 4000 * t, lo=900) * env([(0, 0), (.2, 1), (d, 0)], d)
save("dust", room(du, .2), -14)

# impact: opening hit
d = .7
im = sweep([(0, 220), (.03, 90), (.12, 48), (d, 38)], d) * env([(0, 0), (.003, 1), (.09, .85), (.3, .3), (d, 0)], d)
im += .5 * swept_noise(d, lambda t: 9000 * np.exp(-t * 9) + 200, lo=60) * env([(0, 0), (.004, 1), (.12, .35), (d, 0)], d)
save("impact", room(im, .18, .5), -4)

# bubble: likes / reactions / message icon
d = .12
save("bubble", room(sweep([(0, 420), (.05, 980), (d, 1250)], d) * env([(0, 0), (.006, 1), (.04, .7), (d, 0)], d), .1), -11)
# creak-free swing: tag drop = soft whoosh + tap
d = .5; pk = .16
sw = swept_noise(d, lambda t: 200 + 2600 * float(np.exp(-((t - pk) / .08) ** 2 / 2)), lo=120) * np.exp(-((T(d) - pk) / .08) ** 2 / 2)
z = tap(900, 58, .16); sw[n_(.20):n_(.20) + len(z)] += z * 1.4
save("drop", room(sw, .12), -6)
print("sfx:", sorted(os.listdir(OUT)))

# ---------------------------------------------------------------- style kits (neon, glow, canvas, studio)
def tone(f, d, dec, a=1.0, harm=(1,)): t = T(d); return a * sum(h * np.sin(2 * np.pi * f * (k + 1) * t) for k, h in enumerate(harm)) * np.exp(-t * dec) * np.minimum(1, t / .002)
def put(buf, x, t0): i = n_(t0); n = min(len(x), len(buf) - i); buf[i:i + n] += x[:n]; return buf
# blip: one UI row appears (6 kHz ping, 8 ms)
save("blip", room(put(tone(6000, .09, 75, .8), .25 * filt(noise(.03), "highpass", 3000) * np.exp(-T(.03) * 260), 0), .18, .25, 2500), -15)
# arp: glowing word. three rising notes that ring (330, 495, 735 Hz)
a = np.zeros(n_(.75))
for i, (f, g_) in enumerate(((330, .8), (495, .9), (735, 1))): put(a, tone(f, .55, 5.5 if i == 2 else 9, g_, (1, .22, .06)), i * .072)
save("arp", room(a, .28, .5), -11)
# type: soft key. three takes so a sentence never machine-guns
for i, (lo, hi, th) in enumerate(((1600, 7000, 190), (2100, 8500, 160), (1300, 5600, 220))):
    d = .06; x = filt(noise(d), "bandpass", [lo, hi]) * np.exp(-T(d) * 150); put(x, .7 * filt(noise(.03), "bandpass", [lo, hi]) * np.exp(-T(.03) * 260), .022); x += .3 * np.sin(2 * np.pi * th * T(d)) * np.exp(-T(d) * 120)
    save(f"type{i+1}", room(x, .08, .12), -13)
# flick: a scattered word lights up (5-14 kHz puff)
d = .1; save("flick", room(filt(noise(d), "bandpass", [5000, 14000]) * env([(0, 0), (.006, 1), (.022, .35), (d, 0)], d), .15, .2, 2000), -17)
# click: thin double edge
d = .05; save("click", room(filt(noise(d), "highpass", 3500) * np.exp(-T(d) * 210) + .25 * tone(2400, d, 120), .06, .1), -13)
# bloop: a box or badge swings in (rising sine)
d = .16; save("bloop", room(sweep([(0, 360), (.05, 620), (.11, 980), (d, 1080)], d) * env([(0, 0), (.01, 1), (.09, .7), (d, 0)], d), .14, .25), -11)
# whip: spinning cut. dense mid noise that swells and tears
d = .8; pk = .34; b3 = lambda t: np.where(t < pk, np.exp(-((t - pk) / .12) ** 2 / 2), np.exp(-((t - pk) / .15) ** 2 / 2))
w1 = swept_noise(d, lambda t: 300 + 3800 * float(b3(np.array(t))), lo=90); fl = 1 + .35 * np.sin(2 * np.pi * 23 * T(d)); pan = 1 / (1 + np.exp(-(T(d) - pk) * 16))
save("whip", np.stack([w1 * fl * (1.2 - .8 * pan), w1 * (2 - fl) * (.4 + .8 * pan)], 1) * b3(T(d))[:, None], -4)
# zip: quick rise (240 Hz to 1 kHz in 50 ms)
d = .09; save("zip", room(sweep([(0, 240), (.018, 480), (.045, 900), (d, 1020)], d) * env([(0, 0), (.004, 1), (.05, .8), (d, 0)], d), .12, .2), -7)
# climb: five bubbles stepping up
d = .5; c = np.zeros(n_(d))
for i in range(5): u_ = .07; f = 430 * 1.11 ** i; put(c, sweep([(0, f * .7), (.02, f), (u_, f * 1.22)], u_) * env([(0, 0), (.006, 1), (.04, .6), (u_, 0)], u_), i * .06)
save("climb", room(c, .18, .3), -9)
# ratchet: camera travelling across the canvas
d = .5; c = np.zeros(n_(d))
for i in range(10): put(c, filt(noise(.018), "bandpass", [2600, 12000]) * np.exp(-T(.018) * 280) * (.5 + .5 * np.sin(np.pi * i / 9)), i * .048)
save("ratchet", room(c, .1, .15), -14)
# bell: a tile or chapter lands (two-note chord, metallic partials)
d = 1.1; c = np.zeros(n_(d))
for f, t0, g_ in ((523, 0, .9), (784, .0, .5), (698, .075, 1), (1396, .075, .35)): put(c, tone(f, .9, 5.2, g_, (1, .0, .16, .05)), t0)
save("bell", room(c, .3, .6), -13)
# swish: cloth-like slide of a card
d = .45; sw2 = swept_noise(d, lambda t: 900 + 9000 * float(np.exp(-((t - .17) / .09) ** 2 / 2)), lo=500, pink=False) * np.exp(-((T(d) - .17) / .085) ** 2 / 2); save("swish", room(sw2, .12), -12)
# flutter: defocus cut (three shutter-like grains falling 6k to 1k)
d = .16; c = np.zeros(n_(d))
for t0, hi, g_ in ((.0, 9000, .7), (.035, 6000, 1), (.082, 3400, .6)): x = .034; y = filt(noise(x), "bandpass", [900, hi]) * np.hanning(n_(x)); put(c, (y + .5 * sweep([(0, hi * .4), (x, 1000)], x) * np.hanning(n_(x))) * g_, t0)
save("flutter", room(c, .12, .2), -10)
# clack: a layer lands on the desk
d = .3; c = np.zeros(n_(d)); [put(c, tone(f, .12, 48, g_), .0) for f, g_ in ((5200, .30), (7300, .22), (9800, .15))]; put(c, sweep([(0, 5600), (.02, 3900)], .03) * np.exp(-T(.03) * 120) * .4, 0); put(c, sweep([(0, 150), (.05, 62), (.14, 55)], .14) * np.exp(-T(.14) * 22) * .9, 0)
save("clack", room(c, .16, .25), -10)
# scribble: marker drawing a line
d = .7; m_ = filt(noise(d), "bandpass", [700, 3600]); m_ *= (.45 + .55 * np.abs(np.sin(2 * np.pi * 7.5 * T(d)))) * env([(0, 0), (.04, 1), (.6, .8), (d, 0)], d); save("scribble", room(m_, .06, .1), -17)
# riseboom: chapter change. swell, hit, long low tail
d = 1.7; h = .62; c = np.zeros(n_(d)); r_ = swept_noise(h, lambda t: 120 + 2600 * (t / h) ** 2.4, lo=50) * (T(h) / h) ** 2.2; put(c, r_, 0); put(c, sweep([(0, 190), (.05, 80), (.2, 50), (1.05, 42)], 1.05) * np.exp(-T(1.05) * 3.4) * 1.5, h - .01)
save("riseboom", room(c, .16, .5), -6)
print("style kits:", len(os.listdir(OUT)), "sounds in total")
