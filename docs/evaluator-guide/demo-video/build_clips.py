"""Build the demo-video clips (clips/clipN.mp4) from sources/.

For each clip, in order:
  1. trim/pad: cut a head the chapter card now covers, cut a tail, drop narration lines the cards or the closing now say, and hold the first frame for
     0.5 s where the clip follows a dissolve (so its first word is not under the crossfade);
  2. retime.py shortens the long waits between spoken lines (typing a question, "Working, 3 s") and maps the narration starts onto the new time axis;
  3. tools/mux_safe.py lays the narration down without overlap and writes clips/clipN.mp4.
clips/clipN.ramps.json lists the time-lapsed stretches (seconds into the clip) so the assembler can label them; clips/clipN.narration.json
lists when each line is spoken (for subtitles; the text is in sources/clipN/texts.json).

Usage: python3 build_clips.py [2 3 4 5 6]      (default: all five)
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent / "tools"
SRC, OUT = HERE / "sources", HERE / "clips"
FPS = 25
CONFIG = {
    2: dict(pad_head=0.5),                                  # follows the opening's dissolve
    3: dict(head=1.35, drop=[1]),                           # card 1 says "First, try to catch it out."; the clip's own "Now, try to catch it out." goes
    4: dict(),                                              # continues clip 3 on the same screen (a hard cut)
    5: dict(pad_head=0.5),
    6: dict(pad_head=0.5, end=40.0, drop=[9]),              # the closing says "The AI proposed. Two people decided..." (clip 6's last line goes)
}
RETIME = {2: False, 3: True, 4: True, 5: True, 6: False}


def prepare(n, tmp):
    cfg, src = CONFIG[n], SRC / f"clip{n}"
    head, pad, end = cfg.get("head", 0.0), cfg.get("pad_head", 0.0), cfg.get("end")
    lines = {k: v for k, v in json.loads((src / "lines.json").read_text()).items() if int(k) not in cfg.get("drop", [])}
    if not (head or pad or end):
        return src / "silent.mp4", src / "lines.json" if not cfg.get("drop") else _write(tmp, lines)
    silent = Path(tmp) / "trim.mp4"
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", str(head)] + (["-to", str(end)] if end else []) + ["-i", str(src / "silent.mp4")]
    vf = f"tpad=start_mode=clone:start_duration={pad}," if pad else ""
    cmd += ["-vf", f"{vf}fps={FPS}", "-c:v", "libx264", "-preset", "slow", "-crf", "15", "-pix_fmt", "yuv420p", "-an", str(silent)]
    subprocess.run(cmd, check=True)
    shifted = {k: round(v - head + pad, 3) for k, v in lines.items()}
    return silent, _write(tmp, shifted)


def _write(tmp, lines):
    p = Path(tmp) / "lines_prepared.json"
    p.write_text(json.dumps(lines))
    return p


def build(n):
    vo = SRC / f"clip{n}" / "vo"
    with tempfile.TemporaryDirectory() as tmp:
        silent, lines = prepare(n, tmp)
        ramps = Path(tmp) / "ramps.json"
        if RETIME[n]:
            out_silent, out_lines = Path(tmp) / "retimed.mp4", Path(tmp) / "retimed.json"
            subprocess.run([sys.executable, str(HERE / "retime.py"), str(silent), str(lines), str(vo), str(out_silent), str(out_lines), str(ramps)], check=True)
            silent, lines = out_silent, out_lines
        else:
            ramps.write_text("[]")
        subprocess.run([sys.executable, str(TOOLS / "mux_safe.py"), str(silent), str(lines), str(vo), str(OUT / f"clip{n}.mp4"), str(OUT / f"clip{n}.narration.json")], check=True)
        (OUT / f"clip{n}.ramps.json").write_text(ramps.read_text())
        print(f"clip{n}: time-lapse {json.loads(ramps.read_text())}")


OUT.mkdir(exist_ok=True)
for n in [int(a) for a in sys.argv[1:]] or sorted(CONFIG):
    build(n)
