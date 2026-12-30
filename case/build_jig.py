#!/usr/bin/env python3
"""
Build and check the measuring jig for the controller's battery contacts. Same frame as build_case.py.

A sled sits in the empty bay with two feet against the end wall. Sliders A and B touch the AA contacts,
slider C the four small pins. Every scale reads 10.0 when the slider tip is level with the wall:
less means the contact stands out into the bay, more means it is recessed. 0.2 mm per vernier line.
"""
import sys

import numpy as np
import trimesh
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath

import build_case as c
from build_case import contact, ext, m3, poly, rect

OUT = c.HERE / "jig"
WALL = 26.6                 # end wall beside the AA recesses
FRONT, REAR = 21.0, -14.0   # sled; only the feet go further, so contacts can stand out up to 5 mm
TOP, GAP = -7.0, 0.2        # scale plane; running clearance per side
ZERO = -13.0                # x of the main scale's 0
AT_10 = WALL - 10           # slider tip at reading 0
V0 = ZERO - AT_10           # vernier zero, relative to the tip
C_ARM, C_HALF = (-3.55, 0.4), 3.55
TAIL = -34.5
FOOT, C_TOP = 0.2, 2.7      # underside of sliders A and B, upper face of slider C's bar
NOTCH = 4.2                 # room for slider C's riser ends here


def text(s, x, y, size):
    """Engraved text, readable from outside the controller."""
    p = TextPath((0, 0), s, size=size, prop=FontProperties(family="DejaVu Sans", weight="bold"))
    cs = m3.CrossSection([q[:-1] for q in p.to_polygons()], m3.FillRule.EvenOdd)
    b = cs.bounds()
    return cs.translate((x - (b[0] + b[2]) / 2, -(b[1] + b[3]) / 2)).mirror((0, 1)).translate((0, y)).extrude(0.5).translate((0, 0, TOP))


def box(x0, x1, y0, y1, z0, z1):
    return ext(rect(y0, y1, z0, z1), x0, x1)


def side(cs, y0, y1):
    """Extrude an (x, z) profile along y."""
    return cs.extrude(y1 - y0).transform(np.array([[1, 0, 0, 0], [0, 0, 1, y0], [0, 1, 0, 0]], float))


def rail(extra=0.0):
    """Section of sliders A and B: narrow at the scale, wider foot that keeps it in the sled."""
    e = extra
    return poly((-2.4 - e, TOP), (2.4 + e, TOP), (2.4 + e, -2.9 - e), (3.3 + e, -2.0 - e), (3.3 + e, FOOT + e),
                (-3.3 - e, FOOT + e), (-3.3 - e, -2.0 - e), (-2.4 - e, -2.9 - e))


def sled(shell):
    # Anything the shell occupies, swept towards the bay floor, so the sled always lifts straight out
    near = shell.grown(0.18)
    s = m3.CrossSection()
    for x in np.arange(REAR - 0.5, FRONT + 0.6, 0.2):
        s += c.section(near, x)
    s = s.simplify(0.02)
    outline = rect(-15.4, 14.2, TOP, 7.95) - m3.CrossSection.batch_boolean([s.translate((0, d)) for d in np.arange(0, 18, 0.15)], m3.OpType.Add)
    outline = max(c.clean(outline, 0.4).decompose(), key=lambda q: q.area())
    body = ext(outline, REAR, FRONT)

    feet = ext(outline ^ (rect(-20, -11.1, TOP, 9) + rect(11.1, 20, TOP, 9)), FRONT - 0.1, WALL - 0.4) - near
    for sy in (-1, 1):
        y0, y1 = sorted((sy * 11.1, sy * 12.7))
        feet += box(WALL - 1.5, WALL, y0, y1, -5.6, -3.2)
    body += feet

    for sy in (-1, 1):
        body -= ext(rail(GAP).translate((sy * contact.AA_Y, 0)) + rect(-2.6, 2.6, TOP - 1, TOP + 0.1).translate((sy * contact.AA_Y, 0)), REAR - 1, WALL + 1)
    a0, a1 = C_ARM[0] - GAP, C_ARM[1] + GAP
    body -= box(REAR - 1, FRONT + 1, a0, a1, TOP - 1, -3.4)        # arm of slider C
    body -= box(REAR - 1, NOTCH, a0, a1, TOP - 1, 9)                 # its riser
    body -= box(REAR - 1, WALL + 1, -C_HALF - GAP, C_HALF + GAP, C_TOP - GAP, 9)
    # No thin wall between B and C at the rear; the middle grows out at 45 degrees, so it prints without support
    b0 = -contact.AA_Y + 2.4 + GAP - 0.02
    body -= box(REAR - 1, NOTCH, b0, a0 + 0.1, TOP - 1, FOOT + GAP)
    slope = poly((NOTCH - 0.01, a1), (NOTCH - 0.01, b0), (NOTCH + a1 - b0, b0))
    body -= slope.extrude(FOOT + GAP - TOP + 1).translate((0, 0, TOP - 1))

    # Main scales: 2 mm per line, numbered every 10
    for edge, way, size in ((contact.AA_Y + 2.6, 1, 2.2), (-contact.AA_Y - 2.6, -1, 2.2), (a1, 1, 2.0)):
        for r in range(0, 33, 2):
            y0, y1 = sorted((edge - way * 0.05, edge + way * (2.1 if r % 10 == 0 else 1.4)))
            body -= box(ZERO + r - 0.4, ZERO + r + 0.4, y0, y1, TOP - 0.1, TOP + 0.5)  # edges on whole 0.2 mm layers
        for r in (0, 10, 20, 30):
            body -= text(str(r), ZERO + r + (0.4 if r == 0 else 0), edge + way * 3.2, size)
    body -= text("A", 23.6, 12.6, 2.4) + text("B", 23.6, -12.8, 2.4) + text("C", 19.4 + 0.2, 2.8, 2.4)
    return max(body.decompose(), key=lambda q: q.volume())


def slider():
    """Slider A; B is its mirror image. Origin: tip at x = 0, centred on y."""
    m = ext(rail(), TAIL, 0)
    m -= box(-3.5, 1, 2.0, 9, -20, 9) + box(-3.5, 1, -9, -2.0, -20, 9) + box(-3.5, 1, -9, 9, -20, -4.4)  # tip fits inside the AA recess
    m += box(TAIL, TAIL + 3.2, -2.4, 2.4, TOP - 3, TOP + 0.1)            # thumb tab
    m -= box(-24.0, -9.0, 0.7, 1.4, -20, 9) + box(-24.6, -24.0, 0.7, 9, -20, 9) + box(-24.6, -9.0, 2.4, 9, -20, 9)
    m += m3.CrossSection([[(-24.0, 2.3), (-21.0, 2.3), (-22.0, 2.95), (-23.0, 2.95)]]).extrude(FOOT - TOP).translate((0, 0, TOP))  # friction spring
    for k in range(11):
        x = V0 + 1.8 * k
        m -= box(x - 0.3, x + 0.3, -9, 9, TOP - 0.1, TOP + 0.5)
    return m


def named(m, letter):
    return m - text(letter, TAIL + 1.6, 0, 2.4).translate((0, 0, -3))


def slider_c(putty):
    """Lower bar reaches the pins, upper arm carries the vernier. Prints on its side."""
    p = rect(-26.85, 0, C_TOP, 7.3) + rect(-30.35, -26.85, TOP, 7.3)
    arm = rect(-30.35, -11.0, TOP, -3.6) + rect(TAIL, -30.35, TOP, -4.5) + rect(TAIL, TAIL + 3.2, TOP - 3, TOP + 0.1)
    arm -= rect(-24.0, -11.9, -5.2, -4.6) + rect(-12.5, -10.9, -5.2, -3)
    arm += poly((-15.5, -3.7), (-12.5, -3.7), (-13.5, -3.05), (-14.5, -3.05))  # friction spring
    if putty:
        p -= rect(-1.2, 1, 2, 6.5) + rect(-2.4, -1.1, 4.0, 5.4)  # open towards the scale side, pocket grips the putty
    else:
        p -= rect(-8.0, 1, 2, 3.0)
    m = side(p, -C_HALF, C_HALF)
    m -= box(-30.4, -26.85, C_ARM[1], 9, -20, 9)
    m += side(arm, *C_ARM)
    for k in range(11):
        x = V0 + 1.8 * k
        m -= side(poly((x - 0.4, TOP - 0.01), (x + 0.4, TOP - 0.01), (x, TOP + 0.55)), -9, 9)
    if putty:  # ruler on the rim: 1 mm per notch, wide notch in the middle of the bay
        for k in range(-3, 4):
            w = 0.45 if k == 0 else 0.2
            m -= box(-0.5, 1, k - w, k + w, 6.4, 8)
    return m


def placed(m, y, reading):
    return m.translate((AT_10 + reading, y, 0))


PRINT = {"sled": (0, -90, 0), "slider_a": (180, 0, 0), "slider_b": (180, 0, 0), "slider_c_flat": (90, 0, 0), "slider_c_putty": (90, 0, 0)}


def main():
    shell = c.Shell()
    parts = {"sled": sled(shell), "slider_a": named(slider(), "A"), "slider_b": named(slider().mirror((0, 1, 0)), "B"), "slider_c_flat": slider_c(False), "slider_c_putty": slider_c(True)}
    bad = []

    def check(name, ok, detail):
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")
        if not ok:
            bad.append(name)

    def points(m, n=40000):
        g = m.to_mesh()
        return trimesh.sample.sample_surface(trimesh.Trimesh(g.vert_properties[:, :3], g.tri_verts, process=False), n, seed=0)[0]

    for n, m in parts.items():
        check(f"{n} is one closed solid", m.status() == m3.Error.NoError and len(m.decompose()) == 1, f"{m.volume() / 1000:.2f} cm3")

    body, sa, sb, flat, putty = parts.values()
    for r in (0, 5, 10, 14):
        a, b, f, p = placed(sa, contact.AA_Y, r), placed(sb, -contact.AA_Y, r), placed(flat, 0, r), placed(putty, 0, r)
        v = [(m ^ body).volume() for m in (a, b, f, p)]
        cross = max((a ^ b).volume(), (a ^ f).volume(), (b ^ f).volume())
        check(f"Sliders run at {r}", max(v) < 6 and cross < 0.01, ", ".join(f"{x:.2f}" for x in v) + " mm3 at the friction springs")
        # The springs alone may overlap the sled
        soft = [((m - box(AT_10 + r + x - 1.7, AT_10 + r + x + 1.7, -20, 20, -20, 20)) ^ body).volume() for m, x in ((a, -22.5), (f, -14.0))]
        check(f"Nothing else rubs at {r}", max(soft) < 0.01, ", ".join(f"{x:.3f}" for x in soft) + " mm3")
        lift = [(m.translate((0, 0, -0.8)) ^ body).volume() for m in (a, b, f)]
        check(f"Sliders cannot fall out at {r}", min(lift) > 1, ", ".join(f"{x:.1f}" for x in lift) + " mm3 blocks lifting")

    for n, m in (("A", sa), ("B", sb), ("C", flat)):
        cut = [(m ^ box(V0 + 1.8 * k - 0.2, V0 + 1.8 * k + 0.2, -0.4, 0.4, TOP, TOP + 0.2)).volume() < 0.05 for k in range(11)]
        check(f"Vernier {n} has all 11 lines", all(cut), f"{sum(cut)} cut")

    webs = [len(c.section(body, x).offset(-0.95, m3.JoinType.Miter).decompose()) for x in np.arange(10, 20.6, 0.5)]
    check("Sled halves are joined by at least 1.9 mm of plastic", max(webs) == 1, f"{max(webs)} piece after shrinking by 0.95 mm")

    p = points(body, 80000)
    foot = p[:, 0] > WALL - 0.3
    check("Sled clears the bay", shell.distance(p[~foot]).min() > 0.02, f"{shell.distance(p[~foot]).min():.2f} mm")
    d = shell.distance(p[p[:, 0] > WALL - 0.01])
    check("Feet meet the end wall", -0.1 < d.min() and d.max() < 0.35, f"{d.min():.2f} to {d.max():.2f} mm from the scan")
    back = p - (0.4, 0, 0)
    worst = min(float(shell.distance(back - (0, 0, z)).min()) for z in np.arange(0, 12, 0.5))
    check("Sled lifts straight out", worst > 0, f"{worst:.2f} mm")
    for n, m, y, r in (("A", sa, contact.AA_Y, 10.5), ("B", sb, -contact.AA_Y, 10.5), ("C flat", flat, 0, 14), ("C putty", putty, 0, 12)):
        q = points(placed(m, y, r))
        g = float(shell.distance(q[q[:, 0] > 20]).min())
        check(f"Slider {n} reaches {r} without touching plastic", g > 0.02, f"{g:.2f} mm")

    OUT.mkdir(exist_ok=True)
    (OUT / "assembly").mkdir(exist_ok=True)
    plate, at = [], {"sled": [(0, 0)], "slider_a": [(0, 19)], "slider_b": [(0, 31)], "slider_c_flat": [(0, -23)], "slider_c_putty": [(0, -43)]}
    for n, m in parts.items():
        q = m.rotate(PRINT[n])
        b = q.bounding_box()
        q = q.translate((-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]))
        c.save(q, OUT / f"{n}.stl")
        plate += [q.translate((*xy, 0)) for xy in at[n]]
    joined = m3.Manifold.batch_boolean(plate, m3.OpType.Add)
    check("Print plate holds 5 separate parts", len(joined.decompose()) == 5, f"{len(joined.decompose())} parts")
    c.save(joined, OUT / "print_plate.stl")
    for n, m in {"sled": body, "a": placed(sa, contact.AA_Y, 9.4), "b": placed(sb, -contact.AA_Y, 9.4), "c": placed(flat, 0, 11.6),
                 "putty": placed(putty, 0, 11.6)}.items():
        c.save(m, OUT / "assembly" / f"{n}.stl")
    print(f"Flat contact pads touch at readings up to {10 + c.CARRIER_X - WALL:.1f}")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
