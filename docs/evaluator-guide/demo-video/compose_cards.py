"""Compose the demo-video chapter cards and the closing (1920x1080, 25 fps) with their audio.

Cards: a Magnific wireframe clip on the right, the step verb on the left, the guide's step rail along the bottom, one voice line.
Closing: the chain clip with three captions, then the EIOS frame (the opening's bookend) and the demo-data line.
The layout is written in 1280x720 units and scaled by K; the cards carry no fade of their own, the assembler dissolves them in and out.
Usage: python3 compose_cards.py <work_dir> <out_dir> [card1|card2|card3|closing ...]
work_dir holds trip.mp4 doc.mp4 lev.mp4 chn.mp4, V1-V3.mp3, E1.mp3, E2.mp3, endmusic.mp3.
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

K = 1.5
W, H, FPS = int(1280 * K), int(720 * K), 25
S = lambda v: int(round(v * K))
FONTS = Path("/private/tmp/claude-501/-Users-abdullahabtahi-Real-Time-Enterprise-Intelligence-Agent/43fd2efc-f165-4de7-bbe9-f8cae2f63279/scratchpad/fonts")
ORBIT = Path(__file__).resolve().parents[3] / "EIOS/web-prototype/public/landing/orbit"
GROUND, INK, SIG = (14, 17, 22), (236, 235, 230), (157, 183, 207)
work, outdir = Path(sys.argv[1]), Path(sys.argv[2])
only = set(sys.argv[3:])
SANS, MONO = str(FONTS / "Schibsted.ttf"), str(FONTS / "JBMono.ttf")
RAIL = [("02", "Ask the map"), ("03", "Test its honesty"), ("04", "Open the case"), ("05", "Write the report"), ("06", "Freeze it")]
CARD_DUR, VOICE_AT = 5.0, 0.55
G = np.array(GROUND, dtype=np.float32)


def smooth(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def font(path, size):
    return ImageFont.truetype(path, size)


def decode(path, w, h, start=0.0, dur=None):
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-ss", str(start)] + (["-t", str(dur)] if dur else []) + [
        "-i", str(path), "-vf", f"fps={FPS},scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.uint8).reshape(-1, h, w, 3)


def grade(frames, gain=1.35, gate=(9, 25), cap=200):
    """Pull the generated ground down to the page ground, gate the noise and vignette to it, cap the highlights (the no-glow rule)."""
    bg = np.percentile(frames[0].reshape(-1, 3), 25, axis=0)
    d = frames.astype(np.float32) - bg
    w = np.clip((d.max(axis=3, keepdims=True) - gate[0]) / (gate[1] - gate[0]), 0, 1)
    w = w * w * (3 - 2 * w)
    out_ = np.clip(d * gain, 0, 255) * w + G
    return np.clip(out_, 0, cap).astype(np.uint8)


def clamp(frames, t):
    return frames[min(max(int(t * FPS), 0), len(frames) - 1)]


def screen(stack, fade=1.0):
    """Screen-blend a near-black art layer over the ground."""
    return 255 - (255 - G) * (255 - (stack - G).clip(0, 255) * fade) / 255


def mux(silent, audio_cmd_inputs, filt, dur, out):
    """audio_cmd_inputs: list of (path, delay_ms, volume). Writes video + audio of exactly dur seconds."""
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(silent)]
    for p, _, _ in audio_cmd_inputs:
        cmd += ["-i", str(p)]
    cmd += ["-filter_complex", filt, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", str(dur), str(out)]
    subprocess.run(cmd, check=True)


def encode(frame_fn, dur, out):
    enc = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", str(out)], stdin=subprocess.PIPE)
    for n in range(int(round(dur * FPS))):
        enc.stdin.write(np.ascontiguousarray(frame_fn(n / FPS)).tobytes())
    enc.stdin.close()
    if enc.wait() != 0:
        raise SystemExit(f"encode failed: {out}")


# ---------------------------------------------------------------- cards
def rail_layer(active, t):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    a = int(255 * smooth(t / 0.4))
    x0, x1, y = S(64), W - S(64), S(628)
    d.line((x0, y, x1, y), fill=INK + (int(40 * a / 255),), width=2)
    col = (x1 - x0) / len(RAIL)
    for i, (n, label) in enumerate(RAIL):
        x = x0 + col * i
        on = i == active
        d.line((x, y - S(10), x, y), fill=(SIG if on else INK) + (a if on else int(90 * a / 255),), width=3 if on else 2)
        d.text((x, y + S(30)), n, font=font(MONO, S(15)), fill=SIG + (a,), anchor="ls")
        d.text((x, y + S(58)), label, font=font(SANS, S(22)), fill=INK + (a if on else int(120 * a / 255),), anchor="ls")
    return lay


def card_text_layer(spec, t):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.text((S(64), S(62)), "EIOS", font=font(MONO, S(17)), fill=INK + (int(150 * smooth(t / 0.4)),), anchor="ls")
    f_v, f_s = font(SANS, S(78)), font(SANS, S(30))
    y = 292
    for i, line in enumerate(spec["verb"]):
        a = smooth((t - 0.3 - 0.18 * i) / 0.55)
        d.text((S(60 - (1 - a) * 18), S(y + 92 * i + (1 - a) * 12)), line, font=f_v, fill=INK + (int(255 * a),), anchor="ls")
    a = smooth((t - 1.5) / 0.6)
    d.text((S(64), S(y + 92 * len(spec["verb"]) + 34 - (1 - a) * 8)), spec["sub"], font=f_s, fill=INK + (int(170 * a),), anchor="ls")
    return Image.alpha_composite(lay, rail_layer(spec["active"], t))


def make_card(spec):
    cw, ch = S(spec["w"]), S(spec["h"])
    vis = grade(decode(work / spec["video"], cw, ch, dur=CARD_DUR))

    def frame(t):
        stack = np.broadcast_to(G, (H, W, 3)).copy()
        v = clamp(vis, t).astype(np.float32)
        x0, y0 = S(spec["cx"]) - cw // 2, S(spec["cy"]) - ch // 2
        mask = np.ones((ch, cw, 1), dtype=np.float32)
        ramp = np.clip(np.arange(cw) / S(140.0), 0, 1)[None, :, None]
        mask = mask * (ramp * ramp * (3 - 2 * ramp))
        xs, xe = max(x0, 0), min(x0 + cw, W)
        stack[y0:y0 + ch, xs:xe] = (G * (1 - mask) + v * mask)[:, xs - x0:xe - x0]
        base = screen(stack, smooth(t / 0.5))
        img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).convert("RGBA")
        out_ = np.asarray(Image.alpha_composite(img, card_text_layer(spec, t)).convert("RGB")).astype(np.float32)
        return np.clip(out_, 0, 255).astype(np.uint8)

    silent = outdir / f"{spec['key']}.silent.mp4"
    encode(frame, CARD_DUR, silent)
    mux(silent, [(work / spec["voice"], 0, 1)],
        f"[1:a]adelay={int(VOICE_AT * 1000)}|{int(VOICE_AT * 1000)},apad=whole_dur={CARD_DUR}[a]", CARD_DUR, outdir / f"{spec['key']}.mp4")
    silent.unlink()
    print("wrote", outdir / f"{spec['key']}.mp4")


CARDS = {
    "card1": dict(key="card1", video="trip.mp4", voice="V1.mp3", verb=["Try to catch", "it out."], sub="Ask it what it should refuse.", active=1, w=800, h=450, cx=870, cy=340),
    "card2": dict(key="card2", video="doc.mp4", voice="V2.mp3", verb=["Now, the", "report."], sub="Turn the evidence into a filing.", active=3, w=1000, h=562, cx=900, cy=330),
    "card3": dict(key="card3", video="lev.mp4", voice="V3.mp3", verb=["Now ask it", "to act."], sub="Stage a hold. Authorize it yourself.", active=4, w=1100, h=619, cx=900, cy=340),
}


# ---------------------------------------------------------------- closing
CLOSE_A, CLOSE_TOTAL, XF = 7.4, 14.6, 0.3
E2_AT = 7.55
CAPS = [(0.75, 2.6, "The AI proposed."), (2.7, 4.45, "Two people decided."), (4.5, 7.3, "The record can’t be quietly changed.")]


def make_closing():
    chain = grade(decode(work / "chn.mp4", W, H, dur=5.04), gain=1.15, gate=(26, 52), cap=175)   # the clip blooms: gate the halo, lower the cap
    orbit = [np.asarray(Image.open(ORBIT / f"f_{i:03d}.webp").convert("RGB").resize((int(H * 800 / 864), H), Image.LANCZOS)) for i in range(50, 82)]

    def scene_a(t):
        img = clamp(chain, t)
        if t > 5.0:      # hold the last frame, drifting in a little
            k = (t - 5.0) / (CLOSE_A - 5.0)
            im = Image.fromarray(chain[-1]).resize((int(W * (1 + 0.04 * k)), int(H * (1 + 0.04 * k))), Image.LANCZOS)
            x, y = (im.width - W) // 2, (im.height - H) // 2
            img = np.asarray(im.crop((x, y, x + W, y + H)))
        return np.asarray(screen(img.astype(np.float32), smooth(t / 0.6))).astype(np.uint8)

    def orbit_at(t, span=3.2):
        x = min(max(t / span, 0.0), 1.0) * 30
        i = min(int(x), 30)
        return orbit[i].astype(np.float32) * (1 - (x - i)) + orbit[i + 1].astype(np.float32) * (x - i)

    def scene_b(t):
        stack = np.zeros((H, W, 3), dtype=np.float32)
        o = orbit_at(t)
        x0 = W - o.shape[1] + S(24)
        vis = min(o.shape[1], W - x0)
        stack[:, x0:x0 + vis] = o[:, :vis]
        img = Image.fromarray(np.clip(255 - (255 - G) * (255 - stack * smooth(t / 0.5)) / 255, 0, 255).astype(np.uint8)).convert("RGBA")
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        a1, a2, a3, a4, a5 = (smooth((t - s) / 0.5) for s in (0.1, 0.35, 0.9, 1.5, 3.0))
        d.text((S(70), S(222 + (1 - a1) * 14)), "THIS IS", font=font(SANS, S(56)), fill=SIG + (int(255 * a1),), anchor="ls")
        d.text((S(58 - (1 - a2) * 26), S(438)), "EIOS", font=font(SANS, S(250)), fill=INK + (int(255 * a2),), anchor="ls")
        d.rectangle((S(70), S(478), S(70) + int(S(420) * a3), S(478) + 1), fill=INK + (int(110 * a3),))
        d.text((S(70), S(516)), "ENTERPRISE INTELLIGENCE OPERATING SYSTEM", font=font(MONO, S(17)), fill=INK + (int(150 * a3),), anchor="ls")
        d.text((S(70), S(596)), "AI proposes. People decide.", font=font(SANS, S(40)), fill=SIG + (int(255 * a4),), anchor="ls")
        d.text((S(70), S(672)), "Built for the AI Builder Cup.  Demo data.", font=font(MONO, S(20)), fill=INK + (int(205 * a5),), anchor="ls")
        return np.asarray(Image.alpha_composite(img, lay).convert("RGB"))

    def captions(frame, t):
        img = Image.fromarray(frame).convert("RGBA")
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        g0, g1 = CAPS[0][0], CAPS[-1][1]
        if g0 <= t < g1:
            bar = smooth((t - g0) / 0.25) * (1 - smooth((t - (g1 - 0.25)) / 0.25))
            ImageDraw.Draw(ov).rectangle((0, H - S(96), W, H), fill=GROUND + (int(225 * bar),))
        for t0, t1, text in CAPS:
            if t0 <= t < t1:
                fade = smooth((t - t0) / 0.2) * (1 - smooth((t - (t1 - 0.2)) / 0.2))
                tl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                ImageDraw.Draw(tl).text((S(48), H - S(48)), text, font=font(SANS, S(38)), fill=INK + (int(255 * fade),), anchor="lm")
                ov = Image.alpha_composite(ov, tl)
        return np.asarray(Image.alpha_composite(img, ov).convert("RGB"))

    def frame(t):
        if t < CLOSE_A - XF:
            f = scene_a(t)
        elif t < CLOSE_A + XF:
            k = smooth((t - (CLOSE_A - XF)) / (2 * XF))
            f = (scene_a(t).astype(np.float32) * (1 - k) + scene_b(max(t - CLOSE_A, 0)).astype(np.float32) * k).astype(np.uint8)
        else:
            f = scene_b(t - CLOSE_A)
        f = captions(f, t)
        end = 1 - smooth((t - (CLOSE_TOTAL - 0.9)) / 0.9)
        return np.clip(G * (1 - end) + f.astype(np.float32) * end, 0, 255).astype(np.uint8)

    silent = outdir / "closing.silent.mp4"
    encode(frame, CLOSE_TOTAL, silent)
    filt = (f"[1:a]adelay=800|800[v1];[2:a]adelay={int(E2_AT * 1000)}|{int(E2_AT * 1000)}[v2];"
            f"[3:a]volume=0.22,afade=t=in:d=1.0,afade=t=out:st={CLOSE_TOTAL - 3.0}:d=3.0[m];"
            f"[v1][v2][m]amix=inputs=3:normalize=0:duration=longest,apad=whole_dur={CLOSE_TOTAL}[a]")
    mux(silent, [(work / "E1.mp3", 0, 1), (work / "E2.mp3", 0, 1), (work / "endmusic.mp3", 0, 1)], filt, CLOSE_TOTAL, outdir / "closing.mp4")
    silent.unlink()
    print("wrote", outdir / "closing.mp4")


outdir.mkdir(parents=True, exist_ok=True)
for k, spec in CARDS.items():
    if not only or k in only:
        make_card(spec)
if not only or "closing" in only:
    make_closing()
