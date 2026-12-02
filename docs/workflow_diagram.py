#!/usr/bin/env python3
"""Draws docs/workflow.svg, the flow diagram in docs/workflow.md.

Run `python3 docs/workflow_diagram.py` from anywhere. No dependencies.
Edit NODES, SIDE, and the edge lists below; positions are computed from their order.
"""
from html import escape
from pathlib import Path

OUT = Path(__file__).with_name("workflow.svg")

WIDTH = 1040
CX = 450            # centre line of the main column
BOX_W = 360
GATE_W = 244
GAP = 38            # vertical space between nodes
OUTER_L = 78        # x of the long "new feature" loop on the left
INNER_L = 198       # x of the "single session" bypass on the left
INNER_R = 688       # x of the short "fix what broke" loop on the right
SIDE_CX = 868       # centre of the side box (and x of the outer right loop)
SIDE_W = 248

# kind -> (fill, stroke)
STYLE = {
    "kit":   ("#fff4d6", "#b7791f"),
    "plan":  ("#eef2ff", "#4f5bd5"),
    "build": ("#e3f4ff", "#2b6cb0"),
    "ship":  ("#e6f6ea", "#2f855a"),
    "gate":  ("#ffffff", "#555555"),
    "end":   ("#f1f1f1", "#555555"),
}
LEGEND = [
    ("kit", "Workspace (labkit)"),
    ("plan", "Decide and plan"),
    ("build", "Build and review"),
    ("ship", "Ship and sharpen"),
    ("gate", "Check / branch"),
]

# id, kind, height, title, lines.  `code` in a line is set in monospace.
NODES = [
    ("start",  "end",   44,  None, ["A project or feature to build"]),
    ("setup",  "kit",   74,  "1. Set up the workspace", ["`labkit init` (new) or `labkit adopt` (existing)"]),
    ("fog",    "gate",  112, None, ["Clear enough for", "one interview?"]),
    ("decide", "plan",  74,  "2. Decide", ["`/grill-with-docs` fills `CONTEXT.md` and `docs/adr/`"]),
    ("sized",  "gate",  108, None, ["Multi-session", "build?"]),
    ("spec",   "plan",  86,  "3. Spec and tickets", ["`/to-spec` then `/to-tickets`", "in `.scratch/<feature>/`"]),
    ("build",  "build", 86,  "4. Build test-first", ["`/implement` (or `/implement-spec`)", "drives `/tdd`"]),
    ("review", "build", 74,  "5. Review", ["`/code-review` checks Standards and Spec"]),
    ("check",  "gate",  118, None, ["Tests, review and", "`labkit doctor`", "pass?"]),
    ("ship",   "ship",  86,  "6. Ship and sharpen", ["commit (or `/pr`), then `/retro`", "to improve `AGENTS.md` or checks"]),
    ("more",   "gate",  108, None, ["More work", "in flight?"]),
    ("done",   "end",   46,  None, ["Close with `/session-end`; `.scratch/sessions/` holds the state"]),
]
SIDE = ("wayfind", "plan", 92, "Chart the fog", ["`/wayfinder` resolves decision", "tickets in `.scratch/<effort>/`"])

# Straight arrows down the main column: (from, to, label)
DOWN = [
    ("start", "setup", ""),
    ("setup", "fog", ""),
    ("fog", "decide", "yes"),
    ("decide", "sized", ""),
    ("sized", "spec", "yes"),
    ("spec", "build", ""),
    ("build", "review", ""),
    ("review", "check", ""),
    ("check", "ship", "yes"),
    ("ship", "more", ""),
    ("more", "done", "no"),
]

FONT = "Inter, 'Segoe UI', 'Helvetica Neue', Arial, sans-serif"
MONO = "'DejaVu Sans Mono', Menlo, Consolas, monospace"
INK = "#1a1a2e"
LINE = "#444b5a"


def rich(text: str) -> str:
    """Turn `code` spans into monospace tspans."""
    out = []
    for i, part in enumerate(text.split("`")):
        if not part:
            continue
        if i % 2:
            out.append(f'<tspan font-family="{MONO}" font-size="12">{escape(part)}</tspan>')
        else:
            out.append(escape(part))
    return "".join(out)


def text_block(cx: float, cy: float, title: str | None, lines: list[str]) -> str:
    rows = ([("title", title)] if title else []) + [("line", ln) for ln in lines]
    step = 19
    y = cy - step * (len(rows) - 1) / 2 + 4.5
    out = []
    for kind, row in rows:
        weight = ' font-weight="700" font-size="14.5"' if kind == "title" else ""
        out.append(f'<text x="{cx}" y="{y:.1f}" text-anchor="middle"{weight}>{rich(row)}</text>')
        y += step
    return "\n".join(out)


def shape(kind: str, cx: float, cy: float, w: float, h: float) -> str:
    fill, stroke = STYLE[kind]
    common = f'fill="{fill}" stroke="{stroke}" stroke-width="1.6"'
    if kind == "gate":
        pts = f"{cx},{cy - h / 2} {cx + w / 2},{cy} {cx},{cy + h / 2} {cx - w / 2},{cy}"
        return f'<polygon points="{pts}" {common}/>'
    radius = h / 2 if kind == "end" else 9
    return f'<rect x="{cx - w / 2}" y="{cy - h / 2}" width="{w}" height="{h}" rx="{radius}" {common}/>'


def arrow(points: list[tuple[float, float]]) -> str:
    d = "M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    return f'<path d="{d}" fill="none" stroke="{LINE}" stroke-width="1.6" marker-end="url(#tip)"/>'


def label(x: float, y: float, text: str, anchor: str = "start", rotate: bool = False) -> str:
    turn = f' transform="rotate(-90 {x:.1f} {y:.1f})"' if rotate else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-size="12.5" font-style="italic" '
            f'fill="{LINE}" stroke="#ffffff" stroke-width="4" paint-order="stroke"{turn}>{rich(text)}</text>')


def main() -> None:
    # Lay the main column out top to bottom.
    pos, y = {}, 30
    for nid, kind, h, _title, _lines in NODES:
        w = GATE_W if kind == "gate" else BOX_W
        if nid == "done":
            w = 450
        pos[nid] = (CX, y + h / 2, w, h)
        y += h + GAP
    height = y - GAP + 30

    sid, skind, sh, stitle, slines = SIDE
    side_cy = (pos["decide"][1] + pos["sized"][1]) / 2
    pos[sid] = (SIDE_CX, side_cy, SIDE_W, sh)

    def top(n): cx, cy, w, h = pos[n]; return cx, cy - h / 2
    def bottom(n): cx, cy, w, h = pos[n]; return cx, cy + h / 2
    def left(n): cx, cy, w, h = pos[n]; return cx - w / 2, cy
    def right(n): cx, cy, w, h = pos[n]; return cx + w / 2, cy

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height:.0f}" '
        f'width="{WIDTH}" height="{height:.0f}" font-family="{FONT}" font-size="13" fill="{INK}">',
        '<title>Workflow for working in a labkit project</title>',
        '<defs><marker id="tip" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
        f'orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="{LINE}"/></marker></defs>',
        f'<rect width="{WIDTH}" height="{height:.0f}" fill="#ffffff"/>',
    ]

    # Straight arrows down the main column.
    for a, b, text in DOWN:
        (x, y1), (_, y2) = bottom(a), top(b)
        parts.append(arrow([(x, y1), (x, y2)]))
        if text:
            parts.append(label(x + 9, (y1 + y2) / 2 + 4, text))

    # Side branch on the right: too big or foggy -> /wayfinder -> 3. Spec and tickets.
    (fx, fy), (wx, wy_top) = right("fog"), top(sid)
    parts.append(arrow([(fx, fy), (wx, fy), (wx, wy_top)]))
    parts.append(label((fx + wx) / 2, fy - 8, "no: too big for one session", anchor="middle"))
    (wx, wy_bot), (sx, sy) = bottom(sid), right("spec")
    parts.append(arrow([(wx, wy_bot), (wx, sy), (sx, sy)]))
    parts.append(label((sx + wx) / 2, sy - 8, "map clear", anchor="middle"))

    # Inner left bypass: single-session change skips spec/tickets straight to build.
    (zx, zy), (bx_l, by_l) = left("sized"), left("build")
    parts.append(arrow([(zx, zy), (INNER_L, zy), (INNER_L, by_l), (bx_l, by_l)]))
    parts.append(label((INNER_L + zx) / 2, zy - 8, "no: one session", anchor="middle"))

    # Inner right loop: review/tests failed -> back to 4. Build test-first.
    (cx_r, cy_r), (bx_r, by_r) = right("check"), right("build")
    by_fix = by_r + 16
    parts.append(arrow([(cx_r, cy_r), (INNER_R, cy_r), (INNER_R, by_fix), (bx_r, by_fix)]))
    parts.append(label(INNER_R + 9, (cy_r + by_fix) / 2 + 4, "no: fix what broke"))

    # Outer right loop: next unblocked ticket -> back to 4. Build test-first in a fresh session.
    (mx_r, my_r) = right("more")
    by_next = by_r - 16
    parts.append(arrow([(mx_r, my_r), (SIDE_CX, my_r), (SIDE_CX, by_next), (bx_r, by_next)]))
    parts.append(label((mx_r + SIDE_CX) / 2, my_r - 8, "next ticket", anchor="middle"))
    parts.append(label(SIDE_CX + 14, (my_r + by_next) / 2,
                       "start each ticket in a fresh session",
                       anchor="middle", rotate=True))

    # Outer left loop: new feature or scope -> back to 2. Decide.
    (mx_l, my_l), (dx_l, dy_l) = left("more"), left("decide")
    parts.append(arrow([(mx_l, my_l), (OUTER_L, my_l), (OUTER_L, dy_l), (dx_l, dy_l)]))
    parts.append(label((OUTER_L + mx_l) / 2, my_l - 8, "new feature", anchor="middle"))
    parts.append(label(OUTER_L - 12, (my_l + dy_l) / 2,
                       "back to step 2: new behaviour starts with a new decision",
                       anchor="middle", rotate=True))

    # Shapes and text sit on top of arrow ends.
    for nid, kind, h, title, lines in NODES + [SIDE]:
        cx, cy, w, h = pos[nid]
        parts.append(shape(kind, cx, cy, w, h))
        parts.append(text_block(cx, cy, title, lines))

    # Legend, top right.
    lx, ly = SIDE_CX - SIDE_W / 2 + 16, 34
    parts.append(f'<rect x="{lx - 16:.1f}" y="{ly - 18}" width="{SIDE_W}" height="{len(LEGEND) * 24 + 18}" rx="8" '
                 'fill="#fafafa" stroke="#d0d0d0"/>')
    for i, (kind, text) in enumerate(LEGEND):
        fill, stroke = STYLE[kind]
        yy = ly + i * 24
        if kind == "gate":
            parts.append(f'<polygon points="{lx + 9:.1f},{yy - 9} {lx + 20:.1f},{yy} '
                         f'{lx + 9:.1f},{yy + 9} {lx - 2:.1f},{yy}" '
                         f'fill="{fill}" stroke="{stroke}" stroke-width="1.4"/>')
        else:
            parts.append(f'<rect x="{lx:.1f}" y="{yy - 8}" width="18" height="16" rx="3" fill="{fill}" '
                         f'stroke="{stroke}" stroke-width="1.4"/>')
        parts.append(f'<text x="{lx + 30:.1f}" y="{yy + 4.5}">{escape(text)}</text>')

    parts.append("</svg>")
    OUT.write_text("\n".join(parts) + "\n")
    print(f"wrote {OUT} ({WIDTH}x{height:.0f})")


if __name__ == "__main__":
    main()
