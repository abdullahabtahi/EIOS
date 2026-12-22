import json, sys, time
from playwright.sync_api import sync_playwright
out = sys.argv[1]; ev = []
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width":1920,"height":1080}, record_video_dir=out, record_video_size={"width":1920,"height":1080})
    pg = ctx.new_page(); T0 = time.time(); now = lambda: round(time.time() - T0, 2)
    pg.goto("http://localhost:3012/", wait_until="domcontentloaded"); pg.wait_for_timeout(5500)
    pg.evaluate("document.documentElement.style.zoom=1.08"); pg.wait_for_timeout(900)
    pg.add_style_tag(content="#capabilities ~ * { visibility: hidden !important; } html, body { background: #0e1116 !important; }")
    pg.evaluate("document.querySelector('.fde-caps-head').style.display='none'")   # the tab strip is the frame's top edge   # tabs differ in height: keep the next section out of frame
    top = pg.evaluate("document.querySelector('[role=tab]').getBoundingClientRect().top + scrollY")
    pg.evaluate(f"window.scrollTo(0,{top}-95)"); pg.wait_for_timeout(2600)
    pg.mouse.move(960, 1060)
    tabs = {n: pg.get_by_role("tab", name=n) for n in ["Causal inference", "Agentic AI", "Governed action"]}
    boxes = {n: t.bounding_box() for n, t in tabs.items()}     # resolved before the clock starts
    pg.evaluate("""() => { const d=document.createElement('div'); d.style.cssText='position:fixed;inset:0;background:#fff;z-index:2147483647';
        document.body.appendChild(d); setTimeout(()=>d.remove(), 160); }""")
    ev.append({"name":"flash","t":now()}); pg.wait_for_timeout(900); ev.append({"name":"go","t":now()})
    go = now()
    for i, name in enumerate(["Causal inference", "Agentic AI", "Governed action"]):
        pg.wait_for_timeout(max(0, int((go + 1.5 * (i + 1) - now()) * 1000)))
        ev.append({"name":"click","tab":name,"t":now(),"bbox":boxes[name]}); tabs[name].click(no_wait_after=True)
    pg.wait_for_timeout(max(0, int((go + 6.2 - now()) * 1000)))
    ev.append({"name":"end","t":now()})
    ctx.close(); b.close()
json.dump(ev, open(f"{out}/ev.json","w"), indent=1)
for e in ev: print(e["t"], e["name"], e.get("tab",""))
