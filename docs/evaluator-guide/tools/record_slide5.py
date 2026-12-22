"""Record the slide-5 flow paced to the narration (same method as record_slide2/3/4.py).

AML Investigator, case CR84920: Chat -> the regulation question (quote with page) -> the chart question
-> SAR Composer (drafted narrative). The Stage Official SAR Filing button is shown, never pressed.
Natively 1280x720. Every narration line's start and every clicked element's box go to events.json.
Exit code 3 when the quote or the chart does not come back properly (the caller retries).

Usage: python3 record_slide5.py <out_dir> <lengths.json>   (web on 3012, gateway on 8002, live model)
"""
import json
import sys
import time

from playwright.sync_api import sync_playwright

out, lengths_path = sys.argv[1], sys.argv[2]
L = json.load(open(lengths_path))
speech = lambda n: L[f"L{n}"]["speech_end"]
Q1 = "Which regulation requires us to report this? Quote it."
Q2 = "Show a chart of deposits against withdrawals."
events = []
T0 = None
now = lambda: round(time.time() - T0, 2)

SCROLL_TO_TEXT = """([text, ms, top]) => new Promise(done => {
    const els = [...document.querySelectorAll('*')].filter(e => e.children.length === 0 && (e.textContent || '').includes(text));
    const el = els[els.length - 1]; if (!el) return done(-1);
    let c = el.parentElement; while (c && !((['auto','scroll'].includes(getComputedStyle(c).overflowY)) && c.scrollHeight > c.clientHeight + 4)) c = c.parentElement;
    if (!c) return done(-2);
    const from = c.scrollTop, to = from + (el.getBoundingClientRect().top - c.getBoundingClientRect().top) - top, t0 = performance.now();
    const ease = x => x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
    const step = now => { const k = Math.min(1, (now - t0) / ms); c.scrollTop = from + (to - from) * ease(k);
        k < 1 ? requestAnimationFrame(step) : done(to - from); };
    requestAnimationFrame(step);
})"""

CHAT_TO_BOTTOM = """(ms) => new Promise(done => {
    let root = document.querySelector('textarea, input[placeholder*="Ask about"]'); for (let k = 0; k < 6 && root; k++) root = root.parentElement;
    const cand = [...(root || document).querySelectorAll('*')].filter(e => ['auto','scroll'].includes(getComputedStyle(e).overflowY) && e.scrollHeight > e.clientHeight + 4);
    const el = cand.sort((a, b) => b.clientHeight - a.clientHeight)[0]; if (!el) return done(0);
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


def ask(pg, name, question, inp):
    """Click the input, type with visible keystrokes, send; return the panel length before sending."""
    log(name, bbox=inp.bounding_box()); inp.click()
    before = len(panel(pg))
    pg.keyboard.type(question, delay=34)
    pg.wait_for_timeout(450)
    log("send"); inp.press("Enter")
    return before


def wait_answer(pg, before, extra=""):
    for _ in range(240):
        pg.wait_for_timeout(250)
        txt = panel(pg)
        if len(txt) > before + 150 and "Working" not in txt and (not extra or extra in txt.lower()):
            return
    return


def settle(pg):
    last, stable = -1, time.time()
    for _ in range(100):
        pg.wait_for_timeout(300)
        n = len(panel(pg))
        if n != last:
            last, stable = n, time.time()
        elif time.time() - stable > 1.5:
            return


def reject(ctx, b, why):
    print("REJECTED:", why, flush=True)
    ctx.close(); b.close()
    sys.exit(3)


with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1280, "height": 720},
                        record_video_dir=out, record_video_size={"width": 1280, "height": 720})
    pg = ctx.new_page()
    T0 = time.time()
    pg.goto("http://localhost:3012/cockpit?role=aml_investigator&entityId=CR84920&caseId=ALT-CR84920", wait_until="domcontentloaded")
    pg.wait_for_timeout(7500)
    pg.mouse.move(640, 360); pg.wait_for_timeout(800)
    pg.evaluate("""() => { const d=document.createElement('div'); d.style.cssText='position:fixed;inset:0;background:#fff;z-index:2147483647';
        document.body.appendChild(d); setTimeout(()=>d.remove(), 160); }""")
    log("flash"); pg.wait_for_timeout(900)
    log("go")

    t = now(); log("line", n=1)                      # Before anything else, the bank must report this...
    wait_until(pg, t + speech(1) + 0.7)

    t = now(); log("line", n=2)                      # Open Chat, and ask.
    wait_until(pg, t + 0.3); click(pg, "chat", pg.get_by_text("Chat", exact=True).first)
    pg.wait_for_timeout(900)
    inp = pg.get_by_placeholder("Ask about").first
    wait_until(pg, t + speech(2) + 0.5)
    before = ask(pg, "input", Q1, inp)
    wait_answer(pg, before, "show full passage")
    if "show full passage" not in panel(pg).lower() or "(mt)" not in panel(pg).lower():
        reject(ctx, b, "no regulation quote")

    t = now(); log("line", n=3)                      # It quotes the regulation in its own words, with the page number.
    settle(pg)
    pg.evaluate(SCROLL_TO_TEXT, ["Show full passage", 900, 330])
    pg.wait_for_timeout(500)
    sf = pg.get_by_text("Show full passage").first
    wait_until(pg, t + 2.8); click(pg, "passage", sf)
    wait_until(pg, t + speech(3) + 0.9)

    t = now(); log("line", n=4)                      # Now, the picture a regulator wants. Ask for a chart.
    wait_until(pg, t + 0.6); pg.evaluate(CHAT_TO_BOTTOM, 700)
    wait_until(pg, t + speech(4) + 0.3)
    before = ask(pg, "input2", Q2, inp)
    wait_answer(pg, before, "get_account_history")
    txt = panel(pg).lower()
    if "get_account_history" not in txt or "could not" in txt:
        reject(ctx, b, "no chart")
    settle(pg)

    t = now(); log("line", n=5)                      # Money in, money out. Eight thousand dollars deposited...
    pg.evaluate(CHAT_TO_BOTTOM, 900); pg.wait_for_timeout(1000)
    rect = pg.evaluate("""() => { const e = [...document.querySelectorAll('*')].find(n => n.children.length === 0 && (n.textContent || '').includes('get_account_history'));
        if (!e) return null; let c = e; for (let k = 0; k < 4 && c.parentElement; k++) { c = c.parentElement; if (c.getBoundingClientRect().height > 230) break; }
        const r = c.getBoundingClientRect(); return {x: r.x, y: r.y, width: r.width, height: r.height}; }""")
    if rect:
        log("chart", bbox=rect)
    wait_until(pg, t + speech(5) + 0.9)

    t = now(); log("line", n=6)                      # Now, open the SAR Composer.
    wait_until(pg, t + 0.4); click(pg, "composer", pg.get_by_text("SAR Composer", exact=True).first)
    pg.mouse.move(900, 330)
    pg.get_by_text("Suspicious Activity Description").first.wait_for(timeout=15000)
    wait_until(pg, t + 0.9)                          # scroll while the line is still spoken: the citation placeholder leaves the frame
    pg.evaluate(SCROLL_TO_TEXT, ["Suspicious Activity Description", 1000, 30])
    wait_until(pg, t + speech(6) + 0.8)

    t = now(); log("line", n=7)                      # The report is already drafted, from figures that were checked.
    ta = pg.locator("textarea").last
    log("narrative", bbox=ta.bounding_box())
    wait_until(pg, t + speech(7) + 0.9)

    t = now(); log("line", n=8)                      # Filing it needs a second person to sign... (shown, never pressed)
    st = pg.get_by_text("Stage Official SAR Filing").first
    log("stage", bbox=st.bounding_box())
    wait_until(pg, t + speech(8) + 1.8)
    log("end")
    ctx.close(); b.close()

json.dump(events, open(out + "/events.json", "w"), indent=1)
