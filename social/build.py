"""Build a month's social kit: 9:16 reel slides + MP4, 4:5 Facebook carousel PNGs.
Usage (from social/): python3 build.py content/2026-12.json out/2026-12
"""
import json, sys, subprocess, pathlib
from playwright.sync_api import sync_playwright

content = pathlib.Path(sys.argv[1]).resolve()
out = pathlib.Path(sys.argv[2]).resolve()
(out / "reel_frames").mkdir(parents=True, exist_ok=True)
(out / "facebook").mkdir(parents=True, exist_ok=True)
data = json.loads(content.read_text())
tpl = (pathlib.Path(__file__).parent / "template.html").resolve()
FPS = 30

def page_for(b, fmt, w, h):
    p = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
    p.add_init_script(f"window.DATA={json.dumps(data)};window.FMT='{fmt}';")
    p.goto(tpl.as_uri()); p.evaluate("document.fonts.ready")
    return p

clips = []  # (list of (png, seconds)) per slide
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    # Facebook 4:5 carousel
    p = page_for(b, "post", 1080, 1350)
    for i, _ in enumerate(data["slides"]):
        p.locator(f"#s{i}").screenshot(path=str(out / "facebook" / f"{i+1:02d}.png"))
    # Reel frames with item-by-item reveal
    p = page_for(b, "reel", 1080, 1920)
    for i, s in enumerate(data["slides"]):
        n = len(s.get("items", []))
        seq = []
        steps = range(1, n + 1) if n else [0]
        for k in steps:
            if n: p.evaluate(f"reveal({i},{k})")
            f = out / "reel_frames" / f"{i+1:02d}_{k}.png"
            p.locator(f"#s{i}").screenshot(path=str(f))
            seq.append(f)
        if n:  # each item 0.7s, last state holds 2.2s
            clips.append([(f, 0.7) for f in seq[:-1]] + [(seq[-1], 2.2)])
        else:
            clips.append([(seq[0], 2.8 if s["kind"] == "cover" else 3.2)])
    b.close()

# Per-slide clips, then crossfade them together
seg = []
for i, parts in enumerate(clips):
    lst = out / "reel_frames" / f"clip{i}.txt"
    lst.write_text("".join(f"file '{f}'\nduration {d}\n" for f, d in parts) + f"file '{parts[-1][0]}'\n")
    mp4 = out / "reel_frames" / f"clip{i}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-vf", f"fps={FPS},format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", str(mp4)], check=True)
    seg.append((mp4, sum(d for _, d in parts)))

XF = 0.35
inputs, chain, offset, last = [], [], 0.0, "[0:v]"
for mp4, _ in seg: inputs += ["-i", str(mp4)]
for j in range(1, len(seg)):
    offset += seg[j - 1][1] - XF
    tag = f"[v{j}]"
    chain.append(f"{last}[{j}:v]xfade=transition=slideleft:duration={XF}:offset={offset:.3f}{tag}")
    last = tag
reel = out / f"reel_{data['month']}.mp4"
# silent AAC track so apps accept it; add trending audio in the Reels editor
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                "-filter_complex", ";".join(chain), "-map", last, "-map", f"{len(seg)}:a", "-shortest",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS),
                "-c:a", "aac", "-movflags", "+faststart", str(reel)], check=True)
print(reel)
