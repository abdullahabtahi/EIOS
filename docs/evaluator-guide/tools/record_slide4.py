"""Record the slide-4 flow paced to the narration (same method as record_slide2/3.py).

Geospatial (Nigeria exit) -> rail -> Workstations -> AML Investigator -> top case -> Pending withdrawal -> Theater, Funnel -> Esc, Chat, the VPN question.
Natively 1280x720. Every narration line's start and every clicked element's box go to events.json.

Usage: python3 record_slide4.py <out_dir> <lengths.json>   (web on 3012, gateway on 8002, live model)
"""
import json
import sys
import time

from playwright.sync_api import sync_playwright

out, lengths_path = sys.argv[1], sys.argv[2]
L = json.load(open(lengths_path))
speech = lambda n: L[f"L{n}"]["speech_end"]
QUESTION = "Could this just be a shared VPN, and not a criminal network? Compare the device, the payment and the timing."
events = []
T0 = None
now = lambda: round(time.time() - T0, 2)

SCROLL_TO_TEXT = """([text, ms, top]) => new Promise(done => {
    const els = [...document.querySelectorAll('*')].filter(e => e.children.length === 0 && (e.textContent || '').includes(text));
    const el = els[0]; if (!el) return done(-1);
    let c = el.parentElement; while (c && !((['auto','scroll'].includes(getComputedStyle(c).overflowY)) && c.scrollHeight > c.clientHeight + 4)) c = c.parentElement;
    if (!c) return done(-2);
    const from = c.scrollTop, to = from + (el.getBoundingClientRect().top - c.getBoundingClientRect().top) - top, t0 = performance.now();
    const ease = x => x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
    const step = now => { const k = Math.min(1, (now - t0) / ms); c.scrollTop = from + (to - from) * ease(k);
        k < 1 ? requestAnimationFrame(step) : done(to - from); };
    requestAnimationFrame(step);
})"""


def log(name, **kw):
    e = {"t": now(), "name": name, **kw}
    events.append(e)
    print(f"{e['t']}s {name} {kw.get('bbox') and [round(v) for v in kw['bbox'].values()] or ''}", flush=True)
    return e


def panel(pg):
    return pg.evaluate("""() => { const i=document.querySelector('textarea, input[placeholder*="Ask about"]');
        let n=i; for (let k=0; k<6 && n; k++) n=n.parentElement; return n ? n.innerText : ''; }""")


def wait_until(pg, t):
    pg.wait_for_timeout(max(0, int((t - now()) * 1000)))


def click(pg, name, loc):
    loc.wait_for(timeout=15000)
    bb = loc.bounding_box()
    log(name, bbox=bb)
    loc.click(timeout=8000)


with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1280, "height": 720},
                        record_video_dir=out, record_video_size={"width": 1280, "height": 720})
    pg = ctx.new_page()
    T0 = time.time()
    pg.goto("http://localhost:3012/cockpit/geospatial?view=logins&sel=gateway%3AGW-NG-X00", wait_until="domcontentloaded")
    pg.wait_for_timeout(6500)
    pg.mouse.move(640, 360); pg.wait_for_timeout(1000)
    pg.evaluate("""() => { const d=document.createElement('div'); d.style.cssText='position:fixed;inset:0;background:#fff;z-index:2147483647';
        document.body.appendChild(d); setTimeout(()=>d.remove(), 160); }""")
    log("flash"); pg.wait_for_timeout(900)
    log("go")

    t = now(); log("line", n=0)                      # Leave the map. Open Workstations.
    wait_until(pg, t + 1.5); pg.mouse.move(24, 300); pg.wait_for_timeout(900)        # hovering the rail expands it
    ws = pg.get_by_text("Workstations", exact=True).first
    wait_until(pg, t + 2.4); click(pg, "workstations", ws)
    pg.get_by_text("AML Investigator", exact=True).first.wait_for(timeout=20000)
    pg.mouse.move(640, 360)
    wait_until(pg, t + speech(0) + 0.9)

    t = now(); log("line", n=1)                      # Open the AML Investigator. This is the case desk.
    wait_until(pg, t + 1.0); click(pg, "aml", pg.get_by_text("AML Investigator", exact=True).first)
    pg.get_by_text("Mule ring CR84920").first.wait_for(timeout=20000)
    wait_until(pg, t + speech(1) + 0.7)

    t = now(); log("line", n=2)                      # Open the top case, and scroll down.
    wait_until(pg, t + 0.3); click(pg, "case", pg.get_by_text("Mule ring CR84920").first)
    pg.get_by_text("Pending Withdrawal").first.wait_for(timeout=20000)
    wait_until(pg, t + 1.0); pg.evaluate(SCROLL_TO_TEXT, ["Pending Withdrawal", 1100, 90])
    wait_until(pg, t + speech(2) + 0.6)

    t = now(); log("line", n=3)                      # Seven thousand eight hundred dollars, waiting to leave.
    clock = pg.get_by_text("W-84920-1 of $7,800").first
    log("clock", bbox=clock.bounding_box())
    wait_until(pg, t + speech(3) + 1.0)

    t = now(); log("line", n=4)                      # So, could this just be a VPN? Press Theater, then Funnel.
    wait_until(pg, t + 1.2); click(pg, "inspector", pg.get_by_text("Inspector", exact=True).first)   # clear the side panel
    pg.mouse.move(640, 500)
    wait_until(pg, t + 3.2); click(pg, "theater", pg.get_by_text("Theater [F]").first)
    pg.wait_for_timeout(1500)
    click(pg, "funnel", pg.get_by_text("Funnel", exact=True).first)
    pg.mouse.move(640, 600); pg.wait_for_timeout(2300)

    t = now(); log("line", n=5)                      # Every account leads to the same device.
    # the graph is drawn on a canvas, so the shared points (device, payment, timing hub) are boxed by position at 1280x720
    log("device", bbox={"x": 905, "y": 190, "width": 200, "height": 225})
    wait_until(pg, t + speech(5) + 0.8)

    t = now(); log("line", n=6)                      # Now leave, open Chat, and ask the doubt.
    wait_until(pg, t + 0.6); log("esc"); pg.keyboard.press("Escape")
    wait_until(pg, t + 1.5); click(pg, "chat", pg.get_by_text("Chat", exact=True).first)
    pg.wait_for_timeout(900)
    inp = pg.get_by_placeholder("Ask about").first
    wait_until(pg, t + speech(6) + 0.6)
    log("input", bbox=inp.bounding_box()); inp.click()
    before = len(panel(pg))
    pg.keyboard.type(QUESTION, delay=34)
    pg.wait_for_timeout(450)
    log("send"); inp.press("Enter")
    sent = time.time()
    for _ in range(240):
        pg.wait_for_timeout(250)
        if len(panel(pg)) > before + 200 and "Working" not in panel(pg):
            break
    log("answer", latency=round(time.time() - sent, 1))

    t = now(); log("line", n=7)                      # It points past the login...
    last, stable = -1, time.time()
    for _ in range(100):
        pg.wait_for_timeout(300)
        n = len(panel(pg))
        if n != last:
            last, stable = n, time.time()
        elif time.time() - stable > 1.5:
            break
    # the model's wording varies between takes: keep only a take whose answer names the device and the payment or timing
    full = panel(pg).lower()
    answer = full[full.find(QUESTION.lower()) + len(QUESTION):]          # the reply only, not the question
    GOOD = ("device" in answer or "fingerprint" in answer) and ("payment" in answer or "timing" in answer) and "dowhy" not in answer and "could not" not in answer and "cannot" not in answer
    print("ANSWER_OK" if GOOD else "ANSWER_REJECTED", "::", answer[:700].replace("\n", " | "), flush=True)
    wait_until(pg, t + speech(7) + 0.6)

    t = now(); log("line", n=8)                      # A device, a payment, and a clock. Now, the report.
    wait_until(pg, t + speech(8) + 1.6)
    log("end")
    ctx.close(); b.close()

json.dump(events, open(out + "/events.json", "w"), indent=1)
sys.exit(0 if GOOD else 3)
