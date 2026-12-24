import hashlib, json, os, re, shutil, subprocess, sys, tarfile, urllib.request
SKILL = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CACHE = os.environ.get("KRE_CACHE", os.path.expanduser("~/.cache/kinetic-reel-editor"))
os.makedirs(CACHE, exist_ok=True)
if os.name == "nt":  # the Windows console code page cannot print Bangla and many other scripts
    for _f in (sys.stdout, sys.stderr):
        if hasattr(_f, "reconfigure"): _f.reconfigure(encoding="utf-8", errors="replace")
    try:  # OpenCV on Windows cannot open paths with letters outside the system code page, so read and write the bytes here
        import cv2, numpy
        def _imread(path, flags=cv2.IMREAD_COLOR):
            try: b = numpy.fromfile(path, numpy.uint8)
            except OSError: return None
            return cv2.imdecode(b, flags) if len(b) else None
        def _imwrite(path, im, params=()):
            ok, b = cv2.imencode(os.path.splitext(path)[1], im, list(params))
            if ok: b.tofile(path)
            return ok
        cv2.imread, cv2.imwrite = _imread, _imwrite
    except ImportError: pass

def run(cmd, **k):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding="utf-8", errors="replace", **k)
    if r.returncode: sys.exit(f"command failed: {' '.join(map(str, cmd))[:400]}\n{r.stderr[-1500:]}")
    return r.stdout

def die(msg): sys.exit("ERROR: " + msg)
def log(*a): print(*a, file=sys.stderr, flush=True)

def free_gb():
    """memory that can be used now, in GB; None when the system does not say. Windows also limits what programs may reserve, and a worker
    reserves twice what it uses, on top of 1.5 GB for the main program, so the smaller of the two answers counts"""
    try:
        if os.name == "nt":
            import ctypes
            class M(ctypes.Structure): _fields_ = [("n", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(k, ctypes.c_ulonglong) for k in ("total", "avail", "tp", "ap", "tv", "av", "ax")]
            m = M(); m.n = ctypes.sizeof(M); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)); return max(.1, min(m.avail, (m.ap - 1.5 * 2 ** 30) / 2.1) / 2 ** 30)
        with open("/proc/meminfo") as f: return int(re.search(r"MemAvailable:\s+(\d+)", f.read())[1]) / 2 ** 20
    except Exception: return None

def workers(most, gb):
    """how many processes to run at once: limited by cores and by free memory, `gb` each"""
    m = free_gb(); return max(1, min(most, os.cpu_count() or 2, int(m / gb) if m else most))

class Unavailable(Exception): pass
def fetch(url, name=None, optional=False):
    """download once into the cache"""
    p = os.path.join(CACHE, name or os.path.basename(url))
    if os.path.exists(p): return p
    log("downloading", os.path.basename(p), "...")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    r = subprocess.run(["curl", "-fsSL", "--retry", "2", "-o", p + ".part", url], capture_output=True, text=True)
    if r.returncode and optional: raise Unavailable(os.path.basename(p))
    if r.returncode:
        die(f"could not download {url}\n{r.stderr.strip()}\nIf this machine blocks the site, download the file elsewhere and save it as {p}")
    os.replace(p + ".part", p); return p

def fetch_model(tar_name):
    d = os.path.join(CACHE, "asr", tar_name)
    if not os.path.isdir(d):
        t = fetch(f"https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/{tar_name}.tar.bz2")
        os.makedirs(d + ".tmp", exist_ok=True)
        run(["tar", "xjf", os.path.basename(t), "-C", f"asr/{tar_name}.tmp", "--strip-components=1"], cwd=CACHE)  # relative paths: GNU tar reads "C:" as a host name
        os.replace(d + ".tmp", d); os.remove(t)
    return d

def probe(path):
    if not os.path.exists(path): die(f"file not found: {path}")
    j = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path]))
    v = next((s for s in j["streams"] if s["codec_type"] == "video" and not s.get("disposition", {}).get("attached_pic")), None)
    a = any(s["codec_type"] == "audio" for s in j["streams"]); o = {"duration": float(j["format"].get("duration", 0)), "audio": a}
    if v:
        n, d = map(int, v["avg_frame_rate"].split("/")) if v["avg_frame_rate"] != "0/0" else (30, 1)
        w, h = v["width"], v["height"]
        rot = next((abs(int(s["rotation"])) for s in v.get("side_data_list", []) if "rotation" in s), 0)
        if rot in (90, 270): w, h = h, w
        o.update(width=w, height=h, fps=n / max(d, 1), hdr=v.get("color_transfer") in ("smpte2084", "arib-std-b67"))
    return o

GF = "https://raw.githubusercontent.com/google/fonts/main/ofl/"
ANEK = {k: (f"anek{k}", f"Anek{n}%5Bwdth,wght%5D.ttf") for k, n in dict(devanagari="Devanagari", tamil="Tamil", telugu="Telugu", gujarati="Gujarati", gurmukhi="Gurmukhi", kannada="Kannada", malayalam="Malayalam", odia="Odia").items()}
SCRIPTS = [("bengali", r"[\u0980-\u09ff]"), ("devanagari", r"[\u0900-\u097f]"), ("gurmukhi", r"[\u0a00-\u0a7f]"), ("gujarati", r"[\u0a80-\u0aff]"), ("odia", r"[\u0b00-\u0b7f]"), ("tamil", r"[\u0b80-\u0bff]"), ("telugu", r"[\u0c00-\u0c7f]"), ("kannada", r"[\u0c80-\u0cff]"), ("malayalam", r"[\u0d00-\u0d7f]"),
           ("arabic", r"[\u0600-\u06ff\u0750-\u077f]"), ("thai", r"[\u0e00-\u0e7f]"), ("japanese", r"[\u3040-\u30ff]"), ("korean", r"[\uac00-\ud7af]"), ("chinese", r"[\u4e00-\u9fff]"), ("cyrillic", r"[\u0400-\u04ff\u0370-\u03ff]")]
OTHER = {"arabic": "cairo/Cairo%5Bslnt,wght%5D.ttf", "thai": "notosansthai/NotoSansThai%5Bwdth,wght%5D.ttf", "japanese": "notosansjp/NotoSansJP%5Bwght%5D.ttf", "korean": "notosanskr/NotoSansKR%5Bwght%5D.ttf", "chinese": "notosanssc/NotoSansSC%5Bwght%5D.ttf", "cyrillic": "onest/Onest%5Bwght%5D.ttf"}

STYLE_FONTS = [("Montserrat", "Montserrat.ttf", "100 900", {}), ("Anybody", "Anybody.ttf", "100 900", {"stretch": "50% 150%"}), ("InterI", "Inter-Italic.ttf", "100 900", {"style": "italic"}), ("ArimoI", "Arimo-Italic.ttf", "400 700", {"style": "italic"}), ("BarlowC", "BarlowCondensed-Bold.ttf", "700", {}), ("Jost", "Jost.ttf", "100 900", {}), ("Pinyon", "PinyonScript-Regular.ttf", "400", {}), ("Allura", "Allura-Regular.ttf", "400", {})]
def pick_fonts(text, custom=None):
    """bundled Anek Bangla covers Bangla + Latin; sibling fonts are fetched for other scripts"""
    b = os.path.join(SKILL, "assets/fonts/")
    faces = [{"family": "KRE", "file": b + "AnekBangla.ttf", "weight": "100 800", "stretch": "75% 125%"}, {"family": "Inter", "file": b + "Inter.ttf", "weight": "100 900"}] + [{"family": n, "file": b + f, "weight": w, **x} for n, f, w, x in STYLE_FONTS]
    fam = ["KRE"]; hw, lw = 720, 430
    found = [s for s, rx in SCRIPTS if s != "bengali" and re.search(rx, text)]
    if "japanese" in found: found = [f for f in found if f != "chinese"]
    for s in found:
        url = GF + ("/".join(ANEK[s]) if s in ANEK else OTHER[s])
        f = fetch(url, "fonts/" + re.sub(r"%5B.*?%5D", "", os.path.basename(url)))
        faces.append({"family": "KRE-" + s, "file": f, "weight": "100 900"}); fam.insert(0, "KRE-" + s) if s not in ("chinese", "japanese", "korean") else fam.append("KRE-" + s)
        if s in ("arabic", "chinese", "japanese", "korean", "cyrillic"): hw = 780
    if custom:
        if isinstance(custom, str): custom = {"hero": custom}
        faces.append({"family": "Custom", "file": os.path.abspath(custom["hero"]), "weight": custom.get("weightRange", "100 900")}); fam.insert(0, "Custom")
        hw = custom.get("heroWeight", hw); lw = custom.get("leadWeight", lw)
    return {"faces": faces, "css": ",".join(f'"{f}"' for f in fam) + ",sans-serif", "heroWeight": hw, "leadWeight": lw}

def sha(*a): return hashlib.sha1(json.dumps(a, sort_keys=True, default=str).encode()).hexdigest()[:12]
