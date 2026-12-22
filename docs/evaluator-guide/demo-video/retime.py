"""Time-lapse the long waits in a narrated clip (typing a question, "Working, 3 s") and move its narration lines to match.

A wait is the stretch between the end of one spoken line and the start of the next that is longer than GAP_MIN. Inside it, with 0.8 s kept at real
speed after the previous line and 0.9 s before the next one, the picture eases up to 3x, holds, and eases back, so the answer still arrives at real speed.
Frames are averaged over the interval they now cover, so the cursor and the spinner stay smooth.

Usage: python3 retime.py <silent.mp4> <lines.json> <vo_dir> <out_silent.mp4> <out_lines.json> <out_ramps.json>
  out_ramps.json lists the sped-up stretches on the NEW time axis, for the caller to label ("3x speed").
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

FPS, W, H = 25, 1280, 720
GAP_MIN, KEEP_AFTER, KEEP_BEFORE, MIN_WINDOW = 2.6, 0.8, 0.9, 1.6
SPEED, EASE, STEP = 3.0, 0.45, 0.002          # plateau speed, ease length (s), integration step (s)
LINE_GAP = 0.35                                # same as tools/mux_safe.py
CHANGE_MAX = 5.0                               # mean 0-255 difference between a group's first and last frame above which it is not blended

silent, lines_path, vo_dir, out_video, out_lines, out_ramps = sys.argv[1:7]


def probe(path, entry):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", entry, "-of", "csv=p=0", str(path)]))


def true_end(path):
    """The same rule as tools/mux_safe.py: the last silence only if it reaches the end of the file, else the whole file."""
    dur = probe(path, "format=duration")
    log = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "silencedetect=n=-30dB:d=0.12", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
    if starts and (len(ends) < len(starts) or ends[-1] >= dur - 0.06) and starts[-1] > 0.3:
        return starts[-1]
    return dur


def schedule():
    lines = json.load(open(lines_path))
    prev, rows = -1.0, []
    for n, start in sorted(lines.items(), key=lambda kv: kv[1]):
        begin = max(start, prev + LINE_GAP)
        end = begin + true_end(Path(vo_dir) / f"L{n}.mp3")
        rows.append((n, start, begin, end))
        prev = end
    return lines, rows


def smooth(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def windows(rows):
    out = []
    for (_, _, _, end), (_, _, begin, _) in zip(rows, rows[1:]):
        if begin - end >= GAP_MIN and (begin - KEEP_BEFORE) - (end + KEEP_AFTER) >= MIN_WINDOW:
            out.append((end + KEEP_AFTER, begin - KEEP_BEFORE))
    return out


def rate_at(tau, wins):
    r = 1.0
    for a, b in wins:
        if a <= tau <= b:
            r = 1.0 + (SPEED - 1.0) * min(smooth((tau - a) / EASE), smooth((b - tau) / EASE))
    return r


def build_map(dur, wins):
    """Output time T(tau) for every source time on a fine grid (monotonic, T' = 1 / rate)."""
    taus = np.arange(0.0, dur + STEP, STEP)
    inv = np.array([1.0 / rate_at(t, wins) for t in taus])
    T = np.concatenate([[0.0], np.cumsum((inv[1:] + inv[:-1]) / 2 * STEP)])
    return taus, T


lines, rows = schedule()
dur = probe(silent, "format=duration")
wins = windows(rows)
taus, T = build_map(dur, wins)
new_dur = float(T[-1])
n_out = int(round(new_dur * FPS))
tau_of = lambda t_out: float(np.interp(t_out, T, taus))      # inverse map (T is strictly increasing)
print(f"{Path(silent).name}: {dur:.2f} s -> {new_dur:.2f} s; {len(wins)} windows: " + ", ".join(f"{a:.1f}-{b:.1f}" for a, b in wins))

json.dump({n: round(float(np.interp(s, taus, T)), 3) for n, s in lines.items()}, open(out_lines, "w"))
ramps = []
for a, b in wins:       # the whole sped-up stretch, ease included
    ramps.append([round(float(np.interp(a, taus, T)), 3), round(float(np.interp(b, taus, T)), 3)])
json.dump(ramps, open(out_ramps, "w"))

dec = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-i", str(silent), "-vf", f"fps={FPS}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
enc = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "15", "-pix_fmt", "yuv420p", str(out_video)], stdin=subprocess.PIPE)
size = W * H * 3
buf, next_idx = {}, 0       # decoded source frames by index; the next index to decode
n_src = int(round(dur * FPS))


def frame(i):
    global next_idx
    i = min(max(i, 0), n_src - 1)
    while next_idx <= i:
        raw = dec.stdout.read(size)
        if len(raw) < size:
            break
        buf[next_idx] = np.frombuffer(raw, dtype=np.uint8).reshape(H, W, 3)
        next_idx += 1
    return buf[min(i, next_idx - 1)]


for n in range(n_out):
    t0, t1 = tau_of(n / FPS), tau_of((n + 1) / FPS)
    if (t1 - t0) * FPS < 1.25:
        out = frame(int((t0 + t1) / 2 * FPS))
    else:
        idx = list(range(int(t0 * FPS), max(int(t1 * FPS - 1e-9), int(t0 * FPS)) + 1))
        group = [frame(i) for i in idx]
        change = np.abs(group[0][::8, ::8].astype(np.int16) - group[-1][::8, ::8].astype(np.int16)).mean()
        # a cursor or a spinner is averaged (smooth); a whole answer arriving is not (it would ghost), so the latest frame wins
        out = group[-1] if change > CHANGE_MAX else np.mean([g.astype(np.float32) for g in group], axis=0).astype(np.uint8)
    enc.stdin.write(np.ascontiguousarray(out).tobytes())
    for k in [k for k in buf if k < int(t0 * FPS) - 2]:
        del buf[k]
enc.stdin.close()
if enc.wait() != 0:
    raise SystemExit("encode failed")
dec.stdout.close()
dec.wait()
print("wrote", out_video, f"({new_dur:.2f} s)")
