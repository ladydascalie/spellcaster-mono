"""Redraw r's arm as the sweep the reference uses, not Fira's stub.

Fira's r ends its arm with a block that hangs below it: the arm's outer edge
drops to 0.66 xh and a second contour punches the notch beside it. It reads as
a straight stub, and at editor sizes it looks like a piece of the stroke fell
off. The reference's arm is one stroke that swells as it leaves the stem and is cut
off by a vertical face.

Measured in x-height units, the reference Light / Regular / Bold:

    arm top           1.051 / 1.055 / 1.058   every weight overshoots x-height
    end face height   0.146 / 0.180 / 0.256   = 1.10 x the stem width
    face bottom       0.905 / 0.875 / 0.802
    underside at stem 0.711 / 0.704 / 0.665   = 0.82 x the top serif's underside
    arm top at stem   0.798 / 0.811 / 0.811   = underside + 0.60 x stem
    arm end           1.053 / 1.053 / 1.036   0.48 beyond the stem

The underside leaves the stem low and rises to the terminal, so the arm is thin
where it joins and thick where it stops. The top edge runs almost flat above
x-height and the face joins the two. Every constant below came from that shape,
hung on our own stem and serifs, which already match the reference within 0.02.

Face height scales with the master's stem width, the way 07_k scales its
junction: a face fixed in absolute units leaves the bold arm with a hairline
terminal. Arm end x and both serifs keep whatever 02_width and 06_squeeze gave
them, so the glyph's ink width does not move.

Fira draws the arm across two contours; the redraw is one, so the notch subpath
goes away.
"""

from ufoLib2.objects import Contour, Point

ARM_TOP = 1.055        # arm top, x-height units
FACE = 1.10            # terminal face height, x stem width
UNDER = 0.82           # underside at the stem, x the top serif's underside
SHOULDER = 0.60        # arm top at the stem, x stem width above the underside
SHOULDER_DX = 0.008    # arm top starts this far inside the stem's right edge
SPAN_UNDER = 0.21      # underside curve: first control, x arm span
SPAN_FACE = 0.28       # underside curve: second control, x arm span
SPAN_FLAT = 0.72       # top curve: first control, x arm span
SPAN_BEND = 0.15       # top curve: second control, x arm span
UNDER_MID = 0.48       # underside control height, fraction up to the face
TOP_MID = 0.45         # top control height, fraction up to the arm top


def outline(glyph) -> Contour:
    """The outer contour: the one with the most points."""
    return max(glyph.contours, key=lambda c: len(c.points))


def measure(contour) -> dict:
    """Serif, stem and arm-end positions of the glyph as drawn today."""
    pts = [(p.x, p.y) for p in contour.points]
    x_left = min(x for x, _ in pts)
    ys = sorted(y for x, y in pts if x == x_left)
    if len(ys) != 4:
        raise ValueError(f"r: expected 4 points on the left edge, got {len(ys)}")
    m = {
        "x_left": x_left,
        "x_serif": max(x for x, y in pts if y == 0),
        "x_arm": max(x for x, _ in pts),
        "y_serif": ys[1],
        "y_under": ys[2],
        "y_over": ys[3],
        "stem_left": max(x for x, y in pts if y == ys[2]),
    }
    # the foot serif's shelf carries the stem's right edge
    shelf = [x for x, y in pts if y == m["y_serif"] and m["stem_left"] < x < m["x_serif"]]
    if len(shelf) != 1:
        raise ValueError(f"r: expected 1 stem edge on the serif shelf, got {len(shelf)}")
    m["stem_right"] = shelf[0]
    # Fira's arm ends at x-height as well, so the serif corner is the one inside it
    over = [x for x, y in pts if y == m["y_over"] and x < m["stem_right"]]
    if not over:
        raise ValueError("r: no top serif corner above the stem")
    m["x_top_serif"] = max(over)
    return m


def sweep(m, xh) -> Contour:
    stem = m["stem_right"] - m["stem_left"]
    right = m["stem_right"]
    span = m["x_arm"] - right
    y_top = ARM_TOP * xh
    y_face = y_top - FACE * stem
    y_joint = UNDER * m["y_under"]
    y_shoulder = y_joint + SHOULDER * stem
    x_shoulder = right - SHOULDER_DX * stem

    raw = [
        (m["x_left"], 0, "line"),
        (m["x_serif"], 0, "line"),
        (m["x_serif"], m["y_serif"], "line"),
        (right, m["y_serif"], "line"),
        (right, y_joint, "line"),
        (right + SPAN_UNDER * span, y_joint + UNDER_MID * (y_face - y_joint), None),
        (m["x_arm"] - SPAN_FACE * span, y_face, None),
        (m["x_arm"], y_face, "curve"),
        (m["x_arm"], y_top, "line"),
        (right + SPAN_FLAT * span, y_top, None),
        (right + SPAN_BEND * span, y_shoulder + TOP_MID * (y_top - y_shoulder), None),
        (x_shoulder, y_shoulder, "curve"),
        (m["x_top_serif"], m["y_over"], "line"),
        (m["x_left"], m["y_over"], "line"),
        (m["x_left"], m["y_under"], "line"),
        (m["stem_left"], m["y_under"], "line"),
        (m["stem_left"], m["y_serif"], "line"),
        (m["x_left"], m["y_serif"], "line"),
    ]
    contour = Contour()
    contour.points = [Point(round(x), round(y), type=t) for x, y, t in raw]
    return contour


def apply(fonts, designspace) -> None:
    for font in fonts:
        if "r" not in font:
            continue
        glyph = font["r"]
        xh = font.info.xHeight
        m = measure(outline(glyph))
        glyph.contours = [sweep(m, xh)]
        stem = m["stem_right"] - m["stem_left"]
        print(f"  {font.info.styleName}: r arm -> sweep to x {m['x_arm']/xh:.3f}, "
              f"top {ARM_TOP:.3f}, face {FACE * stem / xh:.3f}")
