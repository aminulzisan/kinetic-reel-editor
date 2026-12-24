#!/usr/bin/env python3
"""Make the sound library (assets/sounds/*.ogg) that sounds.py picks from. Every sound is computed here from noise, sines and
resonances, with no recordings or samples, so it is original and free for commercial use. Run again only to change a sound."""
import os, subprocess, sys
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve, stft, istft
R = 48000; OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "sounds"); S = {}
def seed(n): global rng; rng = np.random.default_rng(n)
seed(1)
def T(d): return np.arange(int(d * R)) / R
def flt(x, kind, f, o=2): return sosfilt(butter(o, f, kind, fs=R, output="sos"), x, axis=0)
def curve(p, d, log=False): t, v = zip(*p); return np.exp(np.interp(T(d), t, np.log(v))) if log else np.interp(T(d), t, v)
def smooth(p, d): t, v = zip(*p); x = np.interp(T(d), t, v); k = np.hanning(int(.02 * R)); return np.convolve(np.pad(x, len(k), mode="edge"), k / k.sum(), "same")[len(k):-len(k)]
def tone(f, d, ph=0): f = f if isinstance(f, np.ndarray) else np.full(int(d * R), float(f)); return np.sin(2 * np.pi * np.cumsum(f) / R + ph)
def dec(d, tau, a=.001): t = T(d); return np.exp(-t / tau) * np.minimum(1, t / a)
def st(x, p=0): return x if x.ndim == 2 else np.stack([x * np.cos((p + 1) * np.pi / 4), x * np.sin((p + 1) * np.pi / 4)], 1) * 1.414
def pad(x, d): n = int(d * R); return np.concatenate([x, np.zeros((n - len(x),) + x.shape[1:])]) if len(x) < n else x[:n]
def mix(d, *L):
    """layers of (sound, start, level, pan)"""
    M = np.zeros((int(d * R), 2))
    for x, t, *g in L: x = st(x, g[1] if len(g) > 1 else 0); i = int(t * R); n = min(len(x), len(M) - i); M[i:i + n] += x[:n] * (g[0] if g else 1)
    return M
def space(x, wet=.18, d=.5, tau=.12, lo=350, hi=9000, pre=.008):
    """a small bright room, different on each side"""
    x = st(x); ir = rng.standard_normal((int(d * R), 2)) * np.exp(-T(d) / tau)[:, None]; ir = flt(flt(ir, "highpass", lo), "lowpass", hi); ir /= np.sqrt((ir ** 2).sum(0)); y = np.stack([fftconvolve(x[:, c], ir[:, c]) for c in (0, 1)], 1); z = np.zeros((len(y) + int(pre * R), 2)); z[:len(x)] = x; z[int(pre * R):] += y * wet * 1.6; return z
def sat(x, k=2): return np.tanh(x * k) / np.tanh(k)
def air(d, centre, width, level, pan=((0, 0), (1, 0)), res=0):
    """moving air: noise whose colour (centre in Hz, width in octaves), level and place change over time"""
    out = []; n = int(d * R)
    for c in (0, 1):
        f, t, Z = stft(rng.standard_normal(n + 4096), R, nperseg=1024, noverlap=768); at = lambda p, log=False: np.exp(np.interp(t, *zip(*[(a, np.log(b)) for a, b in p]))) if log else np.interp(t, *zip(*p))
        o = np.log2(np.maximum(f, 20)[:, None] / at(centre, True)[None]); w = at(width); g = np.exp(-.5 * (o / np.where(o > 0, w * .8, w)) ** 2)
        if res: g += res * np.exp(-.5 * (o / .09) ** 2)
        x = istft(Z * g / np.sqrt((g ** 2).mean(0) + 1e-5), R, nperseg=1024, noverlap=768)[1][:n]; out.append(pad(x, d))
    x = np.stack(out, 1); m = x.mean(1, keepdims=True); x = m * .75 + x * .5; p = curve([(a * d, b) for a, b in pan], d); x *= smooth(level, d)[:, None]; x[:, 0] *= np.cos((p + 1) * np.pi / 4) * 1.414; x[:, 1] *= np.sin((p + 1) * np.pi / 4) * 1.414; return x / (np.abs(x).max() + 1e-9)
def bump(peak, d, rise=2.2, fall=2.0): return [(t, (t / peak) ** rise if t < peak else max(0, 1 - (t - peak) / (d - peak)) ** fall) for t in np.linspace(0, d, 60)]
def save(name, x, top=.8): x = st(x); x = flt(x, "highpass", 25); n = min(len(x), int(.03 * R)); x[-n:] *= np.linspace(1, 0, n)[:, None]; e = np.abs(x).max(1); k = len(e) - np.argmax(e[::-1] > e.max() * .003); x = x[:k]; n = min(len(x), int(.012 * R)); x[-n:] *= np.linspace(1, 0, n)[:, None]; S[name] = x / np.abs(x).max() * top

# movement
def whoosh(name, d, peak, f, wid, pan, sub=0, res=0, wet=.14, s=0, **k):
    seed(s); x = air(d, [(0, f[0]), (peak, f[1]), (d, f[2])], [(0, wid), (d, wid)], bump(peak, d, **k), pan, res)
    if sub: x += st(tone(curve([(0, 45), (peak, 95), (d, 38)], d, True), d) * smooth(bump(peak + .03, d, 3, 1.6), d)) * sub
    save(name, space(x, wet, .6, .14))
whoosh("Soft Air Whoosh", .85, .38, (500, 2600, 700), 1.0, ((0, -.35), (1, .35)), s=2)
whoosh("Fast Air Whoosh", .62, .24, (450, 3800, 900), 1.1, ((0, .6), (1, -.6)), .15, s=3, rise=2.8)
whoosh("Deep Air Whoosh", 1.05, .46, (160, 780, 220), 1.2, ((0, -.3), (1, .3)), .5, s=4)
whoosh("Transition Whoosh", .70, .30, (300, 3000, 380), 1.0, ((0, -.8), (1, .8)), .4, .5, s=5, rise=3)
whoosh("Transition Swoosh", .66, .26, (900, 5200, 500), .9, ((0, .8), (1, -.8)), .25, .9, s=6, rise=2.6)
whoosh("Smooth Whoosh", .92, .42, (240, 1900, 420), 1.15, ((0, -.5), (1, .5)), .35, s=7)
whoosh("Bass Whoosh", 1.15, .62, (110, 620, 130), 1.3, ((0, 0), (1, 0)), .95, s=8, rise=3.2)
whoosh("Soft Air Swish", .42, .15, (1500, 6200, 2400), .85, ((0, -.4), (1, .4)), wet=.1, s=9)
whoosh("Quick Air Swish", .30, .10, (1800, 7600, 2600), .8, ((0, .5), (1, -.5)), wet=.1, s=10)
whoosh("Silk Swish", .50, .20, (2600, 5200, 3400), .7, ((0, -.2), (1, .5)), wet=.12, s=11, rise=1.6)
whoosh("Soft Wind Whoosh", 1.25, .55, (380, 1300, 420), .9, ((0, .4), (1, -.4)), .1, .35, wet=.2, s=12, rise=1.7)
seed(13); x = air(.34, [(0, 700), (.13, 6800), (.34, 900)], [(0, .8), (.34, .8)], bump(.13, .34, 3.4, 2.6), ((0, -.9), (1, .9)), .8); sn = flt(rng.standard_normal(int(.05 * R)), "bandpass", [1800, 9000]) * dec(.05, .007); save("Quick Whip Snap", space(mix(.5, (x, 0, .9), (sn / np.abs(sn).max(), .125, .8), (tone(curve([(0, 420), (.05, 120)], .09, True), .09) * dec(.09, .025), .127, .6)), .16))
seed(14); d = 1.5; x = air(d, [(0, 260), (1.3, 4600), (d, 5200)], [(0, .7), (1.3, 1.1), (d, 1)], [(0, 0), (.3, .06), (.9, .32), (1.32, 1), (1.42, .25), (d, 0)], ((0, -.3), (.9, .3)), .9); f = curve([(0, 90), (1.35, 720), (d, 760)], d, True); y = sum(tone(f * q, d, q) / (i + 1.5) for i, q in enumerate((1, 1.007, 1.5, 2.01))) * smooth([(0, 0), (.4, .08), (1.32, .55), (1.4, .1), (d, 0)], d); save("Sci-Fi Riser", space(mix(d, (x, 0, .8), (y, 0, .35)), .22))
seed(15); d = 1.35; x = air(d, [(0, 700), (1.2, 7000), (d, 7600)], [(0, .8), (d, .9)], [(0, 0), (.5, .12), (1.18, 1), (1.27, .15), (d, 0)], ((0, .4), (1, 0)), .4); save("Airy Riser", space(x, .25))

# pops and drops
def pop(f0, f1, rise, tau, d=.3, click=.15, h2=.12, s=20):
    seed(s); f = curve([(0, f0), (rise, f1), (d, f1 * 1.04)], d, True); x = tone(f, d) + h2 * tone(f * 2.02, d); x = x * dec(d, tau, .0012); c = flt(rng.standard_normal(int(.012 * R)), "bandpass", [2500, 9000]) * dec(.012, .0018); return mix(d, (x, 0, 1), (c / np.abs(c).max(), 0, click))
save("Crisp Single Pop", space(pop(390, 1050, .028, .026, click=.38), .07, .2, .04))
save("Crisp Bubble Pop", space(pop(520, 1480, .034, .024, click=.25, s=21), .09, .2, .05))
save("Soft Bubble Pop", space(pop(300, 640, .045, .038, click=.05, s=22), .08, .25, .05))
save("Soft Round Pop", space(pop(240, 470, .030, .040, click=.08, h2=.2, s=23), .06, .2, .04))
save("Quick Cork Pop", space(mix(.3, (pop(760, 380, .02, .030, click=.6, s=24), 0, 1), (tone(180, .1) * dec(.1, .02), 0, .5)), .10, .25, .05))
save("Single Bubble Pop", space(pop(440, 1180, .055, .030, click=.12, s=25), .10, .3, .06))
save("Water Drop Bloop", space(mix(.5, (pop(620, 980, .012, .016, click=.2, s=26), 0, .5), (pop(410, 1320, .085, .042, d=.4, click=0, s=27), .035, 1)), .22, .5, .10))
save("Bubble Pop Bloop", space(mix(.5, (pop(330, 900, .06, .035, s=28), 0, 1, -.2), (pop(480, 1250, .05, .03, s=29), .085, .6, .3)), .14, .35, .07))
save("Digital UI Bloop", space(mix(.45, (pop(520, 780, .05, .060, d=.35, click=.05, h2=.35, s=30), 0, 1), (pop(780, 1170, .05, .05, d=.35, click=0, h2=.3, s=31), .055, .55)), .14, .35, .08))
seed(32); L = []; t = 0
for i in range(9): f = 420 * 1.13 ** i * rng.uniform(.94, 1.06); L.append((pop(f, f * 2.3, .035, .022, click=.15, s=40 + i), t, .55 + .05 * i, rng.uniform(-.7, .7))); t += .075 - .003 * i
save("Rapid Bubble Pops", space(mix(1.0, *L), .13, .3, .06))

# clicks and taps
def modes(F, taus, d, amp=None): return sum((1 if amp is None else amp[i]) * tone(f, d, i) * dec(d, taus[i] if hasattr(taus, "__len__") else taus, .0004) for i, f in enumerate(F))
def tick(lo, hi, tau, d=.03): x = flt(rng.standard_normal(int(d * R)), "bandpass", [lo, hi]) * dec(d, tau, .0003); return x / np.abs(x).max()
def mouse(gap=.075, k=1, b=1): return mix(.2, (tick(1900 * b, 7800, .0022), 0, 1), (modes([2350 * b, 3900 * b], [.004, .003], .04) * .5, 0, .6), (modes([310], .006, .04), 0, .35), (tick(2600 * b, 9500, .0016), gap, .5 * k), (modes([3100 * b], .003, .03), gap, .22 * k))
seed(50); save("Crisp Mouse Click", space(mouse(), .05, .12, .025))
seed(51); save("Single Mouse Click", space(mouse(.06, .6, .8), .06, .12, .03))
seed(52); save("Soft UI Click", space(mix(.12, (modes([1150, 2300], [.009, .005], .08, [1, .35]), 0, 1), (tick(3000, 9000, .001), 0, .16)), .07, .15, .03))
seed(53); save("Snappy Wood Tap", space(mix(.25, (modes([610, 1490, 2380, 3620], [.022, .012, .007, .004], .2, [1, .55, .3, .2]), 0, 1), (tick(1500, 8000, .0012), 0, .5), (modes([165], .02, .1), 0, .5)), .12, .25, .05))
seed(54); save("Crisp Finger Snap", space(mix(.3, (tick(1300, 5200, .005, .06), 0, 1), (tick(2200, 9500, .0014), .004, .8), (modes([1750, 2620], [.010, .007], .09), .002, .45)), .30, .4, .09))
seed(55); L = []; t = 0
for i in range(13): L.append((mouse(.012, .3, rng.uniform(.95, 1.25)), t, .5 + .4 * np.sin(np.pi * i / 12), .3 * (-1) ** i)); t += .034 + .0016 * abs(i - 5) ** 1.3
save("Ratchet Clicks", space(mix(.8, *L), .07, .15, .03))

# hits
def boom(d, f0, f1, tau, drive, body=.35, crack=.25, s=60):
    seed(s); f = f1 + (f0 - f1) * np.exp(-T(d) / .045); x = sat(tone(f, d) * dec(d, tau, .002) * 1.15, drive); n = flt(rng.standard_normal(int(d * R)), "lowpass", 420, 3) * dec(d, tau * .35, .003); c = flt(rng.standard_normal(int(.08 * R)), "bandpass", [700, 5200]) * dec(.08, .012, .0006); return mix(d, (x, 0, 1), (n / np.abs(n).max(), 0, body), (c / np.abs(c).max(), 0, crack))
save("Cinematic Boom", space(boom(1.3, 150, 46, .34, 1.8), .16, 1.0, .28, 120, 3200))
save("Deep Sub Boom", space(boom(1.5, 105, 38, .42, 1.4, .25, .08, 61), .10, 1.0, .3, 100, 2000))
save("Heavy Impact", space(boom(1.2, 230, 52, .26, 3.0, .6, .6, 62), .26, 1.2, .32, 160, 5200))
save("Soft Boom", space(boom(1.0, 120, 50, .22, 1.3, .3, .12, 63), .14, .8, .22, 140, 2600))
seed(64); d = 1.25; f = curve([(0, 160), (.12, 108), (d, 33)], d, True); save("Deep Bass Drop", space(sat(tone(f, d) * smooth([(0, 0), (.02, 1), (.5, .8), (d, 0)], d), 1.9), .08, .6, .2, 90, 1800))
seed(65); d = .9; f = curve([(0, 130), (d, 40)], d, True); save("Sub Bass Drop", space(sat((tone(f, d) + .25 * tone(2 * f, d)) * smooth([(0, 0), (.015, 1), (.3, .7), (d, 0)], d), 1.5), .06, .5, .16, 90, 1800))
seed(66); w = air(.62, [(0, 260), (.5, 3200), (.62, 700)], [(0, 1), (.62, 1.1)], [(0, 0), (.25, .12), (.5, 1), (.54, .3), (.62, 0)], ((0, -.6), (.8, 0)), .3); save("Cinematic Hit", space(mix(2.1, (w, 0, .5), (boom(1.4, 190, 43, .40, 2.3, .5, .45, 67), .5, 1)), .24, 1.3, .36, 140, 4600))
seed(68); w = air(.5, [(0, 5200), (.42, 900), (.5, 700)], [(0, .9), (.5, 1)], [(0, 0), (.42, .8), (.5, 0)], ((0, .5), (.8, 0)), .5); ch = sum(tone(f, 1.3, i) * dec(1.3, .5, .004) / (1 + i * .4) for i, f in enumerate((110, 164.8, 220, 329.6, 440))); save("Reveal Hit", space(mix(2.0, (w, 0, .35), (boom(1.3, 170, 55, .3, 2, .4, .35, 69), .42, 1), (ch, .42, .12)), .3, 1.4, .4, 150, 5000))

# chimes
def bell(f, d=1.2, tau=.32, bright=1.0): return sum(a * tone(f * q, d, i) * dec(d, tau * u, .0015) for i, (q, a, u) in enumerate(((1, 1, 1), (2.0, .42 * bright, .62), (3.01, .24 * bright, .4), (4.2, .16 * bright, .26), (5.43, .10 * bright, .18))))
def soft(f, d=.9, tau=.22): return sum(a * tone(f * q, d) * dec(d, tau * u, .006) for q, a, u in ((1, 1, 1), (1.003, .6, 1), (2, .22, .6), (3, .06, .4)))
N = lambda n: 440 * 2 ** ((n - 69) / 12)
seed(70); save("Magic Sparkle", space(mix(1.3, *[(bell(N(n), .8, .12, .7), .036 * i, .62 - .045 * i, .8 * np.sin(i * 1.7)) for i, n in enumerate((88, 93, 95, 100, 97, 102, 105, 107))]), .34, .9, .24, 900, 12000))
seed(71); save("Soft Sparkle", space(mix(1.1, *[(soft(N(n), .5, .09), .055 * i, .7 - .08 * i, .6 * (-1) ** i) for i, n in enumerate((93, 97, 100, 105, 109))]), .36, .9, .24, 900, 11000))
seed(72); save("Soft Synth Chime", space(mix(1.2, (soft(N(76), 1, .28), 0, .7), (soft(N(83), 1, .26), .07, .55, .3), (soft(N(88), .9, .2), .14, .3, -.3)), .26, .9, .22))
seed(73); save("Success Chime Ding", space(mix(1.2, (bell(N(79), .5, .12, .6), 0, .6, -.15), (bell(N(86), 1.1, .30, .7), .105, 1, .15)), .2, .8, .18))
seed(74); save("Success Arpeggio", space(mix(1.4, *[(bell(N(n), 1, .16 + .05 * i, .5), .085 * i, .6 + .1 * i, -.4 + .27 * i) for i, n in enumerate((72, 76, 79, 84))]), .22, .8, .18))
seed(75); save("UI Notification", space(mix(.7, (soft(N(81), .35, .07), 0, .8), (soft(N(88), .5, .11), .085, .9)), .16, .5, .10))
seed(76); save("Crisp Bell Ding", space(bell(N(91), 1.2, .26, 1.1), .14, .7, .15))
seed(77); save("Bright Bell Ping", space(mix(1.2, (bell(N(96), 1.1, .22, .8), 0, 1), (tick(4000, 12000, .001), 0, .2)), .18, .7, .16))
seed(78); save("Notification Bell", space(mix(1.2, (bell(N(88), .6, .16, .8), 0, .85, -.1), (bell(N(83), 1, .28, .8), .15, 1, .1)), .16, .7, .15))
seed(79); save("Wrong Buzzer", space(mix(.6, *[(sat(flt(sum(tone(f * q, .19) / q for q in (1, 2, 3, 4, 5)), "lowpass", 1500) * smooth([(0, 0), (.008, 1), (.15, .9), (.19, 0)], .19), 1.4), t, .8) for f, t in ((196, 0), (147, .21))]), .07, .3, .06))
seed(80); save("Error Tone", space(mix(.6, (soft(N(64), .3, .09), 0, .9), (soft(N(58), .5, .13), .11, 1)), .12, .4, .08))
seed(81); save("Digital Scan Beeps", space(mix(.95, *[(tone(1500 + 95 * i, .05) * smooth([(0, 0), (.004, 1), (.03, .7), (.05, 0)], .05), .085 * i, .35 + .05 * i, -.7 + .16 * i) for i in range(9)], (air(.85, [(0, 1800), (.8, 6800)], [(0, .35), (.85, .35)], [(0, 0), (.4, .6), (.75, 1), (.85, 0)], ((0, -.8), (1, .8))), 0, .3)), .16, .5, .1))

# things
seed(90); coins = [(modes(np.array([4100, 6300, 8900, 11200]) * rng.uniform(.9, 1.12), [.05, .035, .02, .012], .16, [1, .7, .5, .3]), .30 + .5 * i / 11 + rng.uniform(0, .025), rng.uniform(.10, .26), rng.uniform(-.7, .7)) for i in range(11)]
save("Cash Register", space(mix(1.5, (tick(900, 5200, .006, .06), 0, .5), (modes([520, 1240], [.02, .012], .1), 0, .4), (tick(1200, 7000, .004), .085, .6), (modes([240, 760], [.03, .015], .12), .085, .45), (bell(2093, 1.2, .30, 1.3), .15, .55, -.1), (bell(2637, 1.2, .34, 1.2), .165, .5, .1), *coins), .15, .6, .13))
seed(91); save("Camera Shutter", space(mix(.4, (tick(1200, 7500, .004, .05), 0, 1), (modes([420, 980, 2100], [.012, .008, .005], .06), 0, .6), (flt(rng.standard_normal(int(.07 * R)), "bandpass", [2000, 6500]) * smooth([(0, 0), (.02, .3), (.05, .25), (.07, 0)], .07), .02, .28), (tick(1600, 8500, .003, .05), .092, .85), (modes([560, 1350], [.010, .006], .05), .092, .5)), .12, .25, .05))
seed(92); save("Chat Message Pop", space(mix(.5, (pop(480, 720, .02, .035, click=.15, s=93), 0, .8, -.1), (pop(720, 1080, .025, .055, d=.35, click=.08, h2=.2, s=94), .075, 1, .1)), .12, .35, .07))
def key(): b = rng.uniform(.85, 1.2); return mix(.16, (tick(1300 * b, 6200, .003), 0, .8), (modes([290 * b, 1080 * b, 2350 * b], [.010, .007, .004], .06, [.8, .5, .3]), .001, .7), (tick(2300 * b, 8800, .0018), rng.uniform(.055, .08), .32))
def typing(d, per, s):
    seed(s); L = []; t = .0
    while t < d - .2: L.append((key(), t, rng.uniform(.6, 1), rng.uniform(-.45, .45))); t += per * rng.uniform(.6, 1.45) + (.11 if rng.random() < .1 else 0)
    return space(mix(d, *L), .08, .15, .035)
save("Fast Typing", typing(1.2, .072, 95)); save("Mechanical Typing", typing(3.6, .092, 96))
seed(97); shards = [(modes(rng.uniform(2200, 11500, 4), rng.uniform(.015, .07, 4), .3, rng.uniform(.3, 1, 4)), .9 * rng.random() ** 2.6, .34 * rng.uniform(.3, 1), rng.uniform(-.9, .9)) for _ in range(70)]
save("Glass Shatter", space(mix(1.3, (tick(1800, 14000, .016, .15), 0, 1), (modes([320, 710], [.02, .014], .1), 0, .5), *shards), .16, .6, .12, 900, 13000))
seed(98); save("Scissors Snip", space(mix(.4, (air(.13, [(0, 4200), (.13, 8200)], [(0, .45), (.13, .4)], [(0, 0), (.03, .5), (.11, 1), (.13, 0)], res=.6), 0, .55), (tick(3200, 12500, .003), .118, 1), (modes([3650, 5480, 7900], [.03, .022, .014], .12, [.6, .5, .3]), .118, .4)), .10, .25, .05))
seed(99); d = .62; g = smooth([(0, 0), (.05, .6), (.35, 1), (.55, .8), (d, 0)], d) * np.repeat(rng.uniform(.15, 1, int(d * 260) + 1), R // 260 + 1)[:int(d * R)]; x = flt(flt(rng.standard_normal(int(d * R)), "highpass", 1100), "lowpass", 9500) * flt(g, "lowpass", 900); save("Paper Tear", space(x, .06, .2, .04))
seed(100); x = air(.34, [(0, 1500), (.14, 4600), (.34, 1700)], [(0, .9), (.34, .9)], [(0, 0), (.04, .35), (.08, .2), (.15, 1), (.22, .3), (.34, 0)], ((0, .6), (1, -.6))); r = np.repeat(rng.uniform(.4, 1, 90), int(.34 * R) // 90 + 1)[:int(.34 * R)]; save("Paper Page Flip", space(mix(.45, (x * flt(r, "lowpass", 500)[:, None], 0, 1), (tick(1100, 5200, .004, .04), .2, .35)), .07, .2, .04))
seed(101); L = [(tick(1800 * rng.uniform(.8, 2), 12000, rng.uniform(.0008, .003)), .75 * rng.random() ** 1.7, rng.uniform(.15, .6), rng.uniform(-.9, .9)) for _ in range(110)]; save("Fizzing Scatter", space(mix(1.0, (air(.9, [(0, 5200), (.9, 1500)], [(0, 1), (.9, .8)], bump(.10, .9, 1, 2.4), ((0, 0), (1, .7))), 0, .4), *L), .14, .4, .08))
seed(102); L = []; t = 0
for i in range(7): z = .085 + .02 * rng.random(); L.append((air(z, [(0, 2100 + 500 * (i % 2)), (z, 3300 - 400 * (i % 2))], [(0, .4), (z, .4)], bump(z * .5, z, 1, 1), ((0, -.3), (1, .3))) , t, rng.uniform(.6, 1))); t += z * .95
save("Marker Scribble", space(mix(t + .1, *L), .06, .2, .04))

os.makedirs(OUT, exist_ok=True)
for n, x in S.items():
    p = os.path.join(OUT, n + ".ogg"); r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(R), "-ac", "2", "-i", "-", "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact", "-c:a", "libvorbis", "-q:a", "6", p], input=x.astype(np.float32).tobytes(), capture_output=True)
    if r.returncode: sys.exit(r.stderr.decode())
print(f"{len(S)} sounds in {OUT}")
