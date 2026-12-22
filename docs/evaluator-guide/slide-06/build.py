"""Evaluator-guide slide 6 (1920x1080), same world as slide 1. Run: python3 build.py -> slide-06.html
The clip (slide-06.mp4, 960x540) is placed over the frame at FRAME_X/FRAME_Y in Google Slides."""
from pathlib import Path

HERE = Path(__file__).parent
FRAME_X, FRAME_Y, FRAME_W, FRAME_H = 864, 150, 960, 540
STEPS = [("02", "Ask the map"), ("03", "Test its honesty"), ("04", "Open the case"),
         ("05", "Write the report"), ("06", "Freeze it"), ("07", "Your turn")]
CURRENT = "06"
rail = "".join(
    f'<li class="{"on" if n == CURRENT else ""}"><span class="n mono">{n}</span><b>{t}</b></li>' for n, t in STEPS
)
HTML = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>EIOS evaluator guide, 06 of 07</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400&family=Schibsted+Grotesk:wght@400;500&display=swap" rel="stylesheet">
<style>
.slide {{
  --ground:#0e1116; --ink:#ecebe6; --ink-2:rgb(236 235 230 / .68); --ink-3:rgb(236 235 230 / .34);
  --rule:rgb(236 235 230 / .16); --sig:#9db7cf; --warn:#d6a15f;
  --sans:"Schibsted Grotesk","Inter","Helvetica Neue",system-ui,sans-serif; --mono:"JetBrains Mono",ui-monospace,Menlo,monospace;
  width:1920px; height:1080px; position:relative; overflow:hidden; background:var(--ground); color:var(--ink);
  font-family:var(--sans); -webkit-font-smoothing:antialiased;
}}
body {{ margin:0; background:#000; }}
.mono {{ font-family:var(--mono); }}
.kicker {{ position:absolute; left:96px; top:64px; display:flex; align-items:center; gap:20px; }}
.pill {{ border:1px solid var(--ink-2); border-radius:999px; padding:8px 22px; color:var(--ink); font-size:22px; }}
.kicker .ln {{ width:48px; height:1px; background:var(--ink-3); }}
.kicker .mono {{ font-size:22px; letter-spacing:.12em; color:var(--ink-2); }}
h1 {{ position:absolute; left:96px; top:150px; margin:0; width:800px; white-space:nowrap; font-weight:400; font-size:88px; line-height:1.02; letter-spacing:-.03em; }}
.where {{ position:absolute; left:96px; top:288px; margin:0; font-size:28px; color:var(--ink-2); }}
.gloss {{ position:absolute; left:96px; top:334px; width:700px; margin:0; font-size:24px; line-height:1.3; color:var(--ink-3); }}
.where b {{ font-weight:400; color:var(--ink); }}
.steps {{ position:absolute; left:96px; top:410px; width:700px; margin:0; padding:0; list-style:none; display:grid; gap:14px; }}
.steps li {{ display:grid; grid-template-columns:40px 1fr; font-size:28px; line-height:1.3; color:var(--ink-2); }}
.steps .n {{ font-size:24px; letter-spacing:.04em; color:var(--sig); padding-top:3px; }}
.steps b {{ font-weight:400; color:var(--ink); }}
.type {{ position:absolute; left:96px; top:640px; width:700px; box-sizing:border-box; border:1px solid var(--sig); padding:20px 28px 24px; }}
.type.bonus {{ border-color:var(--ink-3); }}
.type.bonus .lab {{ color:var(--ink-2); }}
.type.bonus p {{ font-size:30px; color:var(--ink-2); }}
.type .lab {{ display:block; font-size:24px; letter-spacing:.14em; color:var(--sig); margin-bottom:10px; }}
.type p {{ margin:0; font-size:36px; line-height:1.28; letter-spacing:-.01em; color:var(--ink); }}
.also {{ position:absolute; left:96px; top:790px; width:700px; }}
.also .lab {{ display:block; font-size:24px; letter-spacing:.14em; color:var(--ink-2); margin-bottom:10px; }}
.also p {{ margin:0 0 8px; font-size:26px; line-height:1.3; color:var(--ink-2); }}
.frame {{ position:absolute; left:{FRAME_X}px; top:{FRAME_Y}px; width:{FRAME_W}px; height:{FRAME_H}px; box-sizing:content-box; }}
.cap {{ position:absolute; left:{FRAME_X}px; top:{FRAME_Y + FRAME_H + 20}px; width:{FRAME_W}px; font-size:24px; letter-spacing:.08em; color:var(--ink-2); }}
.see {{ position:absolute; left:{FRAME_X}px; top:{FRAME_Y + FRAME_H + 76}px; width:{FRAME_W}px; border-left:2px solid var(--ink-3); padding-left:22px; box-sizing:border-box; }}
.see .lab {{ display:block; font-size:24px; letter-spacing:.14em; color:var(--ink-2); margin-bottom:6px; }}
.see p {{ margin:0; font-size:28px; line-height:1.35; color:var(--ink-2); }}
.see b {{ font-weight:400; color:var(--ink); }}
.see b.warn {{ color:var(--warn); }}
.rail {{ position:absolute; left:96px; right:96px; top:900px; margin:0; padding:24px 0 0; list-style:none; display:grid; grid-template-columns:repeat(6,1fr); gap:24px; border-top:1px solid var(--rule); }}
.rail li {{ display:grid; gap:6px; position:relative; }}
.rail li::before {{ content:""; position:absolute; left:0; top:-25px; width:1px; height:12px; background:var(--ink-3); }}
.rail li.on::before {{ top:-25px; height:12px; width:2px; background:var(--sig); }}
.rail b {{ font-weight:400; font-size:26px; color:var(--ink-2); }}
.rail .n {{ font-size:22px; letter-spacing:.12em; color:var(--sig); }}
.rail li.on b {{ color:var(--ink); font-weight:500; }}
</style></head>
<body><main class="slide">
<div class="kicker"><span class="pill">Field assignment</span><span class="ln"></span><span class="mono">06 / 07</span></div>
<h1>Freeze it.</h1>
<p class="where">Back at the case. <b>$7,800</b> is still waiting.</p>
<p class="gloss">Four-eyes: no one person can approve a freeze alone.</p>
<ol class="steps">
<li><span class="n mono">1</span><span>Press <b>Stage</b> on <b>Hold pending withdrawal</b>.</span></li>
<li><span class="n mono">2</span><span>Open the <b>action shelf</b>. Press <b>Authorize</b>.</span></li>
<li><span class="n mono">3</span><span>Open <b>Compliance &amp; Audit</b>, then <b>Verifier</b>.</span></li>
<li><span class="n mono">4</span><span>Press <b>Verify Chain Continuity</b>.</span></li>
</ol>
<div class="type bonus"><span class="lab mono">BONUS · FINISH THE FREEZE</span><p>Stage it as the Analyst. Then sign in as Approver 1 and Approver 2, and press Authorize each time.</p></div>
<div class="frame" role="img" aria-label="Reserved for the screen recording"></div>
<div class="cap mono">STEPS 1 TO 4, RECORDED LIVE</div>
<div class="see"><span class="lab mono">YOU SHOULD SEE</span><p><b class="warn">A second person is needed.</b> Your request, <b>already on record</b>.</p></div>
<ol class="rail">{rail}</ol>
</main></body></html>
"""
(HERE / "slide-06.html").write_text(HTML)
print("wrote slide-06.html")
