"""Record the slide-6 flow paced to the narration (same method as record_slide2..5.py).

AML Investigator, case CR84920. It opens on the exact screen slide 5 ends on (Chat with the chart on the left, the SAR Composer on
the right; built off camera before the flash), so the two clips join without a jump. Then: Dossier -> the trade-off card -> Stage ->
the action shelf -> Authorize (the second-person dialog, cancelled) -> Compliance & Audit ledger -> Verifier -> Verify Chain
Continuity. The hold is staged, never approved.
Natively 1280x720. Every narration line's start and every clicked element's box go to events.json.
Exit code 3 when a step did not show what the clip needs (the caller retries).

Usage: python3 record_slide6.py <out_dir> <lengths.json>   (web on 3012, gateway on 8002)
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

SCROLL_TO_TEXT = """([text, ms, top]) => new Promise(done => {
    const inner = text => [...document.querySelectorAll('*')].filter(e => (e.textContent || '').includes(text) && ![...e.children].some(c => (c.textContent || '').includes(text)));
    const els = inner(text);
    const el = els[els.length - 1]; if (!el) return done(-1);
    let c = el.parentElement; while (c && !((['auto','scroll'].includes(getComputedStyle(c).overflowY)) && c.scrollHeight > c.clientHeight + 4)) c = c.parentElement;
    if (!c) return done(-2);
    const from = c.scrollTop, to = from + (el.getBoundingClientRect().top - c.getBoundingClientRect().top) - top, t0 = performance.now();
    const ease = x => x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
    const step = now => { const k = Math.min(1, (now - t0) / ms); c.scrollTop = from + (to - from) * ease(k);
        k < 1 ? requestAnimationFrame(step) : done(to - from); };
    requestAnimationFrame(step);
})"""

SHELF_TO_END = """(ms) => new Promise(done => {
    const inner = text => [...document.querySelectorAll('*')].filter(e => (e.textContent || '').includes(text) && ![...e.children].some(c => (c.textContent || '').includes(text)));
    const els = inner('Authorize (Four-Eyes)');
    const el = els[els.length - 1]; if (!el) return done(-1);
    let c = el.parentElement; while (c && !((['auto','scroll'].includes(getComputedStyle(c).overflowX)) && c.scrollWidth > c.clientWidth + 4)) c = c.parentElement;
    if (!c) return done(-2);
    const from = c.scrollLeft, to = c.scrollWidth - c.clientWidth, t0 = performance.now();
    const ease = x => x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
    const step = now => { const k = Math.min(1, (now - t0) / ms); c.scrollLeft = from + (to - from) * ease(k);
        k < 1 ? requestAnimationFrame(step) : done(to - from); };
    requestAnimationFrame(step);
})"""

RECT_OF = """([text, minH, minW, maxH]) => {
    const inner = text => [...document.querySelectorAll('*')].filter(e => (e.textContent || '').includes(text) && ![...e.children].some(c => (c.textContent || '').includes(text)));
    let c = inner(text).pop(); if (!c) return null;
    for (let k = 0; k < 10 && c; k++, c = c.parentElement) {
        const r = c.getBoundingClientRect();
        if (r.height > maxH) return null;
        if (r.height >= minH && r.width >= minW) return {x: r.x, y: r.y, width: r.width, height: r.height};
    }
    return null;
}"""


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
Q2 = "Show a chart of deposits against withdrawals."


def panel(pg):
    return pg.evaluate("""() => { const i=document.querySelector('textarea, input[placeholder*="Ask about"]');
        let n=i; for (let k=0; k<6 && n; k++) n=n.parentElement; return n ? n.innerText : ''; }""")


RECT_VISIBLE = """([text, minH, minW, maxH]) => {
    const inner = text => [...document.querySelectorAll('*')].filter(e => (e.textContent || '').includes(text) && ![...e.children].some(c => (c.textContent || '').includes(text)));
    let c = inner(text).find(e => { const r = e.getBoundingClientRect(); return r.y > 60 && r.y < 600; }); if (!c) return null;
    for (let k = 0; k < 10 && c; k++, c = c.parentElement) {
        const r = c.getBoundingClientRect();
        if (r.height > maxH) return null;
        if (r.height >= minH && r.width >= minW) return {x: r.x, y: r.y, width: r.width, height: r.height};
    }
    return null;
}"""


def log(name, **kw):
    e = {"t": now(), "name": name, **kw}
    events.append(e)
    print(f"{e['t']}s {name} {kw.get('bbox') and [round(v) for v in kw['bbox'].values()] or ''}", flush=True)
    return e


def wait_until(pg, t):
    pg.wait_for_timeout(max(0, int((t - now()) * 1000)))


def click(pg, name, loc):
    loc.wait_for(timeout=15000)
    bb = loc.bounding_box()
    log(name, bbox=bb)
    loc.click(timeout=8000)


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
    # off camera: a judge's shelf starts empty; test runs leave expired cards on this machine, so clear the on-screen shelf (client view only)
    if pg.get_by_text("Clear all", exact=True).count():
        pg.get_by_text("Clear all", exact=True).first.click(); pg.wait_for_timeout(600)
    # off camera: rebuild the end of slide 5 (the chart answer in Chat, the SAR Composer open and scrolled) so this clip starts on it
    pg.get_by_text("Chat", exact=True).first.click(); pg.wait_for_timeout(900)
    inp = pg.get_by_placeholder("Ask about").first
    inp.click(); before = len(panel(pg))
    pg.keyboard.type(Q2, delay=20); pg.wait_for_timeout(300); inp.press("Enter")
    for _ in range(240):
        pg.wait_for_timeout(250)
        txt = panel(pg)
        if len(txt) > before + 150 and "Working" not in txt and "get_account_history" in txt.lower():
            break
    txt = panel(pg).lower()
    if "get_account_history" not in txt or "could not" in txt:
        reject(ctx, b, "no chart for the opening screen")
    pg.wait_for_timeout(2500)
    pg.evaluate(CHAT_TO_BOTTOM, 600); pg.wait_for_timeout(700)
    comp = pg.get_by_text("SAR Composer", exact=True).first
    ptr0 = comp.bounding_box(); comp.click()
    pg.get_by_text("Suspicious Activity Description").first.wait_for(timeout=15000)
    pg.wait_for_timeout(600)
    pg.evaluate(SCROLL_TO_TEXT, ["Suspicious Activity Description", 600, 30]); pg.wait_for_timeout(900)
    pg.mouse.move(900, 330); pg.wait_for_timeout(600)
    pg.evaluate("""() => { const d=document.createElement('div'); d.style.cssText='position:fixed;inset:0;background:#fff;z-index:2147483647';
        document.body.appendChild(d); setTimeout(()=>d.remove(), 160); }""")
    log("flash"); pg.wait_for_timeout(900)
    log("go")
    log("ptr0", bbox=ptr0)

    t = now(); log("line", n=1)                      # The money is still waiting. Time to freeze it.
    wait_until(pg, t + speech(1) + 0.7)

    t = now(); log("line", n=2)                      # First, the trade-off...
    wait_until(pg, t + 0.3); click(pg, "dossier", pg.get_by_text("Dossier", exact=True).first)      # back from the report to the case
    pg.mouse.move(640, 400); pg.wait_for_timeout(700)
    pg.evaluate(SCROLL_TO_TEXT, ["Hold pending withdrawal W-84920-1", 1200, 150])
    pg.wait_for_timeout(1300)
    card = pg.evaluate(RECT_OF, ["Hold pending withdrawal W-84920-1", 110, 300, 320])
    if not card:
        reject(ctx, b, "no trade-off card")
    log("tradeoff", bbox=card)
    wait_until(pg, t + speech(2) + 0.8)

    t = now(); log("line", n=3)                      # Stage the hold.
    wait_until(pg, t + 0.3); click(pg, "stage", pg.get_by_text("Stage Trade-off Action to Shelf").first)
    pg.get_by_text("A second approver is needed in the action shelf").first.wait_for(timeout=15000)
    wait_until(pg, t + speech(3) + 1.6)

    t = now(); log("line", n=4)                      # It waits on the shelf. Now try to authorize it yourself.
    if pg.get_by_text("Authorize (Four-Eyes)").count() == 0:
        pg.get_by_text("GOVERNED ACTION SHELF").first.click(); pg.wait_for_timeout(1500)
    if pg.get_by_text("Authorize (Four-Eyes)").count() == 0:
        reject(ctx, b, "no staged card on the shelf")
    wait_until(pg, t + 0.4); pg.evaluate(SHELF_TO_END, 1100); pg.wait_for_timeout(1200)
    card = pg.evaluate(RECT_OF, ["Authorize (Four-Eyes)", 100, 200, 320])                      # the new card, once the shelf has stopped
    if card:
        log("staged_card", bbox=card)
    wait_until(pg, t + speech(4) + 0.4)
    click(pg, "authorize", pg.get_by_text("Authorize (Four-Eyes)").last)

    t = now(); log("line", n=5)                      # It won't let one person act alone...
    note = pg.get_by_text("Identity comes from your sign-in").first
    note.wait_for(timeout=10000)
    block = pg.evaluate("""() => {
        const inner = text => [...document.querySelectorAll('*')].filter(e => (e.textContent || '').includes(text) && ![...e.children].some(c => (c.textContent || '').includes(text)));
        const a = inner('YOU ARE AUTHORIZING AS').pop(), z = inner('Identity comes from your sign-in').pop(); if (!a || !z) return null;
        const r = a.getBoundingClientRect(), q = z.getBoundingClientRect(), x = Math.min(r.x, q.x), y = Math.min(r.y, q.y);
        return {x, y, width: Math.max(r.right, q.right) - x, height: Math.max(r.bottom, q.bottom) - y};
    }""")                                                                                     # the name and the note, as one block
    log("dialog", bbox=block or note.bounding_box())
    wait_until(pg, t + speech(5) + 1.0)
    click(pg, "cancel", pg.get_by_text("Cancel", exact=True).first)
    pg.wait_for_timeout(700)

    t = now(); log("line", n=6)                      # Now, the record. Open Compliance and Audit.
    wait_until(pg, t + 0.3); click(pg, "shelf_close", pg.get_by_text("GOVERNED ACTION SHELF").first)
    pg.mouse.move(640, 300)
    wait_until(pg, t + 1.8); click(pg, "compliance", pg.get_by_text("Compliance & Audit").first)
    pg.get_by_text("Hash chain unbroken").first.wait_for(timeout=20000)
    wait_until(pg, t + speech(6) + 0.7)

    t = now(); log("line", n=7)                      # Your request is already in the ledger, chained to the one before it.
    entry = pg.evaluate(RECT_VISIBLE, ["Previous:", 70, 300, 160])        # the first entry on screen, not one far below
    banner = pg.get_by_text("Hash chain unbroken").first.bounding_box()
    if entry:
        log("ledger", bbox=entry)
    log("banner", bbox=banner)
    wait_until(pg, t + speech(7) + 0.9)

    t = now(); log("line", n=8)                      # Open the Verifier. Press Verify Chain Continuity. The chain is intact.
    wait_until(pg, t + 0.4); click(pg, "verifier", pg.get_by_text("Verifier", exact=True).first)
    pg.wait_for_timeout(900)
    wait_until(pg, t + 2.6); click(pg, "verify", pg.get_by_text("Verify Chain Continuity").first)
    pg.get_by_text("Sequence and hash chain intact").first.wait_for(timeout=15000)
    res = pg.evaluate(RECT_OF, ["Entries walked", 70, 380, 160])
    if res:
        log("result", bbox=res)
    wait_until(pg, t + speech(8) + 0.8)

    t = now(); log("line", n=9)                      # AI proposes. Two people decide...
    wait_until(pg, t + speech(9) + 1.8)
    log("end")
    ctx.close(); b.close()

json.dump(events, open(out + "/events.json", "w"), indent=1)
