#!/usr/bin/env python3
"""Cut the speaker out of the footage, so big text can sit behind them.
Uses Robust Video Matting (GPL-3.0, downloaded once from its official release)."""
import os, sys, threading, queue
import numpy as np, cv2
from common import fetch, log, workers, Unavailable

def model():
    return fetch("https://github.com/PeterL1n/RobustVideoMatting/releases/download/v1.0.0/rvm_mobilenetv3_fp32.onnx", optional=True)

def ready():
    """False when the model cannot be downloaded here: everything still works, only without text behind the speaker"""
    try: model(); return True
    except Unavailable:
        if not getattr(ready, "said", 0): ready.said = 1; log("note: the person cut-out model could not be downloaded, so headlines will sit in front of the speaker instead of behind")
        return False

def matte_all(jobs):
    """cut out several scenes, two at a time when the computer has room. Neighbours can share an edge frame, so even scenes run before odd ones"""
    n = workers(2, 1.5) if (os.cpu_count() or 1) >= 8 and len(jobs) > 2 else 1
    if n == 1:
        for j in jobs: matte_range(*j)
        return
    from concurrent.futures import ProcessPoolExecutor
    import multiprocessing
    model(); th = max(2, min(8, os.cpu_count() // n))
    with ProcessPoolExecutor(n, mp_context=multiprocessing.get_context("spawn")) as ex:
        for part in (jobs[::2], jobs[1::2]):
            for f in [ex.submit(matte_range, *j, th) for j in part]: f.result()

_ses = {}
def session(threads):
    """one model per process: loading it again for every scene costs more than the cut-out itself"""
    import onnxruntime as ort
    th = threads or min(8, max(2, (os.cpu_count() or 2) - 1))
    if th not in _ses:
        so = ort.SessionOptions(); so.intra_op_num_threads = th; so.log_severity_level = 3; so.add_session_config_entry("session.intra_op.allow_spinning", "0")
        _ses[th] = ort.InferenceSession(model(), so, providers=ort.get_available_providers())
    return _ses[th]

def matte_range(frames_dir, out_dir, n0, n1, threads=None):
    todo = [n for n in range(n0, n1 + 1) if os.path.exists(f"{frames_dir}/{n:06d}.jpg")]
    if not todo or all(os.path.exists(f"{out_dir}/{n:06d}.jpg") for n in todo): return
    os.makedirs(out_dir, exist_ok=True)
    s = session(threads)
    rec = [np.zeros((1, 1, 1, 1), np.float32)] * 4
    warm = 3 if len(todo) > 1 else 1
    # warm the recurrent state on the first frame so the first mask is already stable
    for k, n in enumerate([todo[0]] * warm + todo):
        im = cv2.imread(f"{frames_dir}/{n:06d}.jpg"); H, W = im.shape[:2]
        h = 960 if H >= W else 540; w = int(round(W * h / H / 2)) * 2; small = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA)
        x = cv2.cvtColor(small, cv2.COLOR_BGR2RGB).astype(np.float32).transpose(2, 0, 1)[None] / 255
        r = s.run(["pha", "r1o", "r2o", "r3o", "r4o"], {"src": x, "r1i": rec[0], "r2i": rec[1], "r3i": rec[2], "r4i": rec[3], "downsample_ratio": np.array([384 / max(h, w)], np.float32)})
        rec = r[1:]
        if k >= warm:
            a = np.clip((r[0][0, 0] - .06) / .88, 0, 1); cv2.imwrite(f"{out_dir}/{n:06d}.jpg", (cv2.resize(a, (W, H), interpolation=cv2.INTER_CUBIC).clip(0, 1) * 255).astype(np.uint8), [1, 88])
