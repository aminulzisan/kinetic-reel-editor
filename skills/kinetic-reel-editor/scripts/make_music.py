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
