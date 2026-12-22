"""Post-production for an evaluator-guide clip: camera zoom, pointer, spotlight, step badges, captions.

Reads a raw 1920x1080 recording plus events.json (what was clicked, when, where), draws everything in output space
so text stays sharp, and writes a silent H.264 mp4. Narration is muxed afterwards (mux_audio.py).

Usage: python3 compose.py <slide2|...> <raw.webm> <events.json> <out.mp4>
"""
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont

SRC_W, SRC_H = 1920, 1080
OUT_W, OUT_H, FPS = 1280, 720, 25  # Playwright records at 25 fps; resampling to 30 duplicates frames and judders
FONTS = Path("/private/tmp/claude-501/-Users-abdullahabtahi-Real-Time-Enterprise-Intelligence-Agent/43fd2efc-f165-4de7-bbe9-f8cae2f63279/scratchpad/fonts")
SIG, GROUND, INK = (157, 183, 207), (14, 17, 22), (236, 235, 230)
MOVE = 0.9  # seconds a camera move takes
DISSOLVE = 0.35  # seconds to dissolve across a whole-screen flip


def font(name, size):
    return ImageFont.truetype(str(FONTS / name), size)


def smooth(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def camera_at(keys, t):
    """keys: [{t, cx, cy, w}] where t is when the camera ARRIVES; it starts moving MOVE seconds earlier."""
    cur = keys[0]
    cx, cy, w = cur["cx"], cur["cy"], cur["w"]
    for prev, nxt in zip(keys, keys[1:]):
        k = smooth((t - (nxt["t"] - MOVE)) / MOVE)
        if t >= nxt["t"] - MOVE:
            cx = prev["cx"] + (nxt["cx"] - prev["cx"]) * k
            cy = prev["cy"] + (nxt["cy"] - prev["cy"]) * k
            w = prev["w"] + (nxt["w"] - prev["w"]) * k
    h = w * SRC_H / SRC_W
    x0 = min(max(cx - w / 2, 0), SRC_W - w)
    y0 = min(max(cy - h / 2, 0), SRC_H - h)
    return x0, y0, w, h


def cursor_path(events, offset, clicks=None, start=None, aim=(0.5, 0.5)):
    """Pointer positions: glides to the aim point of each clicked element (the centre by default), arriving just before the click."""
    pts = [(0.0, start or (SRC_W * 0.5, SRC_H * 0.5))]
    for e in events:
        if e.get("bbox") and (e["name"] in clicks if clicks else e["name"] != "send"):
            b = e["bbox"]
            pts.append((e["t"] + offset, (b["x"] + b["width"] * aim[0], b["y"] + b["height"] * aim[1])))
    return pts


def draw_badge(ov, cx, cy, label, alpha, f_num, r=20):
    """A numbered disc drawn opaque on its own tile, then faded as one piece (text and disc never fade apart)."""
    tile = Image.new("RGBA", (2 * r, 2 * r), (0, 0, 0, 0))
    td = ImageDraw.Draw(tile)
    td.ellipse((0, 0, 2 * r - 1, 2 * r - 1), fill=SIG + (255,))
    td.text((r, r), label, font=f_num, fill=GROUND + (255,), anchor="mm")
    tile.putalpha(tile.getchannel("A").point(lambda v: int(v * alpha)))
    ov.paste(tile, (int(cx - r), int(cy - r)), tile)


def cursor_at(pts, t):
    pos = pts[0][1]
    for (t0, p0), (t1, p1) in zip(pts, pts[1:]):
        if t >= t1:
            pos = p1
        elif t >= t1 - 0.8:
            k = smooth((t - (t1 - 0.8)) / 0.8)
            pos = (p0[0] + (p1[0] - p0[0]) * k, p0[1] + (p1[1] - p0[1]) * k)
            break
        else:
            break
    return pos


def draw_arrow(d, x, y, s=1.0):
    pts = [(0, 0), (0, 26), (7, 20), (12, 31), (17, 29), (12, 18), (21, 18)]
    pts = [(x + px * s * 1.1, y + py * s * 1.1) for px, py in pts]
    d.polygon(pts, fill=(255, 255, 255, 255), outline=(14, 17, 22, 255))


def render(raw, events, scene, out):
    offset = scene["offset"]
    cam = scene["camera"]
    aim = scene.get("aim", (0.5, 0.5))
    cur = cursor_path(events, offset, scene.get("clicks"), scene.get("cursor0"), aim)
    f_cap = font("Schibsted.ttf", 32)
    f_num = font("JBMono.ttf", 26)
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(raw), "-vf", f"fps={FPS}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                           stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OUT_W}x{OUT_H}", "-r", str(FPS),
                            "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p",
                            "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
    n, size = 0, SRC_W * SRC_H * 3
    prev_g = prev_img = cut_from = None
    cut_t = -1.0
    t_end = scene["end"]
    while True:
        buf = dec.stdout.read(size)
        if len(buf) < size:
            break
        t = n / FPS
        n += 1
        if t < scene["start"]:
            continue
        if t > t_end:
            break
        tt = t - scene["start"]
        img = Image.frombuffer("RGB", (SRC_W, SRC_H), buf, "raw", "RGB", 0, 1)
        # a whole-screen flip (light page to dark theater and back) happens in one source frame: dissolve it
        g = np.asarray(img.convert("L").resize((160, 90)), dtype=np.int16)
        if scene.get("dissolve", True) and prev_g is not None and np.abs(g - prev_g).mean() > 60:
            cut_t, cut_from = t, prev_img
        prev_g, prev_img_next = g, img
        if cut_from is not None and t - cut_t < DISSOLVE:
            img = Image.blend(cut_from, img, smooth((t - cut_t) / DISSOLVE))
        prev_img = prev_img_next
        x0, y0, w, h = camera_at(cam, t)
        S = OUT_W / w
        frame = img.crop((int(x0), int(y0), int(x0 + w), int(y0 + h))).resize((OUT_W, OUT_H), Image.LANCZOS).convert("RGBA")
        to_out = lambda px, py: ((px - x0) * S, (py - y0) * S)
        ov = Image.new("RGBA", (OUT_W, OUT_H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        # spotlight + badge around each marked element. Dimming is one shared layer (the strongest dim wins),
        # so two overlapping marks never overwrite each other and the frame never pops bright between them.
        dim_a = Image.new("L", (OUT_W, OUT_H), 0)
        lit = []
        for m in scene["marks"]:
            e = [x for x in events if x["name"] == m["event"]][m.get("nth", 0)]
            pre, post = m.get("pre", 1.4), m.get("post", 0.9)
            a = smooth((t - (e["t"] + offset - pre)) / 0.5) * (1 - smooth((t - (e["t"] + offset + post)) / 0.4))
            if a <= 0:
                continue
            b = e["bbox"]
            pad = m.get("pad", 10)
            ax, ay = to_out(b["x"] - pad, b["y"] - pad)
            bx, by = to_out(b["x"] + b["width"] + pad, b["y"] + b["height"] + pad)
            layer = Image.new("L", (OUT_W, OUT_H), int(78 * a))
            ImageDraw.Draw(layer).rounded_rectangle((ax, ay, bx, by), 10, fill=0)
            dim_a = ImageChops.lighter(dim_a, layer)
            lit.append((m, a, ax, ay, bx, by))
        ov.paste(Image.new("RGBA", (OUT_W, OUT_H), (0, 0, 0, 255)), (0, 0), dim_a)
        for m, a, ax, ay, bx, by in lit:
            d.rounded_rectangle((ax, ay, bx, by), 10, outline=SIG + (int(255 * a),), width=3)
            if m.get("badge"):
                draw_badge(ov, ax - 6, ay - 6, m["badge"], a, f_num)
        # click ripple
        for e in events:
            if e.get("bbox") and (e["name"] in scene["clicks"] if scene.get("clicks") else e["name"] != "send"):
                k = (t - (e["t"] + offset)) / 0.6
                if 0 <= k <= 1:
                    b = e["bbox"]
                    rx, ry = to_out(b["x"] + b["width"] * aim[0], b["y"] + b["height"] * aim[1])
                    r = 14 + 46 * smooth(k)
                    d.ellipse((rx - r, ry - r, rx + r, ry + r), outline=SIG + (int(255 * (1 - k)),), width=4)
        # pointer
        px, py = to_out(*cursor_at(cur, t))
        draw_arrow(d, px, py)
        # caption bar: it stays up across the whole captioned stretch (a bar that fades between lines leaves light text on a light page)
        caps = scene["captions"]
        top = scene.get("cap_pos") == "top"
        y0, y1 = (0, 56) if top else (OUT_H - 92, OUT_H)
        cy = (y0 + y1) // 2
        if caps and caps[0]["t0"] <= tt < caps[-1]["t1"]:
            bar = 1.0 if caps[0]["t0"] < 0.05 else smooth((tt - caps[0]["t0"]) / 0.25)
            bar *= 1 - smooth((tt - (caps[-1]["t1"] - 0.25)) / 0.25)
            d.rectangle((0, y0, OUT_W, y1), fill=GROUND + (int((235 if top else 225) * bar),))
        cap = next((c for c in caps if c["t0"] <= tt < c["t1"]), None)
        if cap:
            fade = smooth((tt - cap["t0"]) / 0.25) * (1 - smooth((tt - (cap["t1"] - 0.25)) / 0.25))
            x = 36
            if cap.get("n"):
                draw_badge(ov, x + 20, cy, cap["n"], fade, f_num)
                x += 60
            tl = Image.new("RGBA", (OUT_W, OUT_H), (0, 0, 0, 0))
            ImageDraw.Draw(tl).text((x, cy), cap["text"], font=f_cap, fill=INK + (int(255 * fade),), anchor="lm")
            ov = Image.alpha_composite(ov, tl)
        frame = Image.alpha_composite(frame, ov).convert("RGB")
        enc.stdin.write(frame.tobytes())
    enc.stdin.close()
    enc.wait()
    dec.kill()
    print(f"wrote {out} ({n} frames read)")


def slide2_scene(events, raw):
    ev = lambda n, k=0: [e for e in events if e["name"] == n][k]
    flash_video, level, base = find_flash(raw, ev("flash")["t"])
    o = flash_video - ev("flash")["t"]
    print(f"calibration: flash at video {flash_video:.2f}s (brightness {level:.0f} vs typical {base:.0f}), offset {o:.3f}s")
    assert level - base > 8, "flash not found"
    lines = {e["n"]: e["t"] for e in events if e["name"] == "line"}
    t = lambda x: x + o
    start = t(ev("go")["t"])
    s = lambda x: t(x) - start
    mid = lambda e: (e["bbox"]["x"] + e["bbox"]["width"] / 2, e["bbox"]["y"] + e["bbox"]["height"] / 2)
    # zoom never closer than 1.3x (crop width 1000 of 1280); camera_at keeps the crop inside the frame
    cam = [
        {"t": start, "cx": 640, "cy": 360, "w": 1280},
        {"t": t(ev("tab")["t"]) - 0.2, "cx": mid(ev("tab"))[0] + 250, "cy": mid(ev("tab"))[1] + 150, "w": 1000},
        {"t": t(ev("nigeria")["t"]) - 0.2, "cx": mid(ev("nigeria"))[0], "cy": mid(ev("nigeria"))[1] + 100, "w": 1000},
        {"t": t(ev("ask")["t"]) - 0.2, "cx": 860, "cy": 420, "w": 1000},
        {"t": t(ev("input")["t"]) - 0.3, "cx": 500, "cy": 400, "w": 1000},
        {"t": t(ev("end")["t"]) - 0.2, "cx": 640, "cy": 360, "w": 1280},
    ]
    order = [1, 2, 3, 7, 4, 5, 6]
    texts = {1: (None, "You are in Geospatial, the map view"), 2: ("1", "Open Login vs KYC, then select Nigeria"),
             3: ("2", "Press the round Ask button"), 7: (None, "Tip: dock the chat to the left"),
             4: ("3", "Type the question, press Enter"), 5: (None, "It reads the data, then answers with figures and sources"),
             6: (None, "Scroll down: sources, and the Verify figures button")}
    caps = []
    for i, n in enumerate(order):
        t1 = s(lines[order[i + 1]]) - 0.1 if i + 1 < len(order) else s(ev("end")["t"])
        cap = {"t0": max(0.1, s(lines[n]) - 0.1), "t1": t1, "text": texts[n][1]}
        if texts[n][0]:
            cap["n"] = texts[n][0]
        caps.append(cap)
    marks = [
        {"event": "tab", "badge": "1", "pre": 0.5, "post": 1.0},
        {"event": "nigeria", "pad": 8, "pre": 0.5, "post": 1.3},
        {"event": "ask", "badge": "2", "pad": 12, "pre": 0.5, "post": 1.3},
        {"event": "dock", "pad": 10, "pre": 0.5, "post": 1.3},
        {"event": "input", "badge": "3", "pad": 8, "pre": 0.3, "post": 3.0},
        {"event": "verify_seen", "pad": 6, "pre": 0.1, "post": 2.2},
    ]
    return {"offset": o, "start": start, "end": t(ev("end")["t"]), "camera": cam, "captions": caps, "marks": marks,
            "clicks": {"tab", "nigeria", "ask", "dock", "input"}, "cap_pos": "top", "src": (1280, 720),
            "lines": {n: s(x) for n, x in lines.items()}}


def find_flash(raw, t_log):
    """Video time (s) of the white calibration flash: the brightest frame within 2 s of where it was logged."""
    p = subprocess.run(["ffmpeg", "-v", "error", "-t", str(t_log + 3), "-i", str(raw), "-vf", f"fps={FPS},scale=16:9,format=gray",
                        "-f", "rawvideo", "-"], capture_output=True)
    frames = np.frombuffer(p.stdout, dtype=np.uint8).reshape(-1, 16 * 9)
    means = frames.mean(axis=1)
    lo, hi = max(0, int((t_log - 2) * FPS)), len(means)
    window = means[lo:hi]
    i = lo + int(window.argmax())
    # the flash lasts about 5 frames: report its first frame
    while i > lo and means[i - 1] > means[i] - 6:
        i -= 1
    return i / FPS, float(means[i]), float(np.median(window))


def slide3_scene(events, raw):
    ev = lambda n, k=0: [e for e in events if e["name"] == n][k]
    flash_video, level, base = find_flash(raw, ev("flash")["t"])
    o = flash_video - ev("flash")["t"]
    print(f"calibration: flash at video {flash_video:.2f}s (brightness {level:.0f} vs typical {base:.0f}), offset {o:.3f}s")
    assert level - base > 8, "flash not found"
    lines = {e["n"]: e["t"] for e in events if e["name"] == "line"}
    t = lambda x: x + o
    start = t(ev("go")["t"])
    s = lambda x: t(x) - start
    # zoom never closer than 1.3x (crop width 985 of 1280) and always keeps the whole docked chat column in view
    cam = [
        {"t": start, "cx": 640, "cy": 360, "w": 1280},
        {"t": t(lines[2]) - 0.2, "cx": 500, "cy": 400, "w": 1000},
        {"t": t(lines[4]) - 0.2, "cx": 500, "cy": 390, "w": 1000},
        {"t": t(lines[7]) + 0.2, "cx": 640, "cy": 360, "w": 1280},
    ]
    caps = [
        {"t0": 0.1, "t1": s(lines[2]) - 0.1, "text": "Try to catch it out"},
        {"t0": s(lines[2]) - 0.1, "t1": s(lines[3]) - 0.1, "n": "1", "text": "Press Verify figures"},
        {"t0": s(lines[3]) - 0.1, "t1": s(lines[4]) - 0.1, "text": "Every figure is checked again"},
        {"t0": s(lines[4]) - 0.1, "t1": s(lines[5]) - 0.1, "n": "2", "text": "Ask something it should refuse"},
        {"t0": s(lines[5]) - 0.1, "t1": s(lines[6]) - 0.1, "text": "It refuses, and says what it can show"},
        {"t0": s(lines[6]) - 0.1, "t1": s(lines[7]) - 0.1, "text": "Now a question with no data behind it"},
        {"t0": s(lines[7]) - 0.1, "t1": s(ev("end")["t"]), "text": "It says so, instead of guessing"},
    ]
    marks = [
        {"event": "verify", "badge": "1", "pre": 0.6, "post": 0.8, "pad": 8},
        {"event": "derived", "pre": 0.1, "post": 3.0, "pad": 6},
        {"event": "input", "nth": 0, "badge": "2", "pre": 0.3, "post": 3.3, "pad": 8},
        {"event": "refusal", "pre": 0.1, "post": 5.6, "pad": 8},
        {"event": "nodata", "pre": 0.1, "post": 3.0, "pad": 8},
    ]
    return {"offset": o, "start": start, "end": t(ev("end")["t"]), "camera": cam, "captions": caps, "marks": marks,
            "clicks": {"verify", "input"}, "cap_pos": "top", "src": (1280, 720),
            "lines": {n: s(x) for n, x in lines.items()}}


def slide4_scene(events, raw):
    ev = lambda n, k=0: [e for e in events if e["name"] == n][k]
    flash_video, level, base = find_flash(raw, ev("flash")["t"])
    o = flash_video - ev("flash")["t"]
    print(f"calibration: flash at video {flash_video:.2f}s (brightness {level:.0f} vs typical {base:.0f}), offset {o:.3f}s")
    assert level - base > 8, "flash not found"
    lines = {e["n"]: e["t"] for e in events if e["name"] == "line"}
    t = lambda x: x + o
    start = t(ev("go")["t"])
    s = lambda x: t(x) - start
    # zoom never closer than 1.3x (crop width 1000 of 1280); the chat phase stays full frame so the Chat tab and the input are both in view
    cam = [
        {"t": start, "cx": 640, "cy": 360, "w": 1280},
        {"t": t(ev("workstations")["t"]) - 0.2, "cx": 330, "cy": 250, "w": 1000},
        {"t": t(ev("aml")["t"]) - 0.2, "cx": 480, "cy": 250, "w": 1000},
        {"t": t(ev("case")["t"]) - 0.2, "cx": 400, "cy": 380, "w": 1000},
        {"t": t(ev("clock")["t"]) - 0.1, "cx": 480, "cy": 390, "w": 1000},
        {"t": t(ev("inspector")["t"]) - 0.2, "cx": 800, "cy": 300, "w": 1000},
        {"t": t(ev("funnel")["t"]) + 0.8, "cx": 640, "cy": 340, "w": 1100},
        {"t": t(ev("esc")["t"]) + 0.3, "cx": 640, "cy": 360, "w": 1280},
        {"t": t(ev("answer")["t"]) + 0.4, "cx": 520, "cy": 410, "w": 1000},
        {"t": t(ev("end")["t"]) - 0.2, "cx": 640, "cy": 360, "w": 1280},
    ]
    order = [0, 1, 2, 3, 4, 5, 6, 7, 8]
    texts = {0: ("1", "Leave the map: open Workstations"), 1: ("1", "Open the AML Investigator"), 2: ("2", "Open the top case, scroll down"),
             3: (None, "Money is waiting to leave"), 4: ("3", "Press Theater, then Funnel"),
             5: (None, "Every account leads to the same device"), 6: ("4", "Leave with Esc, open Chat, ask the doubt"),
             7: (None, "It points past the login"), 8: (None, "A device, a payment, and a clock")}
    caps = []
    for i, n in enumerate(order):
        t1 = s(lines[order[i + 1]]) - 0.1 if i + 1 < len(order) else s(ev("end")["t"])
        cap = {"t0": max(0.1, s(lines[n]) - 0.1), "t1": t1, "text": texts[n][1]}
        if texts[n][0]:
            cap["n"] = texts[n][0]
        caps.append(cap)
    marks = [
        {"event": "workstations", "badge": "1", "pad": 8, "pre": 0.6, "post": 1.0},
        {"event": "aml", "pre": 0.5, "post": 1.0},
        {"event": "case", "badge": "2", "pad": 8, "pre": 0.4, "post": 1.2},
        {"event": "clock", "pad": 8, "pre": 0.2, "post": 5.6},
        {"event": "inspector", "pad": 6, "pre": 0.4, "post": 0.8},
        {"event": "theater", "badge": "3", "pad": 8, "pre": 0.6, "post": 1.2},
        {"event": "funnel", "pad": 6, "pre": 0.3, "post": 1.0},
        {"event": "device", "pad": 10, "pre": 0.3, "post": 5.0},
        {"event": "chat", "badge": "4", "pad": 8, "pre": 0.4, "post": 1.0},
        {"event": "input", "pad": 8, "pre": 0.3, "post": 4.2},
    ]
    return {"offset": o, "start": start, "end": t(ev("end")["t"]), "camera": cam, "captions": caps, "marks": marks,
            "clicks": {"workstations", "aml", "case", "inspector", "theater", "funnel", "chat", "input"}, "cap_pos": "top", "src": (1280, 720),
            "lines": {n: s(x) for n, x in lines.items()}}


def slide5_scene(events, raw):
    ev = lambda n, k=0: [e for e in events if e["name"] == n][k]
    flash_video, level, base = find_flash(raw, ev("flash")["t"])
    o = flash_video - ev("flash")["t"]
    print(f"calibration: flash at video {flash_video:.2f}s (brightness {level:.0f} vs typical {base:.0f}), offset {o:.3f}s")
    assert level - base > 8, "flash not found"
    lines = {e["n"]: e["t"] for e in events if e["name"] == "line"}
    t = lambda x: x + o
    start = t(ev("go")["t"])
    s = lambda x: t(x) - start
    # zoom never closer than 1.3x; full frame whenever a tab in the top bar is clicked so it stays under the caption-free area
    cam = [
        {"t": start, "cx": 640, "cy": 360, "w": 1280},
        {"t": t(ev("input")["t"]) - 0.4, "cx": 520, "cy": 420, "w": 1000},
        {"t": t(ev("passage")["t"]) - 0.4, "cx": 520, "cy": 400, "w": 1000},
        {"t": t(ev("chart")["t"]) - 0.1, "cx": 520, "cy": 420, "w": 1000},
        {"t": t(ev("composer")["t"]) - 0.5, "cx": 640, "cy": 360, "w": 1280},
        {"t": t(ev("narrative")["t"]) - 0.2, "cx": 980, "cy": 400, "w": 1000},
        {"t": t(ev("end")["t"]) - 0.2, "cx": 640, "cy": 360, "w": 1280},
    ]
    order = [1, 2, 3, 4, 5, 6, 7, 8]
    texts = {1: (None, "The bank must report it. What does the law say?"), 2: ("1", "Open Chat, ask for the regulation"),
             3: (None, "It quotes the law, with the page"), 4: ("2", "Now ask for a chart"),
             5: (None, "Money in, money out"), 6: ("3", "Open the SAR Composer"),
             7: (None, "The report is already drafted"), 8: (None, "Filing needs a second person to sign")}
    caps = []
    for i, n in enumerate(order):
        t1 = s(lines[order[i + 1]]) - 0.1 if i + 1 < len(order) else s(ev("end")["t"])
        cap = {"t0": max(0.1, s(lines[n]) - 0.1), "t1": t1, "text": texts[n][1]}
        if texts[n][0]:
            cap["n"] = texts[n][0]
        caps.append(cap)
    marks = [
        {"event": "chat", "badge": "1", "pad": 8, "pre": 0.5, "post": 1.0},
        {"event": "input", "pad": 8, "pre": 0.3, "post": 3.0},
        {"event": "passage", "pad": 6, "pre": 0.4, "post": 2.2},
        {"event": "input2", "badge": "2", "pad": 8, "pre": 0.3, "post": 3.0},
        {"event": "chart", "pad": 8, "pre": 0.2, "post": 6.0},
        {"event": "composer", "badge": "3", "pad": 8, "pre": 0.5, "post": 1.0},
        {"event": "narrative", "pad": 8, "pre": 0.2, "post": 3.8},
        {"event": "stage", "pad": 8, "pre": 0.2, "post": 5.5},
    ]
    return {"offset": o, "start": start, "end": t(ev("end")["t"]), "camera": cam, "captions": caps, "marks": marks,
            "clicks": {"chat", "input", "passage", "input2", "composer"}, "cap_pos": "top", "src": (1280, 720),
            "lines": {n: s(x) for n, x in lines.items()}}


def slide6_scene(events, raw):
    ev = lambda n, k=0: [e for e in events if e["name"] == n][k]
    flash_video, level, base = find_flash(raw, ev("flash")["t"])
    o = flash_video - ev("flash")["t"]
    print(f"calibration: flash at video {flash_video:.2f}s (brightness {level:.0f} vs typical {base:.0f}), offset {o:.3f}s")
    assert level - base > 8, "flash not found"
    lines = {e["n"]: e["t"] for e in events if e["name"] == "line"}
    t = lambda x: x + o
    start = t(ev("go")["t"])
    s = lambda x: t(x) - start
    mid = lambda e: (e["bbox"]["x"] + e["bbox"]["width"] / 2, e["bbox"]["y"] + e["bbox"]["height"] / 2)
    # zoom never closer than 1.3x (crop width 1000 of 1280). A top-bar tab click needs y0 <= ~20 so the tab clears the caption bar.
    cam = [
        {"t": start, "cx": 640, "cy": 360, "w": 1280},
        {"t": t(ev("tradeoff")["t"]) - 0.1, "cx": 420, "cy": 430, "w": 1000},
        {"t": t(ev("stage")["t"]) + 1.0, "cx": min(mid(ev("staged_card"))[0] + 120, 1000), "cy": 520, "w": 1000},
        {"t": t(ev("dialog")["t"]) - 0.2, "cx": 640, "cy": 360, "w": 1000},
        {"t": t(ev("shelf_close")["t"]) - 0.4, "cx": 640, "cy": 360, "w": 1280},
        {"t": t(ev("compliance")["t"]) + 0.9, "cx": 800, "cy": 300, "w": 1000},
        {"t": t(ev("verifier")["t"]) - 0.3, "cx": 800, "cy": 320, "w": 1000},
        {"t": t(ev("verify")["t"]) - 0.2, "cx": 830, "cy": 470, "w": 1000},   # lower, so the result cards clear the bottom edge
        {"t": t(ev("end")["t"]) - 0.2, "cx": 640, "cy": 360, "w": 1280},
    ]
    order = [1, 2, 3, 4, 5, 6, 7, 8, 9]
    texts = {1: (None, "The money is still waiting"), 2: (None, "First, the cost of acting"),
             3: ("1", "Stage the hold"), 4: ("2", "Now try to authorize it yourself"),
             5: (None, "It needs a second, different person"), 6: ("3", "Open Compliance & Audit"),
             7: (None, "Your request is already on record"), 8: ("4", "Verify the chain"),
             9: (None, "AI proposes. Two people decide.")}
    caps = []
    for i, n in enumerate(order):
        t1 = s(lines[order[i + 1]]) - 0.1 if i + 1 < len(order) else s(ev("end")["t"])
        cap = {"t0": max(0.1, s(lines[n]) - 0.1), "t1": t1, "text": texts[n][1]}
        if texts[n][0]:
            cap["n"] = texts[n][0]
        caps.append(cap)
    marks = [
        {"event": "tradeoff", "pad": 6, "pre": 0.2, "post": 3.6},
        {"event": "stage", "badge": "1", "pad": 8, "pre": 0.5, "post": 0.25},
        {"event": "staged_card", "pad": 6, "pre": 0.1, "post": 1.8},
        {"event": "authorize", "badge": "2", "pad": 8, "pre": 0.6, "post": -0.25},
        {"event": "dialog", "pad": 8, "pre": 0.2, "post": 5.0},
        {"event": "compliance", "badge": "3", "pad": 8, "pre": 0.6, "post": 1.0},
        {"event": "ledger", "pad": 8, "pre": 0.2, "post": 3.6},
        {"event": "banner", "pad": 6, "pre": 0.3, "post": 3.4},
        {"event": "verifier", "pad": 8, "pre": 0.5, "post": 1.0},
        {"event": "verify", "badge": "4", "pad": 8, "pre": 0.5, "post": 0.25},
        {"event": "result", "pad": 4, "pre": 0.2, "post": 5.0},
    ]
    return {"offset": o, "start": start, "end": t(ev("end")["t"]), "camera": cam, "captions": caps, "marks": marks,
            "clicks": {"dossier", "stage", "authorize", "cancel", "shelf_close", "compliance", "verifier", "verify"}, "cap_pos": "top",
            "dissolve": False,   # the dialog's dimming backdrop is not a screen flip: dissolving it ghosts the old frame
            "cursor0": mid(ev("ptr0")), "aim": (0.62, 0.55), "src": (1280, 720), "lines": {n: s(x) for n, x in lines.items()}}


if __name__ == "__main__":
    scene_name, raw, ev_path, out = sys.argv[1:5]
    events = json.load(open(ev_path))
    scene = {"slide2": slide2_scene, "slide3": slide3_scene, "slide4": slide4_scene, "slide5": slide5_scene, "slide6": slide6_scene}[scene_name](events, raw)
    SRC_W, SRC_H = scene.get("src", (SRC_W, SRC_H))
    if "lines" in scene:
        json.dump(scene["lines"], open(str(out) + ".lines.json", "w"))
    render(raw, events, scene, out)
