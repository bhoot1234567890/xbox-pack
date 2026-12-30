#!/usr/bin/env python3
"""
Build the printed case: base (back cover + cell cradle), keeper and contact carrier.

Frame, in mm: x along the cells with the contact end at +x, y towards the triggers, z into the
controller. Origin midway between the two cells. The cover skin and the controller shell come from
the 3D scan in ../blender; everything else is parametric.
"""
import json
import sys
from pathlib import Path

import manifold3d as m3
import numpy as np
import trimesh
from scipy import ndimage as ndi
from skimage.draw import polygon as fill
from skimage.measure import marching_cubes

HERE = Path(__file__).resolve().parent
SCAN = HERE.parent / "blender"
sys.path.insert(0, str(HERE.parent / "hardware/contact"))
import geometry as contact  # noqa: E402  board outline, slot and wire window

OUT = HERE / "stl"
geo = json.loads((SCAN / "params.json").read_text())

CELL_D, CELL_L, SEP = geo["D"], geo["L"], geo["sep"]
PCB = dict(l=48.0, w=10.0, t=0.8, top=-geo["h"])  # top faces the cells

# The scanned cover was posed about 0.5 mm proud. This closes it onto the shell (dy, dz, degrees about PIVOT)
SEAT, PIVOT = (0.039, -0.049, -0.907), (17.0, 7.0)

FIT = 0.15       # printed part to controller shell
SLIP = 0.15      # printed part to printed part, per side
CELL_GAP = 0.15  # cradle to the largest cell
SNAP = 0.55      # how far the rear bumps reach under the shell lip
END = 24.95      # inner face of both ends: half a cell, tab and film

CARRIER_BACK = 0.4  # insulating skin between the cell ends and the contact board
CARRIER_X = END + CARRIER_BACK + contact.T  # outer face of the contact board

CARRIER_W, FOOT_W, SLOT_Z = 10.7, 8.5, -8.75  # half widths; depth of the slot in the cover skin
FAR = 0.6        # thickness of the plate behind the cells: the controller's spring clip slides over it
POST_Y, HOOK_Z, FINGER_T = 12.3, (-1.0, 0.0), 0.75

VOX, LO, HI = 0.2, np.array([-31.0, -30.0, -16.0]), np.array([31.0, 26.0, 16.0])
TO_YZX = np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]], float)
TO_XYZ = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]], float)
CS = m3.CrossSection


def load(name):
    t = trimesh.load(SCAN / f"{name}.stl")
    return m3.Manifold(m3.Mesh(t.vertices.astype("f4"), t.faces.astype("u4")))


def section(m, x):
    return m.transform(TO_YZX).slice(x)


def ext(cs, x0, x1):
    """Extrude a (y, z) cross-section along x."""
    return cs.extrude(x1 - x0).translate((0, 0, x0)).transform(TO_XYZ)


def rect(y0, y1, z0, z1):
    return CS([[(y0, z0), (y1, z0), (y1, z1), (y0, z1)]])


def poly(*pts):
    cs = CS([list(pts)])
    return cs if cs.area() > 0 else CS([list(pts)[::-1]])


def clean(cs, r=0.35):
    """Drop slivers thinner than 2r."""
    return cs.offset(-r, m3.JoinType.Miter).offset(r, m3.JoinType.Miter)


def cells_2d(extra=0.0):
    c = CS.circle(CELL_D / 2 + extra, 128)
    return c.translate((-SEP / 2, 0)) + c.translate((SEP / 2, 0))


def below(m, point, normal):
    """Keep the part of m under the plane through point; normal points away from what is kept."""
    n = np.array(normal, float) / np.linalg.norm(normal)
    return m.trim_by_plane(tuple(-n), -float(n @ np.array(point, float)))


def seat(m, dy=0.0, dz=0.0, deg=0.0):
    """Rotate about PIVOT in the y-z plane, then shift."""
    p = (0, *PIVOT)
    return m.translate(tuple(-v for v in p)).rotate((deg, 0, 0)).translate((0, PIVOT[0] + dy, PIVOT[1] + dz))


class Shell:
    """Controller back shell near the battery bay, as a signed distance field (positive outside plastic)."""

    def __init__(self):
        n = np.round((HI - LO) / VOX).astype(int)
        m = (load("shell") ^ m3.Manifold.cube(tuple(HI - LO)).translate(tuple(LO))).transform(TO_YZX)
        occ = np.zeros(tuple(n), bool)
        for i in range(n[0]):
            for p in m.slice(LO[0] + (i + 0.5) * VOX).to_polygons():
                p = np.asarray(p)
                r, c = fill((p[:, 0] - LO[1]) / VOX - 0.5, (p[:, 1] - LO[2]) / VOX - 0.5, tuple(n[1:]))
                occ[i, r, c] ^= True
        self.sdf = ((ndi.distance_transform_edt(~occ) - ndi.distance_transform_edt(occ)) * VOX).astype("f4")

    def distance(self, pts):
        return ndi.map_coordinates(self.sdf, ((pts - LO) / VOX - 0.5).T, order=1, mode="nearest")

    def grown(self, by):
        f = np.pad(np.minimum(self.sdf, ndi.gaussian_filter(self.sdf, 0.8)), 1, constant_values=9.0)  # smooth, never closer
        v, t, _, _ = marching_cubes(f, by)
        v = (v - 1 + 0.5) * VOX + LO
        m = m3.Manifold(m3.Mesh(v.astype("f4"), t.astype("u4")))
        if m.volume() < 0:
            m = m3.Manifold(m3.Mesh(v.astype("f4"), t[:, ::-1].astype("u4")))
        assert m.status() == m3.Error.NoError, m.status()
        return m


def build(shell):
    cover = seat(load("cover"), *SEAT)
    hull = (section(cover, -12.0) + rect(-17.5, 18.0, 8.0, 9.0)).hull()
    inside = hull.offset(-0.6, m3.JoinType.Round)
    pcb_z = PCB["top"] - PCB["t"]
    pillar_w, snap_z = 3.2, (4.3, 5.9)

    # Base: constant section along the cells, so it prints standing on its -x end
    pocket = cells_2d(CELL_GAP) + rect(-PCB["w"] / 2 - 0.15, PCB["w"] / 2 + 0.15, pcb_z, 9)
    cradle = clean((inside ^ rect(-15.2, 16, -12, -3.2)) - pocket)
    cradle = cradle - rect(-4.2, 4.2, pcb_z - 0.55, 0)  # tape and trimmed thermistor leads
    low = inside ^ rect(-14.6, 14.6, -12, -6.2)
    base = ext(cradle, -END, END - 0.05)
    far = ext(low + (inside ^ rect(-pillar_w, pillar_w, -12, 7.3)), -END - FAR, -END)
    # The clip meets the pillar's top and grip-side edges first
    far = below(far, (-END, 0, 7.4), (-1, 0, 1))
    base += below(far, (-END, -pillar_w - 0.1, 0), (-1, -1, 0)) + ext(low, -END - FAR, -END)
    base -= ext(rect(-2.2, 2.2, snap_z[0] - 0.1, snap_z[1] + 0.15), -END - 2, -END + 1)

    # Contact end: two rigid posts beside the metal contacts; the carrier's fingers click under their notches
    for sy in (-1, 1):
        post = poly((sy * POST_Y, -12), (sy * 14.7, -12), (sy * 14.7, 1.6), (sy * (POST_Y + 0.6), 1.6), (sy * POST_Y, 0.8))
        notch = rect(*sorted((sy * POST_Y, sy * (POST_Y + 0.55))), HOOK_Z[0] - 0.1, HOOK_Z[1] + 0.15)
        post = ext((inside ^ post) - notch, END - 0.1, END + FINGER_T)
        base += post if sy > 0 else below(post, (END, -14.7, 0), (2, -1, 0))  # contact B slides in over this side

    # Rear tabs become snap bumps: the pack hooks in at the front and swings, it cannot slide like the door
    lip_y = 17.35  # outer corner of the shell lip the tabs hook under
    b = lip_y - SNAP
    # 45 degree faces both ways, so a firm pull releases it
    skin = cover - ext(poly((8, 6.0), (lip_y + 0.25, 6.0), (b, 6.8), (b, 7.2), (b + 1.0, 8.4), (8, 8.4)), -30, 30)
    skin -= ext(rect(-4.2, 4.2, pcb_z - 0.55, -5), -PCB["l"] / 2, PCB["l"] / 2)
    skin -= ext(rect(-PCB["w"] / 2 - 0.15, PCB["w"] / 2 + 0.15, pcb_z, -5), -PCB["l"] / 2 - 0.15, PCB["l"] / 2 + 0.15)
    skin -= ext(cells_2d(CELL_GAP), -END, END)
    slot = ext(rect(-FOOT_W - SLIP, FOOT_W + SLIP, SLOT_Z, 0) + rect(-CARRIER_W - SLIP, CARRIER_W + SLIP, -7.6, 0), END - 0.05, CARRIER_X + SLIP)
    slot += ext(rect(-POST_Y, POST_Y, -7.5, 0), END - 0.05, END + FINGER_T + 0.1)
    base = (skin + base) - slot - shell.grown(FIT)
    base = max(base.decompose(), key=lambda p: p.volume())

    # Keeper: spine in the groove between the cells, thin flange over both
    groove = clean((rect(-4.5, 4.5, 2.6, CELL_D / 2 + 0.45) - cells_2d(0.1)), 0.3)
    flange = rect(-6.5, 6.5, CELL_D / 2 + 0.05, CELL_D / 2 + 0.45)
    keeper = ext(groove, -END + 0.35, END - 0.35) + ext(flange, -20.5, 20.5)
    s, s0, s1 = contact.SLOT
    tongue = rect(-s + 0.3, s - 0.3, s0 + 0.3, s1 - 0.05)  # through the carrier and the contact board
    keeper += ext(tongue, END - 1.5, CARRIER_X - 0.1)
    latch = ext(rect(-2.0, 2.0, *snap_z), -END - FAR + 0.05, -END + 1.5)
    # Ramp on the side that meets the pillar first
    ramp = m3.Manifold.hull_points([(x, y, z) for y in (-3, 3) for x, z in
                                    ((-END - 0.7, snap_z[0] - 0.1), (-END - 0.7, snap_z[0] + 1.0), (-END + 0.2, snap_z[0] - 0.1))])
    keeper += latch - ramp
    # Room for the top corner while the keeper tilts in around the tongue
    keeper -= m3.Manifold.hull_points([(x, y, z) for y in (-8, 8) for x, z in ((END + 1, s1 + 0.1), (END + 1, 9), (END - 0.35, s1 + 0.1), (END - 1.7, 9))])
    keeper -= shell.grown(0.3)

    # Carrier: insulating plate behind the contact board, a foot in the cover slot, a spring finger on each side
    plate = rect(-CARRIER_W, CARRIER_W, -7.45, 7.3)
    carrier = ext(plate, END, END + CARRIER_BACK)
    ledge = contact.BODY[1] - 0.1
    foot = rect(-FOOT_W, FOOT_W, SLOT_Z + SLIP, ledge) + rect(-CARRIER_W, CARRIER_W, -7.45, ledge)
    carrier += ext(foot, END, CARRIER_X)
    for sy in (-1, 1):
        ys = lambda *v: sorted(sy * k for k in v)
        finger = rect(*ys(CARRIER_W - 0.5, POST_Y - 0.15), -7.4, -6.2) + rect(*ys(CARRIER_W + 0.3, POST_Y - 0.15), -7.4, 1.4)
        hook = poly((sy * (POST_Y - 0.2), HOOK_Z[0]), (sy * (POST_Y + 0.4), HOOK_Z[1] - 0.3), (sy * (POST_Y + 0.4), HOOK_Z[1]), (sy * (POST_Y - 0.2), HOOK_Z[1]))
        carrier += ext(finger + hook, END, END + FINGER_T)
    carrier += ramps()
    w, w0, w1 = contact.WINDOW
    carrier -= ext(rect(-w, w, w0, w1) + rect(-s, s, s0, s1), END - 1, END + CARRIER_BACK + 0.01)  # wires, keeper tongue
    carrier -= shell.grown(0.25)
    carrier = max(carrier.decompose(), key=lambda p: p.volume())

    return {"base": base, "keeper": keeper, "carrier": carrier}


def ramps():
    """Slopes from the cell ends up to the face of the contact board. The pack swings in, so the controller's
    contacts do not land on the board: they slide onto it, over its top edges and, for B, over its grip side."""
    (w, _, z1), (tw, tz) = contact.BODY, contact.TAB
    top, gap, foot = 7.3, SLIP, END + 0.05
    rise = CARRIER_X - foot
    around = rect(-15, CARRIER_W, 1.75, top) ^ (rect(-CARRIER_W, CARRIER_W, -12, top) + cells_2d(0.1))
    shoulder = ext(around - rect(-CARRIER_W, CARRIER_W, -12, z1 + gap) - rect(-tw - gap, tw + gap, -12, top), END, CARRIER_X)
    side = ext(around ^ rect(-15, -w - gap, 1.75, top), END, CARRIER_X)
    out = shoulder + side
    out = below(out, (CARRIER_X, 0, z1 + gap), (top - z1 - gap, 0, rise))
    out = below(out, (CARRIER_X, -w - gap, 0), (14.7 - w - gap, -rise, 0))
    # In front of the pins there is only room for 45 degrees
    tab = ext(rect(-tw - 1.3, tw + gap, z1 + gap, top) - rect(-tw - gap, tw + gap, -12, tz + gap), END, CARRIER_X)
    tab = below(tab, (CARRIER_X, 0, tz + gap), (1, 0, 1))
    return out + below(tab, (CARRIER_X, -tw - gap, 0), (1, -1, 0))


def board_2d():
    (w, z0, z1), (tw, tz), (s, s0, s1), r = contact.BODY, contact.TAB, contact.SLOT, contact.R
    soft = lambda cs: cs.offset(-r, m3.JoinType.Round).offset(r, m3.JoinType.Round, circular_segments=48)
    return soft(rect(-w, w, z0, z1) + rect(-tw, tw, z0, tz)) - soft(rect(-s, s, s0, s1))


def fit_models():
    """Largest cells, main board envelope and contact board, for checks and pictures."""
    return {
        "cells": ext(cells_2d(), -CELL_L / 2, CELL_L / 2),
        "pcb": ext(rect(-PCB["w"] / 2, PCB["w"] / 2, PCB["top"] - PCB["t"], PCB["top"]), -PCB["l"] / 2, PCB["l"] / 2),
        "contact_board": ext(board_2d(), CARRIER_X - contact.T, CARRIER_X),
    }


def fit_test(parts):
    """The whole pack as one printed block without electronics, to try the swing in the real controller.
    Shallow outlines on the contact end show where each contact should land."""
    inner = fit_models()
    m = parts["base"] + parts["keeper"] + parts["carrier"] + inner["cells"] + inner["contact_board"]
    # Hidden inside: joins the parts across their fit gaps
    m += ext(rect(-13, 13, -8.2, -3.5) ^ (cells_2d() + rect(-9, 9, -8.2, -3.5)), -20, 20) + ext(rect(-2, 2, -4, 3.5), -20, 20)
    m += ext(rect(-9, 9, -5, 1.5), 24, CARRIER_X - 0.3)
    for y, z, w, h in contact.contacts().values():
        pad = rect(y - w / 2, y + w / 2, z - h / 2, z + h / 2)
        m -= ext(pad - pad.offset(-0.45, m3.JoinType.Miter), CARRIER_X - 0.2, CARRIER_X + 1)
    return m


PRINT = {  # model -> bed: base stands on its -x end, keeper on its flange, carrier on its flat back
    "base": lambda m: m.rotate((0, -90, 0)), "keeper": lambda m: m.rotate((180, 0, 0)), "carrier": lambda m: m.rotate((0, -90, 0)),
}
PRINT["fit_test"] = PRINT["base"]


def on_bed(name, m):
    m = PRINT[name](m)
    b = m.bounding_box()
    return m.translate((-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]))


def save(m, path):
    g = m.to_mesh()
    trimesh.Trimesh(g.vert_properties[:, :3], g.tri_verts, process=False).export(path)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    (HERE / "assembly").mkdir(exist_ok=True)
    shell = Shell()
    for name, m in fit_models().items():
        save(m, HERE / "assembly" / f"{name}.stl")
    parts = build(shell)
    for name, m in {**parts, "fit_test": fit_test(parts)}.items():
        save(on_bed(name, m), OUT / f"{name}.stl")
        save(m, HERE / "assembly" / f"{name}.stl")
        b = np.round(np.array(m.bounding_box()), 2)
        print(f"{name}: {m.volume() / 1000:.2f} cm3, {len(m.decompose())} body, size {np.round(b[3:] - b[:3], 1)}")
