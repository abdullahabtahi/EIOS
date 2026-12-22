"""Record the slide-3 flow paced to the narration, so sync holds by construction.

The page is laid out and recorded natively at 1280x720, so the interface fills the frame at a readable size
(a device scale factor does NOT enlarge Playwright video: it pads it, and CSS zoom breaks the layout). Setup (answer one question, dock the chat) happens before the 'go' event; the clip starts there.
Every narration line's real start time and every clicked element's box are logged to events.json (CSS px).

Usage: python3 record_slide3.py <out_dir> <lengths.json>
"""
import json
import sys
import time

from playwright.sync_api import sync_playwright

out, lengths_path = sys.argv[1], sys.argv[2]
L = json.load(open(lengths_path))
speech = lambda n: L[f"L{n}"]["speech_end"]
events = []
T0 = None
now = lambda: round(time.time() - T0, 2)

NATIONALITY = "Which nationality launders the most money in our book?"
NO_DATA = "What was the confirmed fraud loss on this ring last quarter?"


def log(name, **kw):
    e = {"t": now(), "name": name, **kw}
    events.append(e)
    print(f"{e['t']}s {name} {kw.get('bbox') and [round(v) for v in kw['bbox'].values()] or ''}", flush=True)
    return e


def box(loc):
    loc.scroll_into_view_if_needed(timeout=8000)
    return loc.bounding_box()


def panel_text(pg, _inp=None):
    return pg.evaluate("""() => { const i=document.querySelector('textarea, input[placeholder*="Ask about"]');
        let n=i; while(n && !(n.innerText||'').includes('Geospatial Agent')) n=n.parentElement; return n? n.innerText : ''; }""")


def settle(pg, before_len, timeout=60):
    """Wait until the chat text has grown and then stopped changing for 1.8 s."""
    t_end = time.time() + timeout
    last, stable_since = -1, time.time()
    while time.time() < t_end:
        pg.wait_for_timeout(300)
        n = len(panel_text(pg, None))
        if n != last:
            last, stable_since = n, time.time()
        elif n > before_len + 40 and time.time() - stable_since > 1.8:
            return True
    return False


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


def scroll_panel_bottom(pg, ms=900):
    """Eased scroll to the end of the chat. Wheel bursts jump many pixels a frame, which reads as jamming on video."""
    pg.evaluate(SMOOTH_SCROLL, ms)


def ask(pg, text, line_n, input_loc):
    """Type a question with visible keystrokes, send it, and wait for the answer to settle."""
    bb = box(input_loc)
    input_loc.click(); log("input", bbox=bb)
    before = len(panel_text(pg, None))
    pg.keyboard.type(text, delay=38)
    pg.wait_for_timeout(350)
    log("send"); input_loc.press("Enter")
    ok = settle(pg, before)
    scroll_panel_bottom(pg)
    log("answered", settled=ok)


with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1280, "height": 720},
                        record_video_dir=out, record_video_size={"width": 1280, "height": 720})
    pg = ctx.new_page()
    T0 = time.time()
    pg.goto("http://localhost:3012/cockpit/geospatial?view=corridors", wait_until="domcontentloaded")
    pg.wait_for_timeout(5500)
    # --- setup, off camera: reproduce the end state of slide 2, with the chat docked left
    pg.get_by_text("Login vs KYC", exact=True).first.click(); pg.wait_for_timeout(1200)
    pg.get_by_text("Shared exit in Nigeria").first.click(); pg.wait_for_timeout(1500)
    pg.get_by_label("Ask the assistant").first.click(); pg.wait_for_timeout(1200)
    pg.get_by_label("Dock chat to the left").first.click(); pg.wait_for_timeout(1200)
    inp = pg.get_by_placeholder("Ask about").first
    pg.get_by_text("Why is this exit suspicious").last.click(); pg.wait_for_timeout(800)
    inp.press("Enter")
    settle(pg, 0)
    scroll_panel_bottom(pg); pg.mouse.move(640, 360); pg.wait_for_timeout(1500)

    # calibration: a one-frame white flash lets compose.py find the exact video/log clock offset
    pg.evaluate("""() => { const d=document.createElement('div'); d.style.cssText='position:fixed;inset:0;background:#fff;z-index:2147483647';
        document.body.appendChild(d); setTimeout(()=>d.remove(), 160); }""")
    log("flash"); pg.wait_for_timeout(900)
    # --- the clip
    log("go")
    t = now()
    log("line", n=1); pg.wait_for_timeout(int((speech(1) + 0.7) * 1000))

    log("line", n=2)
    verify = pg.get_by_text("Verify figures").first
    pg.wait_for_timeout(900)
    bb = box(verify); verify.click(); log("verify", bbox=bb)
    pg.wait_for_timeout(int(max(0.2, speech(2) - 0.9) * 1000))
    for _ in range(80):
        if pg.get_by_text("Derived again").count() > 0:
            break
        pg.wait_for_timeout(250)
    green = pg.get_by_text("Derived again").first
    scroll_panel_bottom(pg); pg.wait_for_timeout(300)
    log("derived", bbox=green.bounding_box(), text=green.inner_text())

    log("line", n=3); pg.wait_for_timeout(int((speech(3) + 1.4) * 1000))

    log("line", n=4)
    pg.wait_for_timeout(500)
    ask(pg, NATIONALITY, 4, inp)
    refusal = pg.get_by_text("I cannot answer").last
    log("refusal", bbox=refusal.bounding_box(), text=refusal.inner_text()[:160])
    pg.wait_for_timeout(500)
    log("line", n=5); pg.wait_for_timeout(int((speech(5) + 1.0) * 1000))

    log("line", n=6)
    pg.wait_for_timeout(300)
    ask(pg, NO_DATA, 6, inp)
    nodata = pg.get_by_text("I cannot answer").last
    log("nodata", bbox=nodata.bounding_box(), text=nodata.inner_text()[:160])
    log("line", n=7); pg.wait_for_timeout(int((speech(7) + 1.8) * 1000))
    log("end")
    ctx.close(); b.close()

json.dump(events, open(out + "/events.json", "w"), indent=1)
