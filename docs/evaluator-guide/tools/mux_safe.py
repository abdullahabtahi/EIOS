"""Mux narration onto a composed clip without ever overlapping two lines.

Each line starts at its recorded time, or 0.35 s after the previous line truly ends if that is later (true end = start of the
trailing silence, or the whole file when the line has none). Prints every shift it makes.

Usage: python3 mux_safe.py <silent.mp4> <lines.json> <vo_dir> <out.mp4> [report.json]
report.json gets [{"n", "begin", "end"}] in seconds: when each line is actually spoken (for subtitles).
"""
import json
import re
import subprocess
import sys
from pathlib import Path

GAP = 0.35
silent, lines_path, vo_dir, out = sys.argv[1:5]
report_path = sys.argv[5] if len(sys.argv) > 5 else None


def true_end(path):
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]))
    log = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "silencedetect=n=-30dB:d=0.12", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
    if starts and (len(ends) < len(starts) or ends[-1] >= dur - 0.06) and starts[-1] > 0.3:
        return starts[-1]
    return dur


def mux(silent_path, specs, out_path):
    """Mix the narration lines at their start times; pad with silence and cut at the picture's own length (so the tail where the camera
    returns to the full frame is kept). Same filter as mux_audio.sh, but with a list of arguments, so paths with spaces work."""
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", silent_path]))
    cmd, filt, labels = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(silent_path)], [], ""
    for i, (ms, f) in enumerate(specs, 1):
        cmd += ["-i", str(f)]
        filt.append(f"[{i}:a]adelay={ms}|{ms},volume=1.0[a{i}]")
        labels += f"[a{i}]"
    filt.append(f"{labels}amix=inputs={len(specs)}:normalize=0:duration=longest,apad=whole_dur={dur}[a]")
    cmd += ["-filter_complex", ";".join(filt), "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", str(dur),
            "-movflags", "+faststart", str(out_path)]
    subprocess.run(cmd, check=True)


lines = json.load(open(lines_path))
order = sorted(lines.items(), key=lambda kv: kv[1])
specs, prev_end, report = [], -1.0, []
for n, start in order:
    f = str(Path(vo_dir) / f"L{n}.mp3")
    begin = max(start, prev_end + GAP)
    if begin - start > 0.02:
        print(f"  line {n}: shifted {begin - start:+.2f} s (it would have overlapped the previous line)")
    specs.append((int(begin * 1000), f))
    prev_end = begin + true_end(f)
    report.append({"n": n, "begin": round(begin, 3), "end": round(prev_end, 3)})
mux(silent, specs, out)
if report_path:
    Path(report_path).write_text(json.dumps(report))
dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out]))
print(f"wrote {out} ({dur:.1f} s); last line ends at {prev_end:.1f} s")
