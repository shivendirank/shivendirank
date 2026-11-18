"""Render the profile README cards into cards/*.svg from data/profile.json.

The cards are shown through <img>, so they only use what works there: an inline
<style> block with CSS keyframes and fonts embedded as base64 WOFF2 data URIs.
No SMIL and no scripts, so every animation switches off under
prefers-reduced-motion. Every animated element's resting style is its final
frame, which is what STATIC=1 (and reduced motion) shows.

    python scripts/render_cards.py            # animated
    STATIC=1 python scripts/render_cards.py   # final frame, for screenshots
"""

import base64
import datetime as dt
import hashlib
import json
import os
import sys
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import config as C  # noqa: E402

STATIC = os.environ.get("STATIC") == "1"
OUT = ROOT / "cards"

# Seconds at which each card starts, so the page plays top to bottom.
T_HERO, T_GRAPH, T_MONTHS, T_TILES, T_REPOS = 0.0, 1.5, 2.4, 3.2, 4.0


def esc(s):
    return escape(str(s), {'"': "&quot;"})


def font_face():
    def face(family, fname):
        b64 = base64.b64encode((ROOT / "fonts" / fname).read_bytes()).decode()
        return (
            "@font-face{font-family:'%s';font-weight:100 900;"
            "src:url(data:font/woff2;base64,%s) format('woff2')}" % (family, b64)
        )

    return face("Geist", "geist.woff2") + face("Geist Mono", "geist-mono.woff2")


BASE_CSS = """
text{font-family:'Geist',ui-sans-serif,system-ui,-apple-system,'Segoe UI',sans-serif}
.m{font-family:'Geist Mono',ui-monospace,SFMono-Regular,Menlo,monospace}
.fb{transform-box:fill-box;transform-origin:center}
.fbb{transform-box:fill-box;transform-origin:bottom}
.rise{animation:rise .7s cubic-bezier(.2,.8,.2,1) both}
.fade{animation:fade .6s ease both}
.pop{animation:pop .45s cubic-bezier(.3,1.6,.5,1) both}
.grow{animation:grow .8s cubic-bezier(.2,.8,.2,1) both}
.swing{animation:swing 1.1s cubic-bezier(.2,.8,.2,1) both}
.blink{animation:blink 1s steps(1) infinite}
.nudge{animation:nudge 1.8s ease-in-out infinite}
.pulse{animation:pulse 1.8s ease-in-out infinite}
.ring{opacity:0;animation:ring 3.2s ease-out infinite}
.frame{opacity:0;animation:blip .05s linear}
@keyframes rise{from{opacity:0;transform:translateY(16px)}to{opacity:1;transform:none}}
@keyframes fade{from{opacity:0}to{opacity:1}}
@keyframes pop{0%{opacity:0;transform:scale(0)}100%{opacity:1;transform:scale(1)}}
@keyframes grow{from{transform:scaleY(0)}to{transform:scaleY(1)}}
@keyframes swing{0%{opacity:0;transform:translateY(70px) rotate(-8deg)}55%{opacity:1;transform:translateY(-8px) rotate(1.5deg)}78%{transform:translateY(3px) rotate(-.6deg)}100%{opacity:1;transform:none}}
@keyframes blink{50%{opacity:0}}
@keyframes nudge{0%,100%{transform:translate(0,0)}50%{transform:translate(3px,-3px)}}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.3}}
@keyframes ring{0%{opacity:.55;transform:scale(.15)}70%,100%{opacity:0;transform:scale(1)}}
@keyframes blip{from{opacity:1}to{opacity:1}}
"""

OFF_CSS = "*{animation:none!important}"


def svg(w, h, body, label, css=""):
    motion = OFF_CSS if STATIC else "@media (prefers-reduced-motion:reduce){%s}" % OFF_CSS
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        'role="img" aria-label="{label}" fill="none">'
        "<title>{label}</title>"
        "<style>{fonts}{base}{css}{motion}</style>{body}</svg>\n"
    ).format(w=w, h=h, label=esc(label), fonts=font_face(), base=BASE_CSS, css=css, motion=motion, body=body)


def delay(t):
    return "animation-delay:%.3fs" % t


def frame(w, h, extra=""):
    """Card background: near-black glass with a faint top highlight."""
    return (
        '<defs><linearGradient id="hl" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset="0" stop-color="#fff" stop-opacity="0"/>'
        '<stop offset=".5" stop-color="#fff" stop-opacity=".18"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>%s</defs>'
        '<rect x=".5" y=".5" width="%s" height="%s" rx="16" fill="%s" stroke="%s"/>'
        '<rect x="40" y=".5" width="%s" height="1" fill="url(#hl)"/>'
    ) % (extra, w - 1, h - 1, C.SURFACE, C.BORDER, w - 80)


def mono_w(text, size):
    return len(text) * size * 0.6


def arrow(x, y, color, t):
    """A small up-right arrow that nudges."""
    return (
        '<g class="fade" style="%s"><g class="nudge fb" style="%s">'
        '<path d="M%d %dL%d %dM%d %dH%dV%d" stroke="%s" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'
        "</g></g>"
    ) % (delay(t), delay(t + 1), x, y + 10, x + 10, y, x + 2, y, x + 10, y + 8, color)


# ---------------------------------------------------------------- data helpers


def load():
    return json.loads((ROOT / "data" / "profile.json").read_text())


def parse(d):
    return dt.date.fromisoformat(d)


def streaks(days):
    longest = run = 0
    for d in days:
        run = run + 1 if d["count"] else 0
        longest = max(longest, run)
    current = 0
    for d in reversed(days):
        if d["count"]:
            current += 1
        elif current or d is not days[-1]:
            break
    return longest, current


def monthly(days, n=12):
    totals = {}
    for d in days:
        totals[d["date"][:7]] = totals.get(d["date"][:7], 0) + d["count"]
    last = parse(days[-1]["date"])
    months = []
    y, m = last.year, last.month
    for _ in range(n):
        months.append(("%04d-%02d" % (y, m), dt.date(y, m, 1)))
        y, m = (y, m - 1) if m > 1 else (y - 1, 12)
    return [(d, totals.get(k, 0)) for k, d in reversed(months)]


def weeks_of(days):
    """Split days into Sunday-start columns, like GitHub's graph."""
    cols, col = [], []
    for d in days:
        if parse(d["date"]).weekday() == 6 and col:
            cols.append(col)
            col = []
        col.append(d)
    if col:
        cols.append(col)
    return cols


def fmt_day(d):
    return "%s %d" % (d.strftime("%b"), d.day)


# ---------------------------------------------------------------- hero


def ledger(days, x0, y0, t0):
    """The last four weeks of activity as a sha-256 hash chain."""
    cols = weeks_of(days)
    earlier = [d for c in cols[:-4] for d in c]
    prev = hashlib.sha256(json.dumps(earlier, sort_keys=True).encode()).hexdigest()
    blocks = []
    for col in cols[-4:]:
        payload = prev + json.dumps(col, sort_keys=True)
        h = hashlib.sha256(payload.encode()).hexdigest()
        blocks.append((col, h))
        prev = h

    w, h_ = 324, 284
    out = [
        '<g class="fade" style="%s">' % delay(t0),
        '<rect x="%d" y="%d" width="%d" height="%d" rx="12" fill="#0c0c0c" stroke="%s"/>' % (x0, y0, w, h_, C.BORDER),
        '<text class="m" x="%d" y="%d" font-size="10.5" letter-spacing="1.5" fill="%s">ACTIVITY LEDGER</text>' % (x0 + 18, y0 + 26, C.MUTED),
        '<text class="m" x="%d" y="%d" font-size="10.5" fill="%s" text-anchor="end">sha-256</text>' % (x0 + w - 18, y0 + 26, C.DIM),
        "</g>",
    ]
    ry0, step, rh = y0 + 42, 54, 42
    line_x = x0 + 34
    # chain line with a dot that travels down it
    out.append(
        '<g class="fade" style="%s"><line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s" stroke-dasharray="2 4"/></g>'
        % (delay(t0 + 0.3), line_x, ry0 + rh / 2, line_x, ry0 + 3 * step + rh / 2, C.DIM)
    )
    if not STATIC:
        out.append(
            "<style>@keyframes travel{0%%{transform:translateY(0);opacity:0}10%%{opacity:1}90%%{opacity:1}100%%{transform:translateY(%dpx);opacity:0}}"
            ".travel{opacity:0;animation:travel 2.6s ease-in-out infinite}</style>" % (3 * step)
        )
        out.append(
            '<circle class="travel" style="%s" cx="%d" cy="%d" r="2.5" fill="%s"/>'
            % (delay(t0 + 1.6), line_x, ry0 + rh / 2, C.ACCENT)
        )
    for i, (col, hx) in enumerate(blocks):
        y = ry0 + i * step
        start, end = parse(col[0]["date"]), parse(col[-1]["date"])
        total = sum(d["count"] for d in col)
        head = i == len(blocks) - 1
        wk = (start + dt.timedelta(days=1)).isocalendar()[1]  # Sunday-start column: label by its Monday
        accent = C.ACCENT if head else C.TEXT
        out.append('<g class="rise" style="%s">' % delay(t0 + 0.35 + i * 0.18))
        out.append(
            '<rect x="%d" y="%d" width="%d" height="%d" rx="8" fill="%s" stroke="%s"/>'
            % (x0 + 12, y, w - 24, rh, "#141a05" if head else "#111", "rgba(200,255,0,.35)" if head else C.BORDER)
        )
        out.append(
            '<rect x="%d" y="%d" width="28" height="22" rx="5" fill="%s"/>'
            % (line_x - 14, y + 10, C.ACCENT if head else "#1d1d1d")
        )
        out.append(
            '<text class="m" x="%d" y="%d" font-size="10" font-weight="600" text-anchor="middle" fill="%s">%02d</text>'
            % (line_x, y + 25, C.BG if head else C.MUTED, wk)
        )
        out.append(
            '<text x="%d" y="%d" font-size="12.5" font-weight="500" fill="%s">%s – %s</text>'
            % (line_x + 26, y + 18, C.TEXT, fmt_day(start), fmt_day(end))
        )
        label = "%d contribution%s%s" % (total, "" if total == 1 else "s", " · head" if head else "")
        out.append(
            '<text class="m" x="%d" y="%d" font-size="10.5" fill="%s">%s</text>'
            % (line_x + 26, y + 33, C.ACCENT if head else C.MUTED, esc(label))
        )
        out.append(
            '<text class="m" x="%d" y="%d" font-size="10.5" text-anchor="end" fill="%s">%s…%s</text>'
            % (x0 + w - 24, y + 26, accent if head else C.DIM, hx[:6], hx[-4:])
        )
        out.append("</g>")
    fy = y0 + h_ - 20
    out.append(
        '<g class="rise" style="%s">'
        '<circle cx="%d" cy="%d" r="7" fill="%s"/>'
        '<path d="M%d %dl2.2 2.2 4-4.4" stroke="%s" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>'
        '<text class="m" x="%d" y="%d" font-size="10.5" fill="%s">chain verified · %d linked blocks</text></g>'
        % (delay(t0 + 1.3), x0 + 24, fy - 4, C.ACCENT, x0 + 20.5, fy - 4, C.BG, x0 + 38, fy, C.MUTED, len(blocks))
    )
    return "".join(out)


def render_hero(data):
    W, H = 840, 340
    t = T_HERO
    css = []
    body = [frame(W, H, (
        '<radialGradient id="glow" cx="1" cy="0" r="1">'
        '<stop offset="0" stop-color="%s" stop-opacity=".10"/><stop offset=".6" stop-color="%s" stop-opacity="0"/></radialGradient>'
        '<linearGradient id="shine" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".95"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
        '<clipPath id="namec"><text x="36" y="214" font-size="66" font-weight="650" letter-spacing="-2">%s</text></clipPath>'
        % (C.ACCENT, C.ACCENT, esc(C.NAME_LAST))
    ))]
    body.append('<rect x="420" y="1" width="419" height="338" rx="16" fill="url(#glow)"/>')

    # prompt, typed in
    pw = mono_w(C.PROMPT, 13)
    user, _, cmd = C.PROMPT.partition("$")
    body.append(
        '<text class="m" x="36" y="62" font-size="13"><tspan fill="%s">%s$</tspan><tspan fill="%s">%s</tspan></text>'
        % (C.ACCENT, esc(user), C.TEXT, esc(cmd))
    )
    steps = len(C.PROMPT)
    css.append(
        "@keyframes type{from{transform:translateX(0)}to{transform:translateX(%.1fpx)}}"
        ".type{transform:translateX(%.1fpx);animation:type %.2fs steps(%d) both}" % (pw + 4, pw + 4, steps * 0.045, steps)
    )
    body.append('<rect class="type" style="%s" x="34" y="48" width="%.1f" height="20" fill="%s"/>' % (delay(t + 0.2), pw + 6, C.SURFACE))
    body.append('<rect class="blink" x="%.1f" y="51" width="8" height="15" fill="%s"/>' % (36 + pw + 4, C.ACCENT))

    # name
    t1 = t + 0.2 + steps * 0.045
    body.append(
        '<text class="rise" style="%s" x="36" y="142" font-size="66" font-weight="650" letter-spacing="-2" fill="%s">%s</text>'
        % (delay(t1), C.TEXT, esc(C.NAME_FIRST))
    )
    body.append(
        '<text class="rise" style="%s" x="36" y="214" font-size="66" font-weight="650" letter-spacing="-2" fill="%s">%s</text>'
        % (delay(t1 + 0.15), C.ACCENT, esc(C.NAME_LAST))
    )
    css.append(
        "@keyframes sweep{0%{transform:translateX(-140px)}35%,100%{transform:translateX(420px)}}"
        ".sweep{transform:translateX(-140px);animation:sweep 4.5s cubic-bezier(.4,0,.2,1) infinite}"
    )
    body.append(
        '<g clip-path="url(#namec)"><rect class="sweep" style="%s" x="0" y="150" width="110" height="80" fill="url(#shine)" opacity=".85"/></g>'
        % delay(t1 + 1.2)
    )

    # role, cert chip, motto, status
    t2 = t1 + 0.4
    body.append('<text class="rise" style="%s" x="36" y="252" font-size="16" fill="%s">%s</text>' % (delay(t2), "#b5b5b5", esc(C.ROLE)))
    cw = mono_w(C.CERT, 11.5) + 26
    body.append(
        '<g class="rise" style="%s"><rect x="36" y="270" width="%.1f" height="26" rx="13" fill="rgba(200,255,0,.08)" stroke="rgba(200,255,0,.45)"/>'
        '<text class="m" x="%.1f" y="287" font-size="11.5" text-anchor="middle" fill="%s">%s</text></g>'
        % (delay(t2 + 0.12), cw, 36 + cw / 2, C.ACCENT, esc(C.CERT))
    )
    mx = 36 + cw + 16
    css.append(
        "@keyframes lit{0%%,30%%{fill:%s}6%%,22%%{fill:%s}}.lit{animation:lit 3.6s ease-in-out infinite}" % (C.MUTED, C.ACCENT)
    )
    body.append('<g class="rise" style="%s">' % delay(t2 + 0.24))
    for i, word in enumerate(C.MOTTO):
        body.append(
            '<text class="m lit" style="%s" x="%.1f" y="287" font-size="12.5" fill="%s">%s</text>'
            % (delay(t2 + 1 + i * 0.45), mx, C.MUTED, esc(word))
        )
        mx += mono_w(word + " ", 12.5)
    body.append("</g>")
    body.append(
        '<g class="rise" style="%s"><circle class="pulse" cx="41" cy="313" r="4" fill="%s"/>'
        '<text x="54" y="317.5" font-size="13" fill="%s">%s</text></g>'
        % (delay(t2 + 0.36), C.ACCENT, C.MUTED, esc(C.STATUS))
    )

    body.append(ledger(data["days"], 488, 28, t + 0.5))
    return svg(W, H, "".join(body), "%s %s, %s" % (C.NAME_FIRST, C.NAME_LAST, C.ROLE), "".join(css))


# ---------------------------------------------------------------- graph

LEVELS = ["#1a1a1a", "#3a4f00", "#6a8e00", "#9fd100", C.ACCENT]


def render_graph(data):
    W, H = 840, 222
    days = data["days"]
    cols = weeks_of(days)
    mx = max([d["count"] for d in days] + [1])
    body = [frame(W, H)]
    t = T_GRAPH
    body.append(
        '<g class="rise" style="%s"><text x="36" y="52" font-size="34" font-weight="650" letter-spacing="-1" fill="%s">%d</text>'
        '<text x="%d" y="52" font-size="14" fill="%s">contributions in the last year</text></g>'
        % (delay(t), C.ACCENT, data["total"], 36 + len(str(data["total"])) * 20 + 10, C.MUTED)
    )
    # legend
    lx = 804 - 5 * 14 - 34
    leg = ['<g class="fade" style="%s">' % delay(t + 0.2)]
    leg.append('<text class="m" x="%d" y="47" font-size="10.5" text-anchor="end" fill="%s">less</text>' % (lx - 8, C.DIM))
    for i, c in enumerate(LEVELS):
        leg.append('<rect x="%d" y="38" width="11" height="11" rx="2.5" fill="%s"/>' % (lx + i * 14, c))
    leg.append('<text class="m" x="%d" y="47" font-size="10.5" fill="%s">more</text></g>' % (lx + 5 * 14 + 4, C.DIM))
    body.append("".join(leg))

    x0, y0, step = 60, 96, 14
    for r, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        body.append('<text class="m fade" style="%s" x="50" y="%d" font-size="9.5" text-anchor="end" fill="%s">%s</text>' % (delay(t + 0.2), y0 + r * step + 9, C.DIM, name))
    seen = set()
    for ci, col in enumerate(cols):
        first = parse(col[0]["date"])
        if first.day <= 7 and first.month not in seen and ci < len(cols) - 1:
            seen.add(first.month)
            body.append('<text class="m fade" style="%s" x="%d" y="%d" font-size="9.5" fill="%s">%s</text>' % (delay(t + 0.2), x0 + ci * step, y0 - 9, C.DIM, first.strftime("%b")))
        for d in col:
            row = (parse(d["date"]).weekday() + 1) % 7
            lvl = 0 if not d["count"] else min(4, max(1, -(-4 * d["count"] // mx)))
            body.append(
                '<rect class="pop fb" style="%s" x="%d" y="%d" width="11" height="11" rx="2.5" fill="%s"><title>%s: %d</title></rect>'
                % (delay(t + 0.3 + ci * 0.02 + row * 0.01), x0 + ci * step, y0 + row * step, LEVELS[lvl], d["date"], d["count"])
            )
    return svg(W, H, "".join(body), "%d contributions in the last year" % data["total"])


# ---------------------------------------------------------------- months


def render_months(data):
    W, H = 840, 290
    days = data["days"]
    t = T_MONTHS
    longest, current = streaks(days)
    active = sum(1 for d in days if d["count"])
    busiest = max(days, key=lambda d: d["count"])
    months = monthly(days)
    best = max(months, key=lambda m: m[1])

    body = [frame(W, H)]
    stats = [
        ("LONGEST STREAK", "%d day%s" % (longest, "" if longest == 1 else "s")),
        ("ACTIVE DAYS", "%d / %d" % (active, len(days))),
        ("BUSIEST DAY", "%d on %s" % (busiest["count"], fmt_day(parse(busiest["date"])))),
        ("BEST MONTH", "%s %d" % (best[0].strftime("%b"), best[0].year)),
    ]
    colw = 768 / 4
    for i, (k, v) in enumerate(stats):
        x = 36 + i * colw
        body.append(
            '<g class="rise" style="%s"><text class="m" x="%.1f" y="44" font-size="10.5" letter-spacing="1.4" fill="%s">%s</text>'
            '<text x="%.1f" y="72" font-size="22" font-weight="600" letter-spacing="-.5" fill="%s">%s</text></g>'
            % (delay(t + i * 0.1), x, C.MUTED, k, x, C.ACCENT if i == 3 else C.TEXT, esc(v))
        )
        if i:
            body.append('<rect class="fade" style="%s" x="%.1f" y="30" width="1" height="48" fill="%s"/>' % (delay(t), x - 18, C.BORDER))

    base, top = 248, 120
    mx = max(best[1], 1)
    slot = 768 / len(months)
    bw = 34
    for i, (d, n) in enumerate(months):
        cx = 36 + slot * i + slot / 2
        hgt = max(3, (base - top) * n / mx)
        is_best = d == best[0]
        fill = C.ACCENT if is_best else "#2b2b2b"
        tb = t + 0.5 + i * 0.07
        body.append(
            '<rect class="grow fbb" style="%s" x="%.1f" y="%.1f" width="%d" height="%.1f" rx="5" fill="%s"/>'
            % (delay(tb), cx - bw / 2, base - hgt, bw, hgt, fill)
        )
        if n:
            body.append(
                '<text class="%s" style="%s" x="%.1f" y="%.1f" font-size="%s" font-weight="%s" text-anchor="middle" fill="%s">%d</text>'
                % ("pop fb" if is_best else "fade", delay(tb + 0.8 if is_best else tb + 0.5), cx, base - hgt - 8,
                   "15" if is_best else "11", "650" if is_best else "500", C.ACCENT if is_best else C.MUTED, n)
            )
        body.append(
            '<text class="m fade" style="%s" x="%.1f" y="%d" font-size="10" text-anchor="middle" fill="%s">%s</text>'
            % (delay(tb), cx, base + 22, C.TEXT if is_best else C.DIM, d.strftime("%b").upper())
        )
    body.append('<rect class="fade" style="%s" x="36" y="%d" width="768" height="1" fill="%s"/>' % (delay(t + 0.4), base, C.BORDER))
    return svg(W, H, "".join(body), "Monthly contributions. Best month %s with %d." % (best[0].strftime("%B %Y"), best[1]))


# ---------------------------------------------------------------- tiles


def render_tile(tile, idx, data):
    W, H = 280, 214
    t = T_TILES + idx * 0.18
    inv = tile.get("inverse")
    bg = C.ACCENT if inv else C.SURFACE
    fg = C.BG if inv else C.TEXT
    mut = "#3d4d00" if inv else C.MUTED
    acc = C.BG if inv else C.ACCENT
    value = str(data["public_repos"]) if tile["value"] == "@public_repos" else tile["value"]

    defs = (
        '<clipPath id="card"><rect x=".5" y=".5" width="%d" height="%d" rx="16"/></clipPath>'
        '<linearGradient id="sh" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
        '<stop offset=".5" stop-color="#fff" stop-opacity="%s"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
    ) % (W - 1, H - 1, ".35" if inv else ".07")
    css = (
        "@keyframes tsweep{0%{transform:translateX(-160px) skewX(-20deg)}30%,100%{transform:translateX(420px) skewX(-20deg)}}"
        ".tsweep{transform:translateX(-160px);animation:tsweep 5.5s ease-in-out infinite}"
    )
    body = ['<defs>%s</defs>' % defs, '<g class="swing fb" style="%s">' % delay(t)]
    body.append('<rect x=".5" y=".5" width="%d" height="%d" rx="16" fill="%s" stroke="%s"/>' % (W - 1, H - 1, bg, "rgba(0,0,0,.2)" if inv else C.BORDER))
    body.append('<g clip-path="url(#card)">')
    body.append('<circle class="ring fb" style="%s" cx="%d" cy="0" r="150" stroke="%s" stroke-width="1.5"/>' % (delay(t + 1.2), W, acc))
    body.append('<circle class="ring fb" style="%s" cx="%d" cy="0" r="150" stroke="%s" stroke-width="1"/>' % (delay(t + 2.8), W, acc))
    body.append('<rect class="tsweep" style="%s" x="0" y="-20" width="90" height="%d" fill="url(#sh)"/>' % (delay(t + 2 + idx * 0.6), H + 40))
    body.append("</g>")
    body.append('<text class="m" x="22" y="36" font-size="11" letter-spacing="1.6" fill="%s">%s</text>' % (mut, esc(tile["label"])))
    body.append(arrow(W - 34, 26, acc, t + 0.6))

    vy, size = 128, 58
    if value.isdigit() and int(value) > 1 and not STATIC:
        n = int(value)
        nframes = min(n, 18)
        vals = sorted(set(max(1, round(n * (k + 1) / nframes)) for k in range(nframes)))
        dur = 0.05
        start = t + 0.6
        for k, v in enumerate(vals[:-1]):
            body.append(
                '<text class="frame" style="animation-delay:%.3fs;animation-duration:%.3fs" x="22" y="%d" font-size="%d" font-weight="650" letter-spacing="-2" fill="%s">%d</text>'
                % (start + k * dur, dur, vy, size, fg, v)
            )
        final_t = start + (len(vals) - 1) * dur
        # hidden until the count reaches it; resting style (reduced motion) is visible
        css += "@keyframes hide{from,to{opacity:0}}.final{animation:hide linear}"
        body.append(
            '<text class="final" style="animation-duration:%.3fs" x="22" y="%d" font-size="%d" font-weight="650" letter-spacing="-2" fill="%s">%s</text>'
            % (final_t, vy, size, fg, esc(value))
        )
    else:
        body.append(
            '<text class="rise" style="%s" x="22" y="%d" font-size="%d" font-weight="650" letter-spacing="-2" fill="%s">%s</text>'
            % (delay(t + 0.6), vy, size, fg, esc(value))
        )
    body.append('<text class="rise" style="%s" x="22" y="160" font-size="16" font-weight="500" fill="%s">%s</text>' % (delay(t + 0.75), fg, esc(tile["caption"])))
    body.append('<text class="m rise" style="%s" x="22" y="188" font-size="10.5" fill="%s">%s</text>' % (delay(t + 0.85), mut, esc(tile["sub"])))
    body.append("</g>")
    return svg(W, H, "".join(body), "%s %s: %s %s" % (tile["label"], value, tile["caption"], tile["sub"]), css)


# ---------------------------------------------------------------- repos


def wrap(text, size, width, max_lines=3):
    per = int(width / (size * 0.52))
    lines, line = [], ""
    for word in text.split():
        if len(line) + len(word) + 1 > per and line:
            lines.append(line)
            line = word
        else:
            line = (line + " " + word).strip()
    lines.append(line)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1].rstrip(".,") + "…"
    return lines


def ago(iso):
    if not iso:
        return ""
    then = dt.datetime.strptime(iso, "%Y-%m-%dT%H:%M:%SZ").date()
    days = (dt.datetime.now(dt.timezone.utc).date() - then).days
    if days <= 0:
        return "updated today"
    if days < 30:
        return "updated %dd ago" % days
    if days < 365:
        return "updated %dmo ago" % (days // 30)
    return "updated %dy ago" % (days // 365)


def render_repo(repo, idx, data):
    W, H = 420, 196
    t = T_REPOS + idx * 0.15
    meta = data["repos"].get(repo["repo"], {})
    body = ['<g class="rise" style="%s">' % delay(t), frame(W, H)]
    body.append('<rect x="22" y="27" width="7" height="7" rx="1.5" fill="%s" transform="rotate(45 25.5 30.5)"/>' % C.ACCENT)
    body.append('<text class="m" x="38" y="35" font-size="10.5" letter-spacing="1.3" fill="%s">%s</text>' % (C.MUTED, esc(repo["event"].upper())))
    body.append(arrow(W - 34, 24, C.ACCENT, t + 0.5))
    body.append('<text x="22" y="72" font-size="23" font-weight="600" letter-spacing="-.6" fill="%s">%s</text>' % (C.TEXT, esc(repo["title"])))
    for i, line in enumerate(wrap(repo["angle"], 12.5, W - 44)):
        body.append('<text x="22" y="%d" font-size="12.5" fill="#a8a8a8">%s</text>' % (98 + i * 18.5, esc(line)))
    x = 22
    for s in repo["stack"]:
        w = mono_w(s, 10.5) + 16
        body.append(
            '<g class="pop fb" style="%s"><rect x="%.1f" y="160" width="%.1f" height="22" rx="11" fill="#171717" stroke="%s"/>'
            '<text class="m" x="%.1f" y="174.5" font-size="10.5" text-anchor="middle" fill="#cfcfcf">%s</text></g>'
            % (delay(t + 0.4 + (x - 22) / 900), x, w, C.BORDER, x + w / 2, esc(s))
        )
        x += w + 6
    upd = ago(meta.get("pushed_at"))
    if upd:
        body.append('<text class="m" x="%d" y="175" font-size="10.5" text-anchor="end" fill="%s">%s</text>' % (W - 22, C.DIM, upd))
        if meta.get("language"):
            lx = W - 22 - mono_w(upd, 10.5) - 14
            body.append('<circle cx="%.1f" cy="171" r="4" fill="%s"/>' % (lx, meta.get("language_color") or C.MUTED))
    body.append("</g>")
    return svg(W, H, "".join(body), "%s: %s" % (repo["title"], repo["angle"]))


# ---------------------------------------------------------------- main


def main():
    data = load()
    OUT.mkdir(exist_ok=True)
    files = {
        "hero.svg": render_hero(data),
        "graph.svg": render_graph(data),
        "months.svg": render_months(data),
    }
    for i, tile in enumerate(C.TILES):
        files["tile-%s.svg" % tile["key"]] = render_tile(tile, i, data)
    for i, repo in enumerate(C.FEATURED):
        files["repo-%s.svg" % repo["repo"].lower()] = render_repo(repo, i, data)
    for name, content in files.items():
        (OUT / name).write_text(content)
    print("rendered %d cards%s" % (len(files), " (static)" if STATIC else ""))


if __name__ == "__main__":
    main()
