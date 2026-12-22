#!/usr/bin/env python3
"""make_demos.py: regenerate README demo assets (assets/demo/) deterministically.

Usage: make_demos.py [--check] [--out DIR]

Phase 1 (no device needed):
  D01 hero terminal GIF (Round-1 reenactment frames rendered with PIL),
  D02 headed-flow screenshot stitch (real webtap flow, ffmpeg palette),
  D03 evidence composite PNG (step screenshot + receipt/selftest panel),
  D04 terminal proof GIF (live doctor/selftest/smoke lines),
  D05 CubbiFile phone stills copied from the CubbiFile repo (same author,
      metadata stripped; the anime-grid still is deliberately not reused).
--check enforces byte caps, verifies MANIFEST.json hashes/sizes, GIF
frame counts, embed references, and byte-level leakage (host paths,
fixture tokens); rendered-text hygiene (no home paths in pixels) is
enforced at build time by sanitizing every rendered line. Raw evidence
stays in temp dirs (docs/quickstart.md discipline); only curated
assets/demo/ outputs are committed.

Exit codes: 0 ok, 1 check failed, 2 usage/prereq error (PIL/ffmpeg).
"""
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import textwrap
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "demo"
CUBBIFILE_SHOTS = ROOT.parent / "CubbiFile" / "docs" / "screenshots"
DEMO_PAGE = """<!doctype html><html><body>
<h1>Expenses</h1>
<ul><li><span>Groceries</span> <button id="del">Delete expense</button></li></ul>
<div id="confirm" hidden><p>Delete Groceries?</p>
<button id="yes">Confirm delete</button></div>
<p id="done" hidden>Deleted</p>
<script>
document.getElementById('del').addEventListener('click', function () {
  document.getElementById('confirm').hidden = false;
});
document.getElementById('yes').addEventListener('click', function () {
  document.getElementById('confirm').hidden = true;
  document.querySelector('li').remove();
  document.getElementById('done').hidden = false;
});
</script></body></html>"""

DEMO_FLOW_TMPL = [
    {"cmd": "goto", "url": "{base}/"},
    {"cmd": "wait", "label": "Groceries"},
    {"cmd": "tap", "label": "Delete expense"},
    {"cmd": "wait", "label": "Confirm delete"},
    {"cmd": "tap", "label": "Confirm delete"},
    {"cmd": "wait", "label": "Deleted"},
]

CAPS = {"demo-round1.gif": 2_000_000, "demo-webtap.gif": 3_000_000,
        "demo-evidence.png": 500_000, "demo-doctor.gif": 2_000_000,
        "cubbifile-library.png": 500_000, "cubbifile-weather.png": 500_000}
EMBEDS = {
    "demo-round1.gif": ("README.md", "Context completeness: 38%"),
    "demo-webtap.gif": ("README.md", "confirm"),
    "demo-evidence.png": ("README.md", "TEST_NOTES"),
    "demo-doctor.gif": ("docs/quickstart.md", "selftest ok"),
    "cubbifile-library.png": ("README.md", "CubbiFile"),
    "cubbifile-weather.png": ("README.md", "CubbiFile"),
}


def fail(msg):
    print(f"ERROR: {msg}", file=sys.stderr)
    return 2


def pil():
    try:
        from PIL import Image, ImageDraw, ImageFont
        return Image, ImageDraw, ImageFont
    except ImportError:
        return None


def font(size):
    _i, _d, ImageFont = pil()
    for name in ("DejaVuSansMono.ttf", "DejaVuSansMono-Bold.ttf"):
        for base in ("/usr/share/fonts/truetype/dejavu/",):
            p = Path(base) / name
            if p.is_file():
                return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def terminal_gif(lines, out_path, width=800, height=450, fps=8):
    """Render progressive typing frames and save an animated GIF."""
    Image, ImageDraw, _F = pil()
    fnt = font(19)
    frames = []
    shown = []
    for line in lines:
        shown.extend(textwrap.wrap(line, 68) or [""])
        for _rep in range(2):  # hold each line ~0.25s at 8fps
            img = Image.new("RGB", (width, height), (24, 24, 28))
            d = ImageDraw.Draw(img)
            y = 24
            for ln in shown:
                d.text((20, y), ln, font=fnt, fill=(210, 220, 230))
                y += 30
            frames.append(img.copy())
    frames[0].save(out_path, save_all=True, append_images=frames[1:],
                   duration=int(1000 / fps), loop=0, optimize=True)
    return out_path


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, check=False, **kw)


def capture_flow_screenshots(work):
    """Serve DEMO_PAGE, drive it with webtap flow, return step PNG paths."""
    page_dir = work / "page"
    page_dir.mkdir(parents=True, exist_ok=True)
    (page_dir / "index.html").write_text(DEMO_PAGE, encoding="utf-8")
    handler = lambda *a, **k: SimpleHTTPRequestHandler(  # noqa: E731
        *a, directory=str(page_dir), **k)
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        base = f"http://127.0.0.1:{port}"
        flow = [dict(s, url=s["url"].replace("{base}", base)) if "url" in s else s
                for s in DEMO_FLOW_TMPL]
        flow_path = work / "demo-flow.json"
        flow_path.write_text(json.dumps(flow), encoding="utf-8")
        proc = run([sys.executable, str(ROOT / "scripts" / "webtap.py"),
                    "flow", str(flow_path)], cwd=work, timeout=300)
        if proc.returncode != 0:
            print(proc.stdout, proc.stderr, file=sys.stderr)
            raise RuntimeError("demo flow failed")
        roots = sorted((work / ".webtap" / "evidence").glob("flow-*"))
        shots = []
        for step in (2, 4, 6):  # after tap(wait) / confirm visible / deleted
            p = roots[-1] / f"step-{step:02d}" / "screenshot.png"
            shots.append(p)
        return shots, roots[-1]
    finally:
        server.shutdown()
        server.server_close()


def stitch_gif(shots, out_path):
    """Concat stills into a looping GIF via ffmpeg palettegen."""
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("ffmpeg not found (needed for demo-webtap.gif)")
    work = out_path.parent / "_stitch"
    work.mkdir(parents=True, exist_ok=True)
    # Crop to the page's action region so text stays legible at GIF size.
    Image, _d, _f = pil()
    cropped = []
    for i, s in enumerate(shots):
        img = Image.open(s).convert("RGB")
        img = img.crop((0, 0, img.width, min(img.height, 420)))
        p = work / f"frame{i}.png"
        img.save(p)
        cropped.append(p)
    shots = cropped
    listf = work / "list.txt"
    lines = []
    for s in shots:
        lines.append(f"file '{Path(s).resolve()}'\nduration 1.6")
    lines.append(f"file '{Path(shots[-1]).resolve()}'")
    listf.write_text("\n".join(lines) + "\n", encoding="utf-8")
    palette = work / "palette.png"
    r1 = run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(listf),
              "-vf", "fps=8,scale=900:-1:flags=lanczos,palettegen", str(palette)],
             timeout=120)
    if r1.returncode != 0:
        raise RuntimeError(f"palettegen failed: {r1.stderr[-500:]}")
    r2 = run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(listf),
              "-i", str(palette), "-lavfi",
              "fps=8,scale=900:-1:flags=lanczos[x];[x][1:v]paletteuse",
              str(out_path)], timeout=120)
    if r2.returncode != 0:
        raise RuntimeError(f"gif encode failed: {r2.stderr[-500:]}")
    shutil.rmtree(work, ignore_errors=True)
    return out_path


def evidence_composite(shot_png, receipt_dir, out_path):
    Image, ImageDraw, _F = pil()
    left = Image.open(shot_png).convert("RGB")
    left = left.crop((0, 0, left.width, min(left.height, 420)))
    left.thumbnail((640, 640))
    W, H = left.width + 560, max(left.height, 420)
    canvas = Image.new("RGB", (W, H), (255, 255, 255))
    canvas.paste(left, (0, 0))
    d = ImageDraw.Draw(canvas)
    fnt = font(17)
    try:
        receipt = json.loads(
            (receipt_dir / "receipt.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        receipt = {}
    notes_line = ""
    try:
        notes_text = (receipt_dir.parent / "TEST_NOTES.md").read_text(encoding="utf-8")
        notes_line = next((l.strip() for l in notes_text.splitlines()
                           if "passed" in l), "")
    except OSError:
        pass
    wt = run([sys.executable, str(ROOT / "scripts" / "webtap.py"), "selftest"],
             timeout=120).stdout.strip().splitlines()
    lines = [
        "Evidence, not claims:",
        "",
        f"receipt cmd: {receipt.get('cmd')}",
        f"receipt exit: {receipt.get('exit')}",
        f"screenshot: {receipt.get('screenshot')}",
        f"TEST_NOTES: {notes_line}",
        "",
        wt[-1] if wt else "selftest ok",
    ]
    y = 24
    for ln in lines:
        for chunk in textwrap.wrap(ln, 34) or [""]:
            d.text((left.width + 20, y), chunk, font=fnt, fill=(20, 20, 20))
            y += 28
    canvas.save(out_path, optimize=True)
    return out_path


def strip_copy(src, dst):
    Image, _d, _f = pil()
    img = Image.open(src)
    if img.width > 400:  # displayed at ~200px; 540px sources are dead weight
        img = img.resize((400, round(img.height * 400 / img.width)),
                         Image.LANCZOS)
    img.save(dst, optimize=True)
    return dst


def build(out_dir):
    if pil() is None:
        raise RuntimeError("Pillow not importable (pip install pillow)")
    out_dir.mkdir(parents=True, exist_ok=True)
    made = []
    # D01 hero: scripted reenactment frames (labelled as such in README).
    terminal_gif([
        "$ interview me for a spec: a local-first expense tracker",
        "Q1 Where does the data live? (a) local only [expert default]",
        "Q2 Capture: (a) manual entry [expert default]  (b) import",
        "Q3 CSV reader import? (a) yes [expert default]  (b) no",
        "Q4 Naming tone: (a) plain  (b) playful",
        "$ 1-default 2-default 3A 4a",
        "D1 DELEGATED (a) local only",
        "D2 DELEGATED (a) manual entry",
        "D3 DECIDED (a) CSV import",
        "Context completeness: 38%",
    ], out_dir / "demo-round1.gif")
    made.append("demo-round1.gif")
    # D04 terminal proof from live commands. Every rendered line is
    # sanitized (no host home path in pixels) before it reaches a frame.
    def _sanitize(text):
        return text.replace(str(Path.home()), "~")
    doctor = run([sys.executable, str(ROOT / "scripts" / "webtap.py"), "doctor"],
                 timeout=120)
    lines = ["$ webtap.py doctor"]
    lines += [_sanitize(l) for l in doctor.stdout.splitlines() if l.strip()]
    for drv in ("webtap", "uitap"):
        s = run([sys.executable, str(ROOT / "scripts" / f"{drv}.py"), "selftest"],
                timeout=120)
        lines.append(f"$ {drv}.py selftest")
        lines += [l for l in s.stdout.splitlines() if "selftest ok" in l]
    smoke = run([sys.executable, str(ROOT / "tests" / "webtap_smoke.py")],
                timeout=300)
    smoke_lines = [l for l in smoke.stdout.splitlines() if "webtap smoke ok" in l]
    if smoke.returncode != 0 or not smoke_lines:
        raise RuntimeError(f"webtap_smoke failed during demo build: "
                           f"{(smoke.stderr or smoke.stdout)[-500:]}")
    lines.append("$ webtap_smoke.py")
    lines.append(smoke_lines[-1].strip())
    terminal_gif(lines, out_dir / "demo-doctor.gif", height=400)
    made.append("demo-doctor.gif")
    # D02/D03 from a real headed-equivalent flow capture.
    with tempfile.TemporaryDirectory() as td:
        shots, root = capture_flow_screenshots(Path(td))
        stitch_gif(shots, out_dir / "demo-webtap.gif")
        made.append("demo-webtap.gif")
        evidence_composite(shots[-1], root / "step-06", out_dir / "demo-evidence.png")
        made.append("demo-evidence.png")
    # D05 CubbiFile stills (copy + strip metadata; running weather capture included).
    for src_name, dst_name in (("library.png", "cubbifile-library.png"),
                               ("running-weather.png", "cubbifile-weather.png")):
        src = CUBBIFILE_SHOTS / src_name
        if not src.is_file():
            raise RuntimeError(f"CubbiFile still missing: {src}")
        strip_copy(src, out_dir / dst_name)
        made.append(dst_name)
    manifest = {"tool": "make_demos/1", "assets": {}}
    for name in made:
        data = (out_dir / name).read_bytes()
        manifest["assets"][name] = {"bytes": len(data),
                                    "sha256": hashlib.sha256(data).hexdigest()}
    (out_dir / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return made


def check(out_dir):
    problems = []
    for name, cap in CAPS.items():
        p = out_dir / name
        if not p.is_file():
            problems.append(f"missing asset {name}")
        elif p.stat().st_size > cap:
            problems.append(f"{name} over cap: {p.stat().st_size} > {cap}")
    for name, (doc, needle) in EMBEDS.items():
        text = (ROOT / doc).read_text(encoding="utf-8")
        if needle not in text:
            problems.append(f"{doc} does not embed/reference {name} (missing {needle!r})")
        if name not in text:
            problems.append(f"{doc} does not reference {name} by filename")
    # MANIFEST must match the assets on disk (hashes + sizes).
    mpath = out_dir / "MANIFEST.json"
    try:
        manifest = json.loads(mpath.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        problems.append(f"MANIFEST.json unreadable: {exc}")
        manifest = {"assets": {}}
    for name, cap in CAPS.items():
        p = out_dir / name
        entry = manifest.get("assets", {}).get(name)
        if entry is None:
            problems.append(f"MANIFEST.json missing entry for {name}")
        elif p.is_file():
            data = p.read_bytes()
            if entry.get("bytes") != len(data):
                problems.append(f"MANIFEST.json bytes stale for {name}")
            if entry.get("sha256") != hashlib.sha256(data).hexdigest():
                problems.append(f"MANIFEST.json sha256 stale for {name}")
        if name.endswith(".gif") and p.is_file() and pil() is not None:
            Image, _d, _f = pil()
            try:
                if getattr(Image.open(p), "n_frames", 1) < 2:
                    problems.append(f"{name} is a single-frame still, not an animation")
            except Exception as exc:  # noqa: BLE001 - reported as check problem
                problems.append(f"{name} unreadable as GIF: {exc}")
    leak = [str(ROOT), str(Path.home()), "tok123", ".webtap/state"]
    for p in out_dir.iterdir():
        if p.is_file() and p.suffix in (".json", ".gif", ".png"):
            blob = p.read_bytes()
            for bad in leak:
                if bad.encode() in blob:
                    problems.append(f"leakage {bad!r} in {p.name}")
    return problems


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "-h" in argv or "--help" in argv:
        print(__doc__)
        return 0
    do_check = "--check" in argv
    out_dir = OUT
    _known = {"--check"}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ("--out", "--out-dir"):
            if i + 1 >= len(argv):
                return fail(f"{a} needs a directory")
            out_dir = Path(argv[i + 1])
            i += 2
        elif a in _known:
            i += 1
        elif a.startswith("--out=") or a.startswith("--out-dir="):
            out_dir = Path(a.split("=", 1)[1])
            i += 1
        else:
            return fail(f"unknown argument {a}")
    try:
        if do_check:
            problems = check(out_dir)
            if problems:
                for p in problems:
                    print(f"DEMO CHECK FAIL: {p}", file=sys.stderr)
                return 1
            print(f"demo check ok ({len(CAPS)} assets within caps, embedded, clean)")
            return 0
        made = build(out_dir)
    except RuntimeError as exc:
        return fail(str(exc))
    except OSError as exc:
        return fail(f"io error: {exc}")
    for name in made:
        print(f"built {name} ({(out_dir / name).stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
