"""Write an SRT of the spoken narration for the assembled demo video (LinkedIn accepts an uploaded .srt; most people watch muted).

Every cue is a sentence (or a part of one) of a line the voice actually speaks in the final cut: the lines come from clips/clipN.narration.json (when each
line is spoken in the clip) and sources/clipN/texts.json (what it says); the opening, the three cards and the closing are listed below.
A line's time is shared between its sentences in proportion to their length.

Usage: python3 make_subtitles.py <segments.json> <cards_dir> <out.srt>
"""
import json
import re
import subprocess
import sys
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
seg_path, cards, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
seg = json.loads(seg_path.read_text())
start = seg["starts"]
WORK = HERE / "cards" / "assets"

OPENING = [(0.6, 3.24, "We asked the AI to act. It stopped."),
           (7.6, 5.12, "AI can now answer almost anything. In a bank, that is the risk."),
           (13.4, 9.95, "You're the investigator on duty. A shared login in Nigeria just lit up. Twenty-two accounts, eight countries. Seven thousand eight hundred dollars, waiting to leave."),
           (24.4, 7.0, "This is EIOS. Here, AI proposes and people decide. Watch.")]   # (start, speech length, text); lengths from opening/assets/lengths.json


def speech_end(path):
    """Where the voice stops: the last silence if it runs to the end of the file, else the file's length."""
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)]))
    log = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "silencedetect=n=-30dB:d=0.12", "-f", "null", "-"], capture_output=True, text=True).stderr
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
    return starts[-1] if starts and (len(ends) < len(starts) or ends[-1] >= dur - 0.06) and starts[-1] > 0.3 else dur


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.?!])\s+", text) if s.strip()]


lines = []   # (absolute begin, absolute end, text)
for b, length, text in OPENING:
    lines.append((start["opening"] + b, start["opening"] + b + length, text))
for n in (2, 3, 4, 5, 6):
    texts = json.loads((HERE / "sources" / f"clip{n}" / "texts.json").read_text())
    for row in json.loads((HERE / "clips" / f"clip{n}.narration.json").read_text()):
        lines.append((start[f"clip{n}"] + row["begin"], start[f"clip{n}"] + row["end"], texts[row["n"]]))
for key, voice, text in (("card1", "V1.mp3", "First, try to catch it out."), ("card2", "V2.mp3", "Now, the report."), ("card3", "V3.mp3", "Now ask it to act.")):
    lines.append((start[key] + 0.55, start[key] + 0.55 + speech_end(WORK / voice), text))
lines.append((start["closing"] + 0.8, start["closing"] + 0.8 + speech_end(WORK / "E1.mp3"), "The AI proposed. Two people decided. And the record can't be quietly changed."))
lines.append((start["closing"] + 7.55, start["closing"] + 7.55 + speech_end(WORK / "E2.mp3"), "This is EIOS."))
lines.sort()


def stamp(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


cues = []
for b, e, text in lines:
    parts = sentences(text)
    total = sum(len(p) for p in parts)
    t = b
    for p in parts:
        d = (e - b) * len(p) / total
        cues.append((t, t + d, "\n".join(textwrap.wrap(p, 42))))
        t += d
out.write_text("".join(f"{i}\n{stamp(a)} --> {stamp(z)}\n{txt}\n\n" for i, (a, z, txt) in enumerate(cues, 1)))
print(f"wrote {out}: {len(cues)} cues, {len(lines)} spoken lines")
