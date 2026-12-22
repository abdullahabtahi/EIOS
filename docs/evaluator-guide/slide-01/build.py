"""Build evaluator-guide slide 1 (1920x1080) in the field-report world.

Every figure on the slide is read from data.json (a baked snapshot with its
endpoint and as-of date). Run: python3 build.py  ->  slide-01.html
"""
import json
import math
from pathlib import Path

HERE = Path(__file__).parent
DATA = json.loads((HERE / "data.json").read_text())
OUTLINES = json.loads(
    (HERE / "../../../EIOS/web-prototype/public/landing/geo/countries.json").read_text()
)

GW = DATA["gateway"]
HOMES = GW["home_countries"]  # [{iso2, accounts}]
EXIT_ISO = GW["country"]
ACCOUNTS = GW["accounts"]
JUMPS = GW["impossible_jumps"]
N_COUNTRIES = len(HOMES)
AS_OF = DATA["_header"]["as_of"][:16].replace("T", " ") + " UTC"

# Country anchor points (lon, lat): capital or centroid, only to place a dot.
ANCHOR = {
    "NG": (8.7, 9.1), "TH": (101.0, 15.0), "VN": (106.0, 16.0), "SG": (103.8, 1.35),
    "MY": (102.0, 4.2), "ID": (113.9, -0.8), "IN": (78.9, 21.0), "CO": (-74.0, 4.6),
    "BR": (-51.9, -14.2),
}

# Slab: lon/lat window drawn as an isometric plane.
LON0, LON1, LAT0, LAT1 = -85.0, 130.0, -28.0, 34.0
S = 3.9  # px per degree before the isometric turn
ORIGIN = (1100.0, 250.0)  # screen position of the slab's top corner
C30, S30 = math.cos(math.radians(30)), math.sin(math.radians(30))
THICK = 16


def proj(lon: float, lat: float) -> tuple[float, float]:
    u = (lon - LON0) * S
    v = (LAT1 - lat) * S
    return (ORIGIN[0] + (u - v) * C30, ORIGIN[1] + (u + v) * S30)


def clamp_ring(ring):
    return [(min(max(x, LON0), LON1), min(max(y, LAT0), LAT1)) for x, y in ring]


def path_of(geom) -> str:
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    d = []
    for poly in polys:
        for ring in poly:
            if not any(LON0 <= x <= LON1 and LAT0 <= y <= LAT1 for x, y in ring):
                continue
            pts = [proj(x, y) for x, y in clamp_ring(ring)]
            d.append("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + "Z")
    return "".join(d)


involved = {h["iso2"] for h in HOMES} | {EXIT_ISO}
outline_bg, outline_hi = [], []
for f in OUTLINES["features"]:
    p = path_of(f["geometry"])
    if not p:
        continue
    (outline_hi if f["properties"]["iso2"] in involved else outline_bg).append(p)

# Slab body: top face, thickness edges.
c = [proj(LON0, LAT1), proj(LON1, LAT1), proj(LON1, LAT0), proj(LON0, LAT0)]
top = "M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in c) + "Z"
side = (
    f"M{c[3][0]:.1f},{c[3][1]:.1f}L{c[3][0]:.1f},{c[3][1] + THICK:.1f}"
    f"L{c[2][0]:.1f},{c[2][1] + THICK:.1f}L{c[1][0]:.1f},{c[1][1] + THICK:.1f}"
    f"M{c[2][0]:.1f},{c[2][1]:.1f}L{c[2][0]:.1f},{c[2][1] + THICK:.1f}"
)

# Graticule every 15 degrees.
grat = []
for lon in range(-75, 131, 15):
    a, b = proj(lon, LAT1), proj(lon, LAT0)
    grat.append(f"M{a[0]:.1f},{a[1]:.1f}L{b[0]:.1f},{b[1]:.1f}")
for lat in range(-15, 34, 15):
    a, b = proj(LON0, lat), proj(LON1, lat)
    grat.append(f"M{a[0]:.1f},{a[1]:.1f}L{b[0]:.1f},{b[1]:.1f}")

ex, ey = proj(*ANCHOR[EXIT_ISO])


def arc(x0, y0, x1, y1, lift):
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2 - lift
    return f"M{x0:.1f},{y0:.1f}Q{mx:.1f},{my:.1f} {x1:.1f},{y1:.1f}"


arcs, dots, tags = [], [], []
for h in HOMES:
    hx, hy = proj(*ANCHOR[h["iso2"]])
    dist = math.hypot(hx - ex, hy - ey)
    arcs.append(
        f'<path d="{arc(hx, hy, ex, ey, 0.34 * dist)}" class="arc" '
        f'style="stroke-width:{0.9 + 0.35 * h["accounts"]:.2f}px"/>'
    )
    dots.append(f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="6" class="home"/>')

# The one figure the title does not already say, drawn at the node it describes.
LBL_X, LBL_Y = 1400.0, 140.0

SVG = f"""
<svg viewBox="0 0 1920 1080" xmlns="http://www.w3.org/2000/svg" role="img"
 aria-label="{N_COUNTRIES} countries, {ACCOUNTS} accounts, all logging in through one shared login point in Nigeria, with {JUMPS} impossible trips between logins.">
 <defs><clipPath id="slab"><path d="{top}"/></clipPath></defs>
 <path d="{side}" class="edge"/>
 <path d="{top}" class="face"/>
 <g clip-path="url(#slab)">
  <path d="{''.join(grat)}" class="grat"/>
  <path d="{''.join(outline_bg)}" class="land"/>
  <path d="{''.join(outline_hi)}" class="land hi"/>
 </g>
 <path d="{top}" class="face-line"/>
 {''.join(arcs)}
 {''.join(dots)}
 <circle cx="{ex:.1f}" cy="{ey:.1f}" r="44" class="warnring"/>
 <circle cx="{ex:.1f}" cy="{ey:.1f}" r="27" class="warnring thin"/>
 <circle cx="{ex:.1f}" cy="{ey:.1f}" r="11" class="exit"/>
 <text x="{ex - 54:.1f}" y="{ey + 84:.1f}" class="mono node">NIGERIA</text>
 <path d="M{ex + 14:.1f},{ey - 46:.1f}L{LBL_X - 22:.1f},{LBL_Y + 60:.1f}" class="leader"/>
 <path d="M{LBL_X - 14:.1f},{LBL_Y - 6:.1f}h-9v132h9" class="bracket"/>
 <text x="{LBL_X:.1f}" y="{LBL_Y + 14:.1f}" class="mono lab">ONE LOGIN POINT</text>
 <text x="{LBL_X:.1f}" y="{LBL_Y + 72:.1f}" class="num">{JUMPS}</text>
 <text x="{LBL_X:.1f}" y="{LBL_Y + 112:.1f}" class="cap">impossible trips between logins</text>
</svg>
"""

STEPS = [
    ("02", "Ask the map"),
    ("03", "Test its honesty"),
    ("04", "Open the case"),
    ("05", "Write the report"),
    ("06", "Freeze it"),
    ("07", "Your turn"),
]
legend = "".join(f'<li><span class="n mono">{n}</span><b>{t}</b></li>' for n, t in STEPS)

HTML = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>EIOS evaluator guide, 01 of 06</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400&family=Schibsted+Grotesk:wght@400;500&display=swap" rel="stylesheet">
<style>
.slide {{
  --ground:#0e1116; --ink:#ecebe6; --ink-2:rgb(236 235 230 / .68); --ink-3:rgb(236 235 230 / .34);
  --rule:rgb(236 235 230 / .16); --sig:#9db7cf; --warn:#d6a15f;
  --sans:"Schibsted Grotesk","Inter","Helvetica Neue",system-ui,sans-serif;
  --mono:"JetBrains Mono",ui-monospace,Menlo,monospace;
  width:1920px; height:1080px; position:relative; overflow:hidden;
  background:var(--ground); color:var(--ink); font-family:var(--sans); -webkit-font-smoothing:antialiased;
}}
body {{ margin:0; background:#000; }}
.slide svg {{ position:absolute; inset:0; width:1920px; height:1080px; }}
.mono {{ font-family:var(--mono); }}
.face {{ fill:rgb(236 235 230 / .025); }} .face-line {{ fill:none; stroke:rgb(236 235 230 / .42); stroke-width:1.2; }}
.edge {{ fill:none; stroke:rgb(236 235 230 / .42); stroke-width:1.2; }}
.grat {{ fill:none; stroke:rgb(236 235 230 / .2); stroke-width:.8; }}
.land {{ fill:none; stroke:rgb(236 235 230 / .24); stroke-width:.9; }}
.land.hi {{ stroke:rgb(236 235 230 / .6); stroke-width:1.2; }}
.arc {{ fill:none; stroke:var(--sig); stroke-linecap:round; opacity:.95; }}
.home {{ fill:var(--ground); stroke:var(--sig); stroke-width:1.6; }}
.exit {{ fill:var(--sig); }}
.warnring {{ fill:none; stroke:var(--warn); stroke-width:2; }} .warnring.thin {{ stroke-width:1.2; opacity:.8; }}
.leader {{ stroke:var(--ink-2); stroke-width:1.2; stroke-dasharray:4 6; fill:none; }}
.bracket {{ stroke:var(--ink-2); stroke-width:1.2; fill:none; }}
.node {{ font-size:22px; letter-spacing:.14em; fill:var(--ink); }}
.lab {{ font-size:20px; letter-spacing:.14em; fill:var(--ink-2); }}
.num {{ font-family:var(--mono); font-size:56px; fill:var(--ink); }}
.cap {{ font-size:24px; fill:var(--ink-2); font-family:var(--sans); }}
.kicker {{ position:absolute; left:96px; top:64px; display:flex; align-items:center; gap:20px; }}
.pill {{ border:1px solid var(--ink-2); border-radius:999px; padding:8px 22px; color:var(--ink); font-size:22px; }}
.kicker .ln {{ width:48px; height:1px; background:var(--ink-3); }}
.kicker .mono {{ font-size:22px; letter-spacing:.12em; color:var(--ink-2); }}
/* Four levels, nothing else: 1 title, 2 question, 3 role and task, 4 labels. The one boxed element is the action. */
h1 {{ position:absolute; left:96px; top:150px; margin:0; width:900px; font-weight:400; font-size:100px; line-height:1.02; letter-spacing:-.03em; }}
.q {{ position:absolute; left:96px; top:480px; margin:0; font-size:42px; letter-spacing:-.01em; color:var(--ink-2); white-space:nowrap; }}
.lede {{ position:absolute; left:96px; top:600px; width:780px; font-size:28px; line-height:1.45; color:var(--ink-2); margin:0; }}
.lede b {{ color:var(--ink); font-weight:400; }}
.start {{ position:absolute; left:96px; top:730px; display:flex; align-items:baseline; gap:20px; padding:20px 32px 20px 24px; border:1px solid var(--sig); }}
.start .n {{ font-size:22px; letter-spacing:.12em; color:var(--sig); }}
.start b {{ font-weight:500; font-size:30px; color:var(--ink); letter-spacing:-.005em; }}
.rail {{ position:absolute; left:96px; right:96px; top:900px; margin:0; padding:24px 0 0; list-style:none; display:grid; grid-template-columns:repeat(6,1fr); gap:24px; border-top:1px solid var(--rule); }}
.rail li {{ display:grid; gap:6px; position:relative; }}
.rail li::before {{ content:""; position:absolute; left:0; top:-25px; width:1px; height:12px; background:var(--ink-3); }}
.rail b {{ font-weight:400; font-size:26px; color:var(--ink-2); }}
.rail .n {{ font-size:22px; letter-spacing:.12em; color:var(--sig); }}
</style></head>
<body><main class="slide">
{SVG}
<div class="kicker"><span class="pill">Field assignment</span><span class="ln"></span><span class="mono">01 / 07 &nbsp;·&nbsp; ~5 MIN</span></div>
<h1>{ACCOUNTS} accounts.<br>{N_COUNTRIES} countries.<br>One login point.</h1>
<p class="q">A criminal network, or just a shared VPN?</p>
<p class="lede"><b>You are the investigator on duty.</b> Decide whether to freeze these accounts, and prove why.</p>
<div class="start"><span class="n mono">01</span><b>Start with the top shared login point.</b></div>
<ol class="rail">{legend}</ol>
</main></body></html>
"""
(HERE / "slide-01.html").write_text(HTML)
print("wrote slide-01.html", len(HTML), "bytes")
