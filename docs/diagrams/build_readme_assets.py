"""Builds the three README visuals into docs/img/ (1760 px wide so they stay legible at GitHub's ~880 px column).

  readme-case-flow.svg/png     one case from alert to sealed proof (the story); the only asset the README uses
  (an architecture and a tech-stack variant also exist in this file but are not used by the README: it keeps the original
   arch-system.svg, and the tech stack is a table)

Same design language as the deck diagrams (docs/diagrams/*): light Palantir-AIP-style panels, solid blue = a Google
service, grey = open source, outlined = anything else, amber = a human decision. Run: python3 build_readme_assets.py
"""
import subprocess
from html import escape
from pathlib import Path

OUT = Path(__file__).resolve().parent
IMG = Path(__file__).resolve().parents[1] / "img"
W = 1760
FONT = "'Avenir Next','Helvetica Neue',Helvetica,Arial,sans-serif"
INK, INK2, RULE = "#1b1d21", "#464a51", "#cfd0d2"
PANEL, CHIP, CANVAS = "#ececec", "#dedfe0", "#f7f7f5"
GBLUE = "#1a56c4"
ONT_BG, ONT_LINE = "#dfe7f6", "#8aa6dd"
AMBER, AMBER_TXT, RED = "#c98a12", "#8a5f08", "#c0392b"
AMBER_PILL = "#9a6200"
GREY = "#5d616a"
G, O, X = "g", "o", "x"
M = 32


class Svg:
    def __init__(self, h):
        self.h, self.o = h, []

    def add(self, s):
        self.o.append(s)

    def text(self, x, y, s, size=22, weight=400, fill=INK, anchor="start", spacing=0):
        sp = f' letter-spacing="{spacing}"' if spacing else ""
        self.add(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}"{sp}>{escape(s)}</text>')

    def rect(self, x, y, w, h, fill, stroke=None, sw=1.2, rx=0, dash=None):
        st = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
        d = f' stroke-dasharray="{dash}"' if dash else ""
        r = f' rx="{rx}"' if rx else ""
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"{st}{r}{d}/>')

    def pill(self, right, y, label, fill=GBLUE, size=21):
        w = 11.8 * len(label) + 30
        self.rect(right - w, y - 20, w, 32, AMBER_PILL if fill == AMBER else fill, rx=16)
        self.text(right - w / 2, y + 2, label, size, 600, "#ffffff", "middle")

    def num(self, x, y, n):
        self.rect(x, y - 17, 54, 33, CANVAS, "#8a8d93", 1.5, rx=16.5)
        self.text(x + 27, y + 7, str(n), 21, 600, INK, "middle")

    def varrow(self, x, y1, y2, both=False, color=GREY, width=3):
        up = y2 < y1
        a = y1 + (-15 if up else 15) if both else y1
        b = y2 + (15 if up else -15)
        self.add(f'<path d="M{x} {a}L{x} {b}" stroke="{color}" stroke-width="{width}"/>')
        self.add(f'<path d="M{x} {y2}l-10 {18 if up else -18}h20z" fill="{color}"/>')
        if both:
            self.add(f'<path d="M{x} {y1}l-10 {-18 if up else 18}h20z" fill="{color}"/>')

    def harrow(self, x1, x2, y, color=GREY, width=3):
        self.add(f'<path d="M{x1} {y}L{x2 - 15} {y}" stroke="{color}" stroke-width="{width}"/>')
        self.add(f'<path d="M{x2} {y}l-18 -10v20z" fill="{color}"/>')

    def save(self, name):
        body = "\n".join(self.o)
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{self.h}" viewBox="0 0 {W} {self.h}" font-family="{FONT}">'
               f'<rect width="{W}" height="{self.h}" fill="{CANVAS}"/>\n{body}\n</svg>')
        (OUT / f"{name}.svg").write_text(svg)
        subprocess.run(["rsvg-convert", "-w", str(W), str(OUT / f"{name}.svg"), "-o", str(IMG / f"{name}.png")], check=True)


def chip_w(label, kind, size=20):
    return len(label) * size * (0.58 if kind == G else 0.54) + 28


def chip(s, x, y, w, lines, kind=O, tag=None, h=None, fill=CHIP, stroke="#c0c1c4", sw=1.2, weight=400):
    h = h or (22 + 27 * len(lines))
    s.rect(x, y, w, h, fill, stroke, sw)
    for i, ln in enumerate(lines):
        s.text(x + 14, y + 34 + i * 27 - (0 if len(lines) > 1 else 0), ln, 22, weight)
    if tag:
        s.pill(x + w - 10, y, tag)
    return y + h


def tagchip(s, x, y, label, kind, size=20, h=38):
    cw = chip_w(label, kind, size)
    if kind == G:
        s.rect(x, y, cw, h, GBLUE, rx=h / 2)
        s.text(x + cw / 2, y + h / 2 + 7, label, size, 600, "#ffffff", "middle")
    elif kind == O:
        s.rect(x, y, cw, h, CHIP, "#c0c1c4", 1.2)
        s.text(x + cw / 2, y + h / 2 + 7, label, size, 500, INK, "middle")
    else:
        s.rect(x, y, cw, h, "#ffffff", "#8a8d93", 1.5)
        s.text(x + cw / 2, y + h / 2 + 7, label, size, 500, INK, "middle")
    return cw


def flow(s, x, y, w, chips, size=20, h=38, gap=9, draw=True):
    cx = cy = 0.0
    for label, kind in chips:
        cw = chip_w(label, kind, size)
        if cx and cx + cw > w:
            cx, cy = 0.0, cy + h + gap
        if draw:
            tagchip(s, x + cx, y + cy, label, kind, size, h)
        cx += cw + gap
    return cy + h


# ======================================================================= 1. case flow
def case_flow():
    H = 975
    s = Svg(H)
    cw, gap = 316, 28
    cols = [M + i * (cw + gap) for i in range(5)]
    xend = cols[-1] + cw
    stages = (("An alert fires", "what starts it"), ("EIOS builds the case", "how EIOS helps"), ("A person decides", "what the human does"),
              ("Two people agree", "who else must approve"), ("The proof is sealed", "what is left behind"))
    for i, (a, b) in enumerate(stages):
        s.num(cols[i], 36, i + 1)
        s.text(cols[i] + 66, 44, a, 27, 600)
        s.text(cols[i] + 66, 74, b, 21, 500, INK2)
    s.add(f'<path d="M{cols[0]} 96H{xend}" stroke="#8a8d93" stroke-width="2"/><path d="M{xend} 96l-14 -7v14z" fill="#8a8d93"/>')

    CH = 150
    L1 = (116, 46 + CH + 14)
    L2 = (L1[0] + L1[1] + 22, 342)
    L3 = (L2[0] + L2[1] + 22, 46 + CH + 14)
    for (y, h), fill, line in ((L1, PANEL, RULE), (L2, ONT_BG, ONT_LINE), (L3, PANEL, RULE)):
        s.rect(M - 12, y, xend - M + 24, h, fill, line, 1.5)
    s.text(M, L1[0] + 32, "THE INVESTIGATOR", 22, 600, spacing=0.4)
    s.text(M + 250, L1[0] + 32, "AML analyst. Reviews, edits, proposes.", 20, 500, INK2)
    s.text(M, L2[0] + 32, "EIOS", 22, 600, spacing=0.4)
    s.text(cols[4], L2[0] + 32, "Google services in blue.", 20, 500, INK2)

    def card(x, y, role, title, lines, gate=False, blocked=False, tag=None):
        stroke, sw, dash = ("#8a8d93", 1.4, None)
        if gate:
            stroke, sw = AMBER, 3
        if blocked:
            stroke, sw, dash = RED, 2, "8 6"
        s.rect(x, y, cw, CH, "#ffffff", stroke, sw, dash=dash)
        s.text(x + 16, y + 34, role, 20, 600, AMBER_TXT if gate else (RED if blocked else INK2), spacing=0.5)
        s.text(x + 16, y + 64, title, 25, 600)
        for i, ln in enumerate(lines):
            s.text(x + 16, y + 94 + i * 25, ln, 21, 400, INK2)
        if tag:
            s.pill(x + cw - 10, y, tag, fill=AMBER if gate else RED, size=19)

    c1, c3 = L1[0] + 46, L3[0] + 46
    card(cols[0], c1, "INVESTIGATOR", "Opens the top alert", ["Case CR84920 is first", "in the queue."])
    card(cols[1], c1, "INVESTIGATOR", "Reads one clear screen", ["Not five systems. Every", "number shows its source."])
    card(cols[2], c1, "INVESTIGATOR", "Reviews, edits, decides", ["Edits the report and asks", "to hold the withdrawals."], gate=True, tag="HUMAN DECISION")
    card(cols[3], c1, "INVESTIGATOR", "Can\u2019t approve own hold", ["Two people are required:", "the proposer can\u2019t approve."], blocked=True, tag="BLOCKED BY DESIGN")
    card(cols[3], c3, "SECOND OFFICER", "Approves the hold", ["Reviews the evidence. It", "expires if nobody acts."], gate=True, tag="HUMAN DECISION")
    card(cols[4], c3, "COMPLIANCE HEAD", "Checks and signs off", ["Verifies the record is intact", "and signs off the report."])

    # the payoff, in the space the cards leave free
    ty = L3[0] + 62
    s.text(cols[0] + 4, ty, "The AI proposes.", 36, 600, INK2)
    s.text(cols[0] + 4, ty + 50, "People decide.", 36, 600, AMBER_TXT)
    s.text(cols[0] + 4, ty + 100, "The record remembers.", 36, 600, INK)

    ey, eh = L2[0] + 46, L2[1] - 46 - 12
    for x in cols:
        s.rect(x, ey, cw, eh, CANVAS, ONT_LINE, 1.5)
    ix, iw = lambda i: cols[i] + 12, cw - 24

    def cell(i, items):
        y = ey + 40
        for it in items:
            if it[0] == "alert":
                s.rect(ix(i), y, iw, 118, "#ffffff", INK, 2.5)
                for k, ln in enumerate(it[1]):
                    s.text(ix(i) + 14, y + 38 + k * 27, ln, 22, 600)
                s.pill(ix(i) + iw - 10, y, "TRIGGER", fill=INK2, size=19)
                y += 118 + 36
            else:
                _, lines, tag = it
                h = 22 + 27 * len(lines) + 4
                s.rect(ix(i), y, iw, h, CHIP, "#c0c1c4", 1.2)
                for k, ln in enumerate(lines):
                    s.text(ix(i) + 14, y + 34 + k * 27, ln, 22)
                if tag:
                    s.pill(ix(i) + iw - 10, y, tag)
                y += h + 36

    cell(0, [("alert", ["$8,000 deposited", "vs $500 declared (16\u00d7),", "then 96% withdrawn"]), ("c", ["Every transaction", "checked on arrival"], "Pub/Sub")])
    cell(1, [("c", ["Spots a ring: 23", "accounts share a device", "and payment method"], "BigQuery Graph"), ("c", ["Quotes the exact rule", "that applies"], "Agent Search")])
    cell(2, [("c", ["Drafts the case summary", "and the report (SAR)"], "Vertex AI"), ("c", ["No number without proof:", "unverified drafts refused"], None)])
    cell(3, [("c", ["The proposal becomes a", "signed request that", "expires in 15 minutes"], "Cloud KMS"), ("c", ["The AI can only propose.", "It cannot approve or act."], None)])
    cell(4, [("c", ["The hold is carried out", "once; a receipt is kept"], "Firestore"), ("c", ["Each approval joins a", "record that can\u2019t be", "edited. Evidence sealed."], None)])

    cx = lambda i: cols[i] + 60
    s.varrow(cx(0), ey, c1 + CH, color=GREY)
    s.varrow(cx(1), ey, c1 + CH, both=True)
    s.varrow(cx(2), ey, c1 + CH, both=True)
    s.add(f'<path d="M{cx(3)} {ey}V{c1 + CH}" stroke="{RED}" stroke-width="3" stroke-dasharray="8 6"/>')
    my = (ey + c1 + CH) / 2
    s.add(f'<circle cx="{cx(3)}" cy="{my}" r="19" fill="#ffffff" stroke="{RED}" stroke-width="3"/>')
    s.add(f'<path d="M{cx(3) - 8} {my - 8}l16 16M{cx(3) + 8} {my - 8}l-16 16" stroke="{RED}" stroke-width="3"/>')
    s.text(cx(3) + 32, my + 7, "four-eyes rule", 20, 600, RED)
    s.varrow(cx(3), ey + eh, c3, both=True, color=AMBER)
    s.varrow(cx(4), ey + eh, c3)
    mid = ey + eh // 2
    s.harrow(cols[0] + cw + 1, cols[1] - 1, mid)
    s.harrow(cols[1] + cw + 1, cols[2] - 1, mid)
    s.harrow(cols[2] + cw + 1, cols[3] - 1, mid, color=AMBER)
    s.harrow(cols[3] + cw + 1, cols[4] - 1, mid)

    fy = L3[0] + L3[1] + 30
    s.text(xend + 12, fy, "Case CR84920 is engine output on the seeded world. Ids and figures are synthetic.", 20, 500, INK2, "end")
    s.save("readme-case-flow")


# ======================================================================= 2. architecture
def architecture():
    H = 1180
    s = Svg(H)
    pw, pg = 536, 44
    xs = [M + i * (pw + pg) for i in range(3)]
    xend = xs[-1] + pw

    def panel(x, y, w, h, title, sub, fill=PANEL, line=RULE):
        s.rect(x, y, w, h, fill, line, 1.5)
        s.text(x + 16, y + 44, title, 28, 600, spacing=0.3)
        s.text(x + 16, y + 74, sub, 21, 500, INK2)

    def rows(x, y, w, items, size=22, h=50, gap=36, amber_label=None):
        for label, tag in items:
            hero = label == amber_label
            s.rect(x, y, w, h, "#ffffff" if hero else CHIP, AMBER if hero else "#c0c1c4", 3 if hero else 1.2)
            s.text(x + 14, y + h / 2 + 8, label, size, 600 if hero else 400)
            if tag:
                s.pill(x + w - 10, y, tag, fill=AMBER if tag == "HUMAN" else GBLUE, size=19)
            y += h + gap
        return y

    top_y, top_h = 28, 342
    panel(xs[0], top_y, pw, top_h, "WORKSTATIONS", "One per role, on Cloud Run")
    flow(s, xs[0] + 16, top_y + 100, pw - 32, [("AML investigator", O), ("Partner manager", O), ("Executive", O), ("Compliance & audit", O),
                                                  ("Data operations", O), ("Geospatial", O)], size=21, h=42, gap=10)
    flow(s, xs[0] + 16, top_y + 250, pw - 32, [("Identity Platform", G), ("Google Maps", G), ("deck.gl", O)], size=20, h=40, gap=10)

    panel(xs[1], top_y, pw, top_h, "GATEWAY", "Public web, private API")
    rows(xs[1] + 16, top_y + 122, pw - 32, [("Next.js web", "Cloud Run"), ("FastAPI gateway", "Cloud Run"), ("Telemetry", "Cloud Trace")], gap=30)

    panel(xs[2], top_y, pw, top_h, "AGENTS", "Google ADK, one per workstation")
    rows(xs[2] + 16, top_y + 122, pw - 32, [("Drafter on Gemini", "Vertex AI"), ("Assembler: no number without proof", None),
                                              ("Screening", "Model Armor")], gap=30)

    by, bh = top_y + top_h + 56, 190
    s.rect(M, by, xend - M, bh, ONT_BG, ONT_LINE, 1.5)
    s.text(M + 16, by + 44, "ONTOLOGY", 28, 600, spacing=0.3)
    s.text(M + 200, by + 46, "The only way in. No approve or execute tool exists.", 30, 600, INK)
    items = [("Metric registry", None), ("Entity graph", "BigQuery Graph"), ("Governed tool port", None), ("Metric auditor", None), ("Action requests", None)]
    bw, bgp = (xend - M - 32 - 4 * 18) / 5, 18
    for i, (label, tag) in enumerate(items):
        x = M + 16 + i * (bw + bgp)
        hero = label == "Governed tool port"
        s.rect(x, by + 100, bw, 62, "#c5d5f3" if hero else CHIP, "#8a8d93" if hero else "#c0c1c4", 1.8 if hero else 1.2)
        s.text(x + bw / 2, by + 140, label, 22, 600 if hero else 400, INK, "middle")
        if tag:
            s.pill(x + bw - 8, by + 100, tag, size=19)
    action_x = M + 16 + 4 * (bw + bgp) + bw / 2

    bot_y = by + bh + 60
    bot_h = H - bot_y - 76
    panel(xs[0], bot_y, pw, bot_h, "ENGINES", "Deterministic. Models never compute.")
    flow(s, xs[0] + 16, bot_y + 100, pw - 32, [("Alert triage", O), ("Typologies", O), ("Churn hazard", O), ("Causal model", O), ("Forecast + what-if", O),
                                                 ("Graph queries", G)], size=21, h=42, gap=10)
    panel(xs[1], bot_y, pw, bot_h, "DATA", "Synthetic activity, real public sources")
    flow(s, xs[1] + 16, bot_y + 100, pw - 32, [("BigQuery", G), ("Pub/Sub", G), ("Cloud Storage", G), ("Agent Search", G), ("DuckDB", O), ("Parquet", O),
                                                 ("FATF", X), ("Overture Maps", X), ("IPinfo", X)], size=21, h=42, gap=10)
    panel(xs[2], bot_y, pw, bot_h, "ACTIONS", "Agents propose, people approve")
    rows(xs[2] + 16, bot_y + 122, pw - 32, [("Approval requests", None), ("Signing", "Cloud KMS"), ("Four-eyes approval", "HUMAN"), ("Write-once ledger", "Firestore")],
         size=22, h=50, gap=30, amber_label="Four-eyes approval")

    # request path: workstation -> gateway -> agents -> ontology
    s.harrow_both = None
    mid_y = top_y + 150
    s.add(f'<path d="M{xs[0] + pw + 1} {mid_y}H{xs[1] - 1}" stroke="{GREY}" stroke-width="3"/>')
    s.add(f'<path d="M{xs[1] - 1} {mid_y}l-17 -9v18z" fill="{GREY}"/><path d="M{xs[0] + pw + 1} {mid_y}l17 -9v18z" fill="{GREY}"/>')
    s.add(f'<path d="M{xs[1] + pw + 1} {mid_y}H{xs[2] - 1}" stroke="{GREY}" stroke-width="3"/>')
    s.add(f'<path d="M{xs[2] - 1} {mid_y}l-17 -9v18z" fill="{GREY}"/><path d="M{xs[1] + pw + 1} {mid_y}l17 -9v18z" fill="{GREY}"/>')
    s.varrow(xs[2] + pw // 2, top_y + top_h, by, both=True)
    s.varrow(xs[0] + pw // 2, by + bh, bot_y, both=True)
    s.varrow(xs[1] + pw // 2, by + bh, bot_y, both=True)
    s.varrow(int(action_x), by + bh, bot_y + 122, color=AMBER, width=3.4)
    s.text(int(action_x) - 16, by + bh + 38, "propose, then a person approves", 21, 600, AMBER_TXT, "end")

    fy = H - 34
    s.rect(M, fy - 22, 54, 28, GBLUE, rx=14)
    s.text(M + 66, fy, "Google service", 20, 500)
    s.rect(M + 250, fy - 22, 40, 28, CHIP, "#c0c1c4", 1.2)
    s.text(M + 302, fy, "open source or EIOS code", 20, 500)
    s.rect(M + 600, fy - 22, 40, 28, "#ffffff", "#8a8d93", 1.5)
    s.text(M + 652, fy, "public data", 20, 500)
    s.rect(M + 820, fy - 22, 54, 28, AMBER_PILL, rx=14)
    s.text(M + 886, fy, "a person decides", 20, 500)
    s.save("readme-architecture")


# ======================================================================= 3. tech stack
def tech_stack():
    cats = [
        (1, "SEE", [("Next.js", O), ("React", O), ("TypeScript", O), ("Tailwind CSS", O), ("deck.gl", O), ("Google Maps API", G)]),
        (2, "SERVE", [("Python 3.14", O), ("FastAPI", O), ("Pydantic", O), ("Uvicorn", O)]),
        (3, "THINK", [("Vertex AI", G), ("Gemini", G), ("Agent Search", G), ("Google ADK", O)]),
        (4, "COMPUTE", [("NumPy", O), ("SciPy", O), ("scikit-learn", O), ("pandas", O), ("Polars", O), ("NetworkX", O)]),
        (5, "DATA", [("BigQuery", G), ("BigQuery Graph", G), ("Firestore", G), ("Pub/Sub", G), ("DuckDB", O), ("Parquet", O)]),
        (6, "SOURCES", [("IPinfo", X), ("Overture Maps", X), ("FATF", X), ("Basel AML Index", X), ("ICIJ", X), ("World Bank", X)]),
        (7, "PROTECT", [("Cloud KMS", G), ("Secret Manager", G), ("Identity Platform", G), ("Model Armor", G)]),
        (8, "RUN", [("Cloud Run", G), ("Cloud Trace", G), ("Cloud Logging", G), ("OpenTelemetry", O)]),
        (9, "SHIP", [("Cloud Build", G), ("Terraform", X), ("Docker", O), ("GitHub Actions", X), ("uv", O)]),
        (10, "PROVE", [("pytest", O), ("Vitest", O), ("Promptfoo", O), ("Newman", O), ("mypy", O), ("CodeQL", X)]),
    ]
    sub = {1: "screens and maps", 2: "APIs and services", 3: "agents and models", 4: "analytics", 5: "stores, streams, graph", 6: "public data",
           7: "identity, secrets, signing", 8: "runtime and tracing", 9: "build and deploy", 10: "test, evaluate, scan"}
    pw, pg = 316, 29
    xs = [M + i * (pw + pg) for i in range(5)]
    ph = 300
    H = 28 + 2 * ph + 24 + 96
    s = Svg(H)
    for idx, (n, title, chips) in enumerate(cats):
        x, y = xs[idx % 5], 28 + (idx // 5) * (ph + 24)
        s.rect(x, y, pw, ph, PANEL, RULE, 1.5)
        s.num(x + 14, y, n)
        s.text(x + 16, y + 48, title, 27, 600, spacing=0.3)
        s.text(x + 16, y + 74, sub[n], 18, 400, INK2)
        flow(s, x + 14, y + 94, pw - 28, chips, size=19, h=36, gap=8)
    fy = H - 48
    s.rect(M, fy - 22, 54, 28, GBLUE, rx=14)
    s.text(M + 66, fy, "Google service", 19)
    s.rect(M + 232, fy - 22, 40, 28, CHIP, "#c0c1c4", 1.2)
    s.text(M + 284, fy, "open source", 19)
    s.rect(M + 446, fy - 22, 40, 28, "#ffffff", "#8a8d93", 1.5)
    s.text(M + 498, fy, "commercial, source-available or public data", 19)
    s.text(W - M, fy, "Headline technologies. The full list is below.", 19, 400, INK2, "end")
    s.save("readme-tech-stack")


if __name__ == "__main__":
    case_flow()
    print("ok")
