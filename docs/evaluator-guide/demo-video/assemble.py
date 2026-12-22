"""Join the demo video (1920x1080, 25 fps, stereo AAC): opening, clips 2-6 with three chapter cards, closing.

Transitions: every join is a 0.4 s dissolve (picture and sound) except clip 3 into clip 4, which are one continuous screen and are simply cut.
The app clips are 1280x720 recordings; they are scaled to 1080p with Lanczos and a light unsharp (an AI upscaler was tried and gave no
visible gain on the text, with ghosting in flat areas). The cards, opening and closing are rendered natively at 1080p.
Time-lapsed waits (clips/clipN.ramps.json) get a small "3x speed" label.
Each segment is level-matched, then the whole is normalised to -16 LUFS (two-pass, linear).

Writes <out>.mp4 (a quiet music bed, ducked under the narration, runs from clip 2 to the closing) and <out>-clean.mp4 (narration only),
plus <out>.segments.json (segment starts, lengths and the time-lapse stretches on the final timeline).
Usage: python3 assemble.py <cards_dir> <out.mp4>
"""
import json
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
cards, out = Path(sys.argv[1]), Path(sys.argv[2])
FPS = 25
TARGET_SEG, TARGET_LUFS, XF, BED_GAIN = -20.5, -16.0, 0.4, 0.055
FONTS = Path("/private/tmp/claude-501/-Users-abdullahabtahi-Real-Time-Enterprise-Intelligence-Agent/43fd2efc-f165-4de7-bbe9-f8cae2f63279/scratchpad/fonts")
UP = "scale=1920:1080:flags=lanczos,unsharp=5:5:0.6:5:5:0.0"   # app clips: 720p recording to the 1080p master

SEGMENTS = [   # (name, file, needs upscale)
    ("opening", HERE / "opening" / "opening.mp4", False),
    ("clip2", HERE / "clips" / "clip2.mp4", True),
    ("card1", cards / "card1.mp4", False),
    ("clip3", HERE / "clips" / "clip3.mp4", True),
    ("clip4", HERE / "clips" / "clip4.mp4", True),
    ("card2", cards / "card2.mp4", False),
    ("clip5", HERE / "clips" / "clip5.mp4", True),
    ("card3", cards / "card3.mp4", False),
    ("clip6", HERE / "clips" / "clip6.mp4", True),
    ("closing", cards / "closing.mp4", False),
]
GROUPS = [["opening"], ["clip2"], ["card1"], ["clip3", "clip4"], ["card2"], ["clip5"], ["card3"], ["clip6"], ["closing"]]   # clip3+clip4: a hard cut


def probe(path, entry, stream=None):
    cmd = ["ffprobe", "-v", "error"] + (["-select_streams", stream] if stream else []) + ["-show_entries", entry, "-of", "csv=p=0", str(path)]
    return float(subprocess.check_output(cmd))


def loudness(path):
    log = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", str(path), "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", log.split("Summary")[-1])[0])


files = {n: f for n, f, _ in SEGMENTS}
upscale = {n: u for n, _, u in SEGMENTS}
names = [n for n, _, _ in SEGMENTS]
durs = {n: probe(files[n], "stream=duration", "v:0") for n in names}          # the picture's length rules; the audio is cut or padded to it
gains = {n: TARGET_SEG - loudness(files[n]) for n in names}
print({n: round(g, 2) for n, g in gains.items()})
glen = [sum(durs[n] for n in g) for g in GROUPS]
gstart, t = [], 0.0
for L in glen:
    gstart.append(t)
    t += L - XF
total = t + XF
start = {}
for g, gs in zip(GROUPS, gstart):
    off = gs
    for n in g:
        start[n] = off
        off += durs[n]

# ---- time-lapse labels
ramps = []
for n in names:
    p = HERE / "clips" / f"{n}.ramps.json"
    if p.exists():
        ramps += [(start[n] + a, start[n] + b) for a, b in json.loads(p.read_text())]
chip_png = out.with_name("chip.png")
img = Image.new("RGBA", (230, 64), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rounded_rectangle((1, 1, 228, 62), radius=31, fill=(14, 17, 22, 232), outline=(236, 235, 230, 90), width=2)
d.text((26, 32), "3×", font=ImageFont.truetype(str(FONTS / "JBMono.ttf"), 30), fill=(157, 183, 207, 255), anchor="lm")
d.text((78, 32), "SPEED", font=ImageFont.truetype(str(FONTS / "JBMono.ttf"), 23), fill=(236, 235, 230, 200), anchor="lm")
img.save(chip_png)

# ---- graph
cmd = ["ffmpeg", "-nostdin", "-v", "error", "-y"]
for n in names:
    cmd += ["-i", str(files[n])]
cmd += ["-loop", "1", "-i", str(chip_png)]
chip_in = len(names)
f = []
for i, n in enumerate(names):
    f.append(f"[{i}:v]{UP + ',' if upscale[n] else ''}setsar=1,fps={FPS},format=yuv420p[v{i}]")
    f.append(f"[{i}:a]aresample=44100,volume={gains[n]:.2f}dB,aformat=sample_fmts=fltp:channel_layouts=stereo,apad=whole_dur={durs[n]:.3f},atrim=end={durs[n]:.3f},asetpts=PTS-STARTPTS[a{i}]")
idx = {n: i for i, n in enumerate(names)}
vs, as_ = [], []
for k, g in enumerate(GROUPS):
    if len(g) == 1:
        vs.append(f"v{idx[g[0]]}")
        as_.append(f"a{idx[g[0]]}")
    else:
        f.append("".join(f"[v{idx[n]}]" for n in g) + f"concat=n={len(g)}:v=1:a=0,fps={FPS},settb=1/{FPS}[vg{k}]")
        f.append("".join(f"[a{idx[n]}]" for n in g) + f"concat=n={len(g)}:v=0:a=1[ag{k}]")
        vs.append(f"vg{k}")
        as_.append(f"ag{k}")
cur_v, cur_a, acc = vs[0], as_[0], glen[0]
for k in range(1, len(GROUPS)):
    f.append(f"[{cur_v}][{vs[k]}]xfade=transition=fade:duration={XF}:offset={acc - XF:.3f}[x{k}]")
    f.append(f"[{cur_a}][{as_[k]}]acrossfade=d={XF}:c1=qsin:c2=qsin[y{k}]")
    cur_v, cur_a, acc = f"x{k}", f"y{k}", acc + glen[k] - XF
if ramps:
    f.append(f"[{chip_in}:v]format=rgba,split={len(ramps)}" + "".join(f"[c{j}]" for j in range(len(ramps))))
    for j, (a, b) in enumerate(ramps):
        f.append(f"[c{j}]fade=t=in:st={a:.3f}:d=0.2:alpha=1,fade=t=out:st={b - 0.2:.3f}:d=0.2:alpha=1[cf{j}]")
        f.append(f"[{cur_v}][cf{j}]overlay=x=W-w-40:y=14:enable='between(t,{a:.3f},{b:.3f})':eof_action=pass[o{j}]")
        cur_v = f"o{j}"
f.append(f"[{cur_v}]null[vout]")
f.append(f"[{cur_a}]anull[aout]")
tmp = out.with_suffix(".tmp.mp4")
cmd += ["-filter_complex", ";".join(f), "-map", "[vout]", "-map", "[aout]", "-t", f"{total:.3f}", "-c:v", "libx264", "-preset", "slow", "-crf", "17",
        "-pix_fmt", "yuv420p", "-r", str(FPS), "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", str(tmp)]
subprocess.run(cmd, check=True)


def normalise(src, dst):
    meas = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", str(src), "-af", f"loudnorm=I={TARGET_LUFS}:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                          capture_output=True, text=True).stderr
    m = json.loads(meas[meas.rindex("{"):meas.rindex("}") + 1])
    ln = (f"loudnorm=I={TARGET_LUFS}:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
          f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(src), "-c:v", "copy", "-af", ln, "-ar", "44100", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", str(dst)], check=True)


# ---- the bed: two copies crossfaded, from clip 2 to the closing, ducked under the narration
bed_at, bed_len = start["clip2"] + 0.2, start["closing"] - start["clip2"] + 0.6
BED = HERE / "cards" / "assets" / "bed.mp3"
bed = (f"[1:a][2:a]acrossfade=d=4,atrim=0:{bed_len:.2f},asetpts=PTS-STARTPTS,afade=t=in:d=2,afade=t=out:st={bed_len - 3:.2f}:d=3,volume={BED_GAIN},"
       f"aformat=sample_fmts=fltp:channel_layouts=stereo:sample_rates=44100,adelay={int(bed_at * 1000)}|{int(bed_at * 1000)}[bed];"
       "[0:a]asplit[n1][n2];[bed][n2]sidechaincompress=threshold=0.02:ratio=10:attack=30:release=600[duck];[n1][duck]amix=inputs=2:normalize=0:duration=first[a]")
withbed = out.with_suffix(".bed.tmp.mp4")
subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(tmp), "-i", str(BED), "-i", str(BED), "-filter_complex", bed, "-map", "0:v", "-map", "[a]",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", str(withbed)], check=True)
normalise(withbed, out)
normalise(tmp, out.with_name(out.stem + "-clean.mp4"))
withbed.unlink()
tmp.unlink()
chip_png.unlink()

out.with_suffix(".segments.json").write_text(json.dumps(
    {"starts": {n: round(start[n], 3) for n in names}, "durations": {n: round(durs[n], 3) for n in names}, "crossfade": XF,
     "timelapse": [[round(a, 3), round(b, 3)] for a, b in ramps], "total": round(total, 3)}, indent=1))
print(f"wrote {out}: {probe(out, 'format=duration'):.2f} s (expected {total:.2f}); loudness {loudness(out):.1f} LUFS")
