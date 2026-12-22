"""Compose the demo-video opening (34.8 s, 1920x1080, 25 fps) from generated clips, stills and the live app.

Scenes: 1 the gate (cold open) then the dialog from clip 6, 2 the plate, 3 the map with the case figures, 4 the title card.
Narration lines are placed at fixed starts (measured speech ends are in lengths.json); captions are burned in at the bottom.
Usage: python3 compose_opening.py <work_dir> <slide-06.mp4> <out_silent.mp4>
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

K = 1.5                                  # the layout below is written in 1280x720 units; K scales it to the 1080p master
W, H, FPS = int(1280 * K), int(720 * K), 25
S = lambda v: int(round(v * K))
FONTS = Path("/private/tmp/claude-501/-Users-abdullahabtahi-Real-Time-Enterprise-Intelligence-Agent/43fd2efc-f165-4de7-bbe9-f8cae2f63279/scratchpad/fonts")
GROUND, INK, SIG = (14, 17, 22), (236, 235, 230), (157, 183, 207)
work, slide6, out = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
TOTAL = 34.8
XF = 0.25  # half-width of a scene crossfade, seconds


def smooth(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def decode(path, vf, start=0.0, dur=None):
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-ss", str(start)] + (["-t", str(dur)] if dur else []) + [
        "-i", str(path), "-vf", f"{vf},fps={FPS},scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.uint8).reshape(-1, H, W, 3)


def grade(frames, gain=1.35):
    """Pull the generated ground down to the page ground; keep the hairlines."""
    bg = np.percentile(frames[0].reshape(-1, 3), 25, axis=0)
    out_ = np.clip((frames.astype(np.float32) - bg) * gain, 0, 255) + np.array(GROUND, dtype=np.float32)
    return np.clip(out_, 0, 200).astype(np.uint8)   # cap the highlights: one generated light pulse blooms past the no-glow rule


def clamp_frame(frames, t):
    return frames[min(max(int(t * FPS), 0), len(frames) - 1)]


gate = grade(decode(work / "gate.mp4", "crop=1536:864:115:54"))
plate = grade(decode(work / "plate.mp4", "null"))
dialog = decode(slide6, "crop=1280:660:0:60", start=17.95, dur=2.6)
map_img = Image.open(work / "map.png").convert("RGB")
ORBIT = Path(__file__).resolve().parents[3] / "EIOS/web-prototype/public/landing/orbit"
orbit = [np.asarray(Image.open(ORBIT / f"f_{i:03d}.webp").convert("RGB").resize((int(H * 800 / 864), H), Image.LANCZOS)) for i in range(1, 82)]  # the landing hero's exploded stack


def find_flash(raw, t_log):
    p = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-t", str(t_log + 3), "-i", str(raw), "-vf", f"fps={FPS},scale=16:9,format=gray", "-f", "rawvideo", "-"],
                       capture_output=True)
    means = np.frombuffer(p.stdout, dtype=np.uint8).reshape(-1, 16 * 9).mean(axis=1)
    lo = max(0, int((t_log - 2) * FPS))
    i = lo + int(means[lo:].argmax())
    while i > lo and means[i - 1] > means[i] - 6:
        i -= 1
    return i / FPS


CAPS_EV = json.load(open(work / "land5" / "ev.json"))   # the tab tour: no scrolling, the section framed once
_raw = next((work / "land5").glob("*.webm"))
_f = next(e for e in CAPS_EV if e["name"] == "flash")["t"]
_go = next(e for e in CAPS_EV if e["name"] == "go")["t"]
caps_vid = decode(_raw, "null", start=find_flash(_raw, _f) + (_go - _f), dur=6.4)


def flatten_ground(frames):
    """The recorder's VP8 encode drifts the flat ground between frames (grey, purple, blocky);
    pin each frame's empty strip to the page ground and snap near-ground pixels onto it."""
    out_ = np.empty_like(frames)
    g = np.array(GROUND, dtype=np.float32)
    for i, fr in enumerate(frames):
        f = fr.astype(np.float32)
        bg = np.median(f[H - S(18):H - S(2), W // 8:W * 7 // 8].reshape(-1, 3), axis=0)
        f = f - bg + g
        d = np.abs(f - g).max(axis=2, keepdims=True)
        w = np.clip((d - 8) / 12, 0, 1)
        w = w * w * (3 - 2 * w)
        out_[i] = np.clip(g * (1 - w) + f * w, 0, 255).astype(np.uint8)
    return out_


caps_vid = flatten_ground(caps_vid)
CAPS_CLICKS = [(e["t"] - _go, e["bbox"]) for e in CAPS_EV if e["name"] == "click"]


def ken(img, keys, t):
    """keys: [(t, cx, cy, w)] in source pixels; crop of aspect 16:9, eased between keys."""
    cx, cy, w = keys[0][1:]
    for a, b in zip(keys, keys[1:]):
        if t >= a[0]:
            k = smooth((t - a[0]) / (b[0] - a[0]))
            cx, cy, w = (a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k, a[3] + (b[3] - a[3]) * k)
    h = w * 9 / 16
    x0 = min(max(cx - w / 2, 0), img.width - w)
    y0 = min(max(cy - h / 2, 0), img.height - h)
    return np.asarray(img.crop((int(x0), int(y0), int(x0 + w), int(y0 + h))).resize((W, H), Image.LANCZOS))


MAP_KEYS = [(0.0, 960, 580, 1700), (3.4, 780, 570, 1150), (6.0, 1700, 330, 860), (11.0, 1700, 330, 860)]


def scene1(t):
    g = clamp_frame(gate, t)
    if t < 0.4:  # up from black
        g = (g.astype(np.float32) * smooth(t / 0.4)).astype(np.uint8)
    if t >= 4.5:
        d = clamp_frame(dialog, t - 4.6)
        k = smooth((t - 4.5) / 0.25)
        return (g * (1 - k) + d * k).astype(np.uint8)
    return g


def scene2(t):
    return clamp_frame(plate, t)


def scene3(t):
    return ken(map_img, MAP_KEYS, t)


def orbit_at(t, span=4.6):
    """Frames 50 to 81 of the landing orbit: the arrow rises the whole way (frames 15 to 50 pull it back down, which reads as reversing).
    Neighbouring frames are blended so the turn never steps."""
    x = 49 + min(max(t / span, 0.0), 1.0) * 31
    i = min(int(x), 79)
    return (orbit[i].astype(np.float32) * (1 - (x - i)) + orbit[i + 1].astype(np.float32) * (x - i))


def text_layer(t):
    """Left half: 'This is' small, 'EIOS' huge, a hairline, the long name. Each line eases in as it is spoken."""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    f_small = ImageFont.truetype(str(FONTS / "Schibsted.ttf"), S(56))
    f_tag = ImageFont.truetype(str(FONTS / "Schibsted.ttf"), S(40))
    f_big = ImageFont.truetype(str(FONTS / "Schibsted.ttf"), S(250))
    f_mono = ImageFont.truetype(str(FONTS / "JBMono.ttf"), S(17))
    a1, a2, a3 = smooth((t - 0.2) / 0.5), smooth((t - 0.55) / 0.6), smooth((t - 1.3) / 0.6)
    d.text((S(70), S(222 + (1 - a1) * 14)), "THIS IS", font=f_small, fill=SIG + (int(255 * a1),), anchor="ls")
    d.text((S(58 - (1 - a2) * 26), S(438)), "EIOS", font=f_big, fill=INK + (int(255 * a2),), anchor="ls")
    d.rectangle((S(70), S(478), S(70) + int(S(420) * a3), S(478) + 1), fill=INK + (int(110 * a3),))
    d.text((S(70), S(516)), "ENTERPRISE INTELLIGENCE OPERATING SYSTEM", font=f_mono, fill=INK + (int(150 * a3),), anchor="ls")
    a4 = smooth((t - 2.0) / 0.6)
    d.text((S(70), S(596)), "AI proposes. People decide.", font=f_tag, fill=SIG + (int(255 * a4),), anchor="ls")
    return lay


def scene4(t):
    stack = np.zeros((H, W, 3), dtype=np.float32)
    o = orbit_at(t)
    x0 = W - o.shape[1] + S(24)
    vis = min(o.shape[1], W - x0)
    stack[:, x0:x0 + vis] = o[:, :vis]     # the stack may run a little past the right edge
    g = np.array(GROUND, dtype=np.float32)
    fade = smooth(t / 0.7)
    scr = 255 - (255 - g) * (255 - stack * fade) / 255     # screen blend over the ground
    frame = Image.fromarray(np.clip(scr, 0, 255).astype(np.uint8)).convert("RGBA")
    return np.asarray(Image.alpha_composite(frame, text_layer(t)).convert("RGB"))


def scene5(t):
    img = Image.fromarray(clamp_frame(caps_vid, t)).convert("RGBA")
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for tc, bb in CAPS_CLICKS:
        k = (t - tc) / 0.7
        if 0 <= k <= 1:
            cx, cy = (bb["x"] + bb["width"] / 2) * W / 1920, (bb["y"] + bb["height"] / 2) * W / 1920
            r = S(14 + 54 * smooth(k))
            d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=SIG + (int(255 * (1 - k)),), width=S(4))
    return np.asarray(Image.alpha_composite(img, ov).convert("RGB"))


SCENES = [(0.0, 7.0, scene1), (7.0, 13.0, scene2), (13.0, 24.0, scene3), (24.0, 28.6, scene4), (28.6, TOTAL, scene5)]


def base(t):
    for i, (a, b, fn) in enumerate(SCENES):
        if t < b or i == len(SCENES) - 1:
            if i + 1 < len(SCENES) and t > b - XF:
                k = smooth((t - (b - XF)) / (2 * XF))
                na, nb, nfn = SCENES[i + 1]
                return (fn(t - a).astype(np.float32) * (1 - k) + nfn(max(t - na, 0)).astype(np.float32) * k).astype(np.uint8)
            if i > 0 and t < a + XF:
                pa, pb, pfn = SCENES[i - 1]
                k = smooth((t - (a - XF)) / (2 * XF))
                return (pfn(t - pa).astype(np.float32) * (1 - k) + fn(t - a).astype(np.float32) * k).astype(np.uint8)
            return fn(t - a)
    return SCENES[-1][2](t - SCENES[-1][0])


CAPS = [  # (group, t0, t1, text, size)
    ("a", 3.0, 7.0, "Why did the AI just stop?", 46),
    ("b", 7.6, 12.9, "AI can answer anything. In a bank, that is the risk.", 38),
    ("c", 13.3, 15.2, "You’re the investigator on duty.", 38),
    ("c", 15.3, 17.7, "A shared login in Nigeria just lit up.", 38),
    ("c", 17.7, 20.2, "22 accounts. 8 countries.", 38),
    ("c", 20.2, 23.6, "$7,800 waiting to leave.", 38),
]


def captions(frame, t):
    img = Image.fromarray(frame).convert("RGBA")
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for g in sorted({c[0] for c in CAPS}):
        grp = [c for c in CAPS if c[0] == g]
        g0, g1 = grp[0][1], grp[-1][2]
        if g0 <= t < g1:
            bar = smooth((t - g0) / 0.25) * (1 - smooth((t - (g1 - 0.25)) / 0.25))
            d.rectangle((0, H - S(96), W, H), fill=GROUND + (int(225 * bar),))
    for g, t0, t1, text, size in CAPS:
        if t0 <= t < t1:
            fade = smooth((t - t0) / 0.2) * (1 - smooth((t - (t1 - 0.2)) / 0.2))
            tl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(tl).text((S(48), H - S(48)), text, font=ImageFont.truetype(str(FONTS / "Schibsted.ttf"), S(size)), fill=INK + (int(255 * fade),), anchor="lm")
            ov = Image.alpha_composite(ov, tl)
    return Image.alpha_composite(img, ov).convert("RGB")


enc = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
for n in range(int(TOTAL * FPS)):
    t = n / FPS
    enc.stdin.write(captions(base(t), t).tobytes())
enc.stdin.close()
enc.wait()
print("wrote", out)
