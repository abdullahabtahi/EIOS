"""Record the slide-2 flow paced to the narration, so sync holds by construction (same method as record_slide3.py).

Recorded natively at 1280x720. Every narration line's start and every clicked element's box go to events.json.
The chat is docked left on camera (the tip), so slide 3 begins from the same screen.

Usage: python3 record_slide2.py <out_dir> <lengths.json>   (web on 3012, gateway on 8002, live model)
"""
import json
import sys
import time

from playwright.sync_api import sync_playwright

out, lengths_path = sys.argv[1], sys.argv[2]
L = json.load(open(lengths_path))
speech = lambda n: L[f"L{n}"]["speech_end"]
QUESTION = "Why is this exit suspicious, and who else is in its ring?"
events = []
T0 = None
now = lambda: round(time.time() - T0, 2)

SMOOTH_SCROLL = """(ms) => new Promise(done => {
    const i = document.querySelector('textarea, input[placeholder*="Ask about"]');
    let root = i; while (root && !(root.innerText || '').includes('Geospatial Agent')) root = root.parentElement;
    const cand = [...(root || document).querySelectorAll('*')].filter(e => {
        const o = getComputedStyle(e).overflowY; return (o === 'auto' || o === 'scroll') && e.scrollHeight > e.clientHeight + 4; });
    const el = cand.sort((a, b) => b.clientHeight - a.clientHeight)[0];
    if (!el) return done(0);
    const from = el.scrollTop, to = el.scrollHeight - el.clientHeight, t0 = performance.now();
    const ease = x => x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
    const step = now => { const k = Math.min(1, (now - t0) / ms); el.scrollTop = from + (to - from) * ease(k);
        k < 1 ? requestAnimationFrame(step) : done(to - from); };
    requestAnimationFrame(step);
})"""


def log(name, **kw):
    e = {"t": now(), "name": name, **kw}
    events.append(e)
    print(f"{e['t']}s {name} {kw.get('bbox') and [round(v) for v in kw['bbox'].values()] or ''}", flush=True)
    return e


def panel_text(pg):
    return pg.evaluate("""() => { const i=document.querySelector('textarea, input[placeholder*="Ask about"]');
        let n=i; while(n && !(n.innerText||'').includes('Geospatial Agent')) n=n.parentElement; return n? n.innerText : ''; }""")


def wait_until(pg, t):
    pg.wait_for_timeout(max(0, int((t - now()) * 1000)))


def click(pg, name, loc):
    loc.scroll_into_view_if_needed(timeout=8000)
    bb = loc.bounding_box()
    log(name, bbox=bb)
    loc.click(timeout=8000)


with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1280, "height": 720},
                        record_video_dir=out, record_video_size={"width": 1280, "height": 720})
    pg = ctx.new_page()
    T0 = time.time()
    pg.goto("http://localhost:3012/cockpit/geospatial?view=corridors", wait_until="domcontentloaded")
    pg.wait_for_timeout(6000)
    pg.mouse.move(640, 360); pg.wait_for_timeout(1200)
    # calibration: a one-frame white flash lets compose.py find the exact video/log clock offset
    pg.evaluate("""() => { const d=document.createElement('div'); d.style.cssText='position:fixed;inset:0;background:#fff;z-index:2147483647';
        document.body.appendChild(d); setTimeout(()=>d.remove(), 160); }""")
    log("flash"); pg.wait_for_timeout(900)
    log("go")

    t = now(); log("line", n=1)
    wait_until(pg, t + speech(1) + 0.8)

    t = now(); log("line", n=2)                      # One. Open Login versus KYC, then select Nigeria.
    wait_until(pg, t + 1.2); click(pg, "tab", pg.get_by_text("Login vs KYC", exact=True).first)
    pg.mouse.move(640, 360)                          # move off the rail, which expands on hover
    wait_until(pg, t + 3.3); click(pg, "nigeria", pg.get_by_text("Shared exit in Nigeria").first)
    wait_until(pg, t + speech(2) + 0.7)

    t = now(); log("line", n=3)                      # Two. Press the round Ask button.
    wait_until(pg, t + 1.2); click(pg, "ask", pg.get_by_label("Ask the assistant").first)
    wait_until(pg, t + speech(3) + 0.6)

    t = now(); log("line", n=7)                      # Tip. Dock the chat to the left, so the map stays in view.
    wait_until(pg, t + 2.3); click(pg, "dock", pg.get_by_label("Dock chat to the left").first)
    pg.mouse.move(640, 360)
    wait_until(pg, t + speech(7) + 0.6)

    t = now(); log("line", n=4)                      # Three. Type the question, and press Enter.
    inp = pg.get_by_placeholder("Ask about").first
    wait_until(pg, t + 0.9)
    bb = inp.bounding_box(); log("input", bbox=bb); inp.click()
    before = len(panel_text(pg))
    pg.keyboard.type(QUESTION, delay=38)
    pg.wait_for_timeout(450)
    log("send"); inp.press("Enter")
    sent = time.time()

    for _ in range(240):                             # the answer appears: the panel has grown
        pg.wait_for_timeout(250)
        if len(panel_text(pg)) > before + 120:
            break
    latency = round(time.time() - sent, 1)
    log("answer", latency=latency)
    t = now(); log("line", n=5)                      # It reads the data, draws what it found, and cites every figure.
    last, stable = -1, time.time()
    for _ in range(200):                             # let the answer finish before scrolling
        pg.wait_for_timeout(300)
        n = len(panel_text(pg))
        if n != last:
            last, stable = n, time.time()
        elif time.time() - stable > 1.8:
            break
    wait_until(pg, t + speech(5) + 0.6)

    t = now(); log("line", n=6)                      # Scroll down. Sources, and the Verify figures button.
    wait_until(pg, t + 0.6)
    pg.evaluate(SMOOTH_SCROLL, 1100)
    verify = pg.get_by_text("Verify figures").first
    log("verify_seen", bbox=verify.bounding_box())
    wait_until(pg, t + speech(6) + 2.0)
    log("end")
    ctx.close(); b.close()

json.dump(events, open(out + "/events.json", "w"), indent=1)
