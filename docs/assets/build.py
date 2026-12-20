"""Draws the README graphics: python3 -I docs/assets/build.py

Writes <name>-<wide|narrow>-<light|dark>.svg next to this file. Change a number here, rebuild, and update the matching
alt text in README.md. Python standard library only.
"""
import os
from html import escape

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"
THEMES = {
    "light": dict(ink="#1f2328", soft="#59636e", line="#d1d9e0", card="#f6f8fa", ok="#1a7f37", bad="#cf222e", tick="#ffffff"),
    "dark": dict(ink="#f0f6fc", soft="#9198a1", line="#3d444d", card="#151b23", ok="#3fb950", bad="#f85149", tick="#0d1117"),
}

RESULTS = [
    ("67+", "issues found and fixed", "27+ major, none left open"),
    ("30 / 30", "planted bugs caught", "2 early misses became tests"),
    ("0", "crashes", "in 90 min of random tapping"),
    ("~42 min", "of human sign-off", "per app, 20 checks"),
]
STEPS = [
    ("Brief", ["Your specs become", "requirements you confirm"]),
    ("Test", ["Suite, sanitizers, new tests,", "UI runs, six reviewers"]),
    ("Fix", ["A failing test first,", "then the fix"]),
    ("Prove", ["Ten bugs are planted;", "nine must be caught"]),
    ("Release", ["A ready commit and a", "short human checklist"]),
]


def text(x, y, s, size, fill, weight=400, anchor="start", extra=""):
    return '<text x="%g" y="%g" font-size="%g" font-weight="%d" fill="%s" text-anchor="%s"%s>%s</text>' % (
        x, y, size, weight, fill, anchor, extra, escape(s))


def diamond(cx, cy, r, fill, mark, kind="tick", cls=""):
    """Xcode's test diamond: a rounded square on its corner, with a tick or a cross."""
    s = r * 1.3
    d = ("M%g %gl%g %gl%g %g" % (cx - .36 * r, cy + .02 * r, .26 * r, .28 * r, .48 * r, -.56 * r) if kind == "tick" else
         "M%g %gl%g %gm0 %gl%g %g" % (cx - .28 * r, cy - .28 * r, .56 * r, .56 * r, -.56 * r, -.56 * r, .56 * r))
    return ('<g%s><rect x="%g" y="%g" width="%g" height="%g" rx="%g" fill="%s" transform="rotate(45 %g %g)"/>'
            '<path d="%s" fill="none" stroke="%s" stroke-width="%g" stroke-linecap="round" stroke-linejoin="round"/></g>') % (
        ' class="%s"' % cls if cls else "", cx - s / 2, cy - s / 2, s, s, r * .24, fill, cx, cy, d, mark, r * .17)


def svg(w, h, title, body, style=""):
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" role="img" '
            'font-family="%s"><title>%s</title>%s%s</svg>\n') % (
        w, h, w, h, FONT, escape(title), "<style>%s</style>" % style if style else "", "".join(body))


# A few red diamonds turn green one after another, once. Without motion the picture is simply all green.
STYLE = ("@keyframes fix{0%,60%{opacity:1}100%{opacity:0}}.r{opacity:0}"
         "@media (prefers-reduced-motion:no-preference){.r{animation:fix 1.1s ease-out both}"
         + "".join(".r%d{animation-delay:%.2fs}" % (i, .5 + i * .38) for i in range(7)) + "}")


def grid(c, x0, y0, cols, rows, gap, r, reds):
    out = []
    for row in range(rows):
        for col in range(cols):
            x, y = x0 + col * gap, y0 + row * gap
            out.append(diamond(x, y, r, c["ok"], c["tick"]))
            if (col, row) in reds:
                out.append(diamond(x, y, r * 1.04, c["bad"], c["tick"], "cross", "r r%d" % reds.index((col, row))))
    return out


def hero(c, narrow):
    if narrow:
        b = [text(200, 66, "QA-Proof", 58, c["ink"], 700, "middle", ' letter-spacing="-1.5"'),
             text(200, 106, "Code freeze in.", 23, c["soft"], 400, "middle"),
             text(200, 136, "Release-ready iOS app out.", 23, c["soft"], 400, "middle")]
        b += grid(c, 40, 186, 9, 3, 40, 16, [(1, 0), (4, 1), (7, 0), (2, 2), (6, 2)])
        return svg(400, 296, "QA-Proof", b, STYLE)
    b = [text(40, 138, "QA-Proof", 84, c["ink"], 700, extra=' letter-spacing="-2.5"'),
         text(44, 190, "Code freeze in.", 29, c["soft"]),
         text(44, 228, "Release-ready iOS app out.", 29, c["soft"])]
    b += grid(c, 500, 44, 8, 5, 49, 20, [(1, 0), (4, 1), (6, 3), (2, 2), (0, 4), (7, 0), (4, 4)])
    return svg(880, 284, "QA-Proof", b, STYLE)


def results(c, narrow):
    b = []
    cols, w, cw, ch = (2, 400, 194, 158) if narrow else (4, 880, 211, 168)
    gap = (w - cols * cw) / (cols - 1)
    for i, (n, a, s) in enumerate(RESULTS):
        x, y = (i % cols) * (cw + gap), (i // cols) * (ch + gap)
        b.append('<rect x="%g" y="%g" width="%g" height="%g" rx="10" fill="%s" stroke="%s"/>' % (
            x + .5, y + .5, cw - 1, ch - 1, c["card"], c["line"]))
        tx = x + (14 if narrow else 18)
        b.append(text(tx, y + (62 if narrow else 70), n, 38 if narrow else 44, c["ok"], 700, extra=' letter-spacing="-1"'))
        b.append(text(tx, y + (100 if narrow else 108), a, 15.5 if narrow else 17, c["ink"], 600))
        b.append(text(tx, y + (126 if narrow else 134), s, 12.5 if narrow else 13.5, c["soft"]))
    h = ch if cols == 4 else 2 * ch + gap
    return svg(w, round(h), "Results on two shipping iOS apps", b)


def pipeline(c, narrow):
    b = []
    if narrow:
        b.append('<path d="M34 40V%d" stroke="%s" stroke-width="2"/>' % (40 + 4 * 92, c["line"]))
        for i, (t, lines) in enumerate(STEPS):
            y = 40 + i * 92
            b.append(diamond(34, y, 22, c["ok"], c["tick"]))
            b.append(text(76, y - 4, t, 22, c["ink"], 700))
            b.append(text(76, y + 20, lines[0], 16, c["soft"]))
            b.append(text(76, y + 41, lines[1], 16, c["soft"]))
        return svg(400, 466, "How a run goes", b)
    b.append('<path d="M88 40H792" stroke="%s" stroke-width="2"/>' % c["line"])
    for i, (t, lines) in enumerate(STEPS):
        x = 88 + i * 176
        b.append(diamond(x, 40, 24, c["ok"], c["tick"]))
        b.append(text(x, 100, t, 22, c["ink"], 700, "middle"))
        b.append(text(x, 127, lines[0], 13, c["soft"], 400, "middle"))
        b.append(text(x, 146, lines[1], 13, c["soft"], 400, "middle"))
    return svg(880, 164, "How a run goes", b)


if __name__ == "__main__":
    for name, draw in (("hero", hero), ("results", results), ("pipeline", pipeline)):
        for theme, colours in THEMES.items():
            for shape in ("wide", "narrow"):
                with open(os.path.join(HERE, "%s-%s-%s.svg" % (name, shape, theme)), "w", encoding="utf-8") as f:
                    f.write(draw(colours, shape == "narrow"))
