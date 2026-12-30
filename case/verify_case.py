#!/usr/bin/env python3
"""Check the case: solids, fits between parts, clearance to the shell, snap strain and the swing into the bay."""
import heapq
import sys

import numpy as np
import trimesh
from scipy.ndimage import map_coordinates, maximum_filter
from skimage.draw import polygon

import build_case as c

shell = c.Shell()
parts, inner = c.build(shell), c.fit_models()
failed = 0


def check(name, ok, detail):
    global failed
    failed += not ok
    print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")


def points(m, n, seed=0):
    g = m.to_mesh()
    t = trimesh.Trimesh(g.vert_properties[:, :3], g.tri_verts, process=False)
    return trimesh.sample.sample_surface(t, n, seed=seed)[0]


def moved(p, dy, dz, deg):
    a, q = np.radians(deg), p - (0, *c.PIVOT)
    return np.c_[q[:, 0], q[:, 1] * np.cos(a) - q[:, 2] * np.sin(a) + c.PIVOT[0] + dy,
                 q[:, 1] * np.sin(a) + q[:, 2] * np.cos(a) + c.PIVOT[1] + dz]


for name, m in parts.items():
    check(f"{name} is one closed solid", m.status() == c.m3.Error.NoError and len(m.decompose()) == 1, f"{m.volume() / 1000:.2f} cm3")

test = c.fit_test(parts)
check("Fit test is one solid that clears the shell", len(test.decompose()) == 1 and shell.distance(points(test, 80000)).min() > 0, f"{test.volume() / 1000:.1f} cm3")
everything = {**parts, **inner}
names = list(everything)
hits = {(a, b): (everything[a] ^ everything[b]).volume() for i, a in enumerate(names) for b in names[i + 1:]}
hits = {k: round(v, 3) for k, v in hits.items() if v > 0.01}
check("Assembled parts do not overlap", not hits, hits or "all pairs clear")

gap = {n: float(shell.distance(points(m, 40000)).min()) for n, m in everything.items()}
low = min(gap, key=gap.get)
check("Seated pack clears the shell", gap[low] > 0, ", ".join(f"{n} {g:.2f}" for n, g in gap.items()) + " mm")
skin = []
for x in np.arange(-24, 26.3, 0.5):  # cover thickness left under the board pocket and the carrier slot
    s = c.section(parts["base"], x)
    for y in np.arange(-10, 10.1, 0.5):
        col = s ^ c.rect(y - 0.05, y + 0.05, -12, -7.0)
        skin.append((col.area() / 0.1, round(float(x), 1), round(float(y), 1)))
check("Cover skin thickness", min(skin)[0] > 0.8, "thinnest {:.2f} mm at x {}, y {}".format(*min(skin)))
cell_gap = parts["base"].min_gap(inner["cells"], 1.0)
check("Largest cells drop into the cradle", cell_gap > 0.1, f"{cell_gap:.2f} mm")

# Assembly order: board, carrier straight down, cells, then the keeper
for lift in (6, 3, 0.5):
    v = (parts["carrier"].translate((0, 0, lift)) ^ parts["base"]).volume()
    check(f"Carrier slides down, {lift} mm to go", v < 2.0, f"{v:.2f} mm3 overlap at the spring fingers")
pull = (parts["carrier"].translate((0, 0, 0.4)) ^ parts["base"]).volume()
check("Carrier is latched", pull > 0.05, f"{pull:.2f} mm3 blocks lifting")
for deg in (12, 6, 3):  # hooked at the contact end, swinging down at the other
    k = parts["keeper"].translate((-c.CARRIER_X, 0, -3)).rotate((0, deg, 0)).translate((c.CARRIER_X, 0, 3))
    v = {n: (k ^ everything[n]).volume() for n in ("base", "carrier", "cells", "contact_board")}
    check(f"Keeper hooks in at {deg} deg", sum(v.values()) < 1.5, ", ".join(f"{n} {x:.2f}" for n, x in v.items()) + " mm3")
for n, what in (("base", "snap end"), ("contact_board", "contact end")):
    v = (parts["keeper"].translate((0, 0, 0.6)) ^ everything[n]).volume()
    check(f"Keeper {what} holds the cells down", v > 0.2, f"{v:.2f} mm3 blocks lifting")

# Peak bending strain of a cantilever snap, against 2 % for single or rare use in PETG
for name, t, y, length in (("Rear cover snap", 1.8, c.SNAP, 10.5), ("Keeper pillar", c.FAR, c.FAR - 0.05, 11.5), ("Carrier finger", 0.95, 0.4, 6.0)):
    e = 1.5 * t * y / length ** 2
    check(f"{name} strain", e < 0.02, f"{100 * e:.2f} %")

# Swing the whole pack in from the front hooks: least-penetration path from seated to clear of the controller
cloud = np.vstack([points(m, n) for m, n in ((parts["base"], 30000), (parts["keeper"], 6000), (parts["carrier"], 4000),
                                             (inner["cells"], 8000), (inner["contact_board"], 1500))])
ys, zs, degs = np.arange(-6, 10.01, 0.25), np.arange(-40, 1.01, 0.25), np.arange(-45, 20.1, 1.0)
outside = c.LO[2] + np.where((shell.sdf < 0).any((0, 1)))[0][0] * c.VOX
seen = {}


def place(k):
    return ys[k[0]], zs[k[1]], degs[k[2]]


def depth(k):
    if k not in seen:
        seen[k] = max(0.0, -float(shell.distance(moved(cloud, *place(k))).min()))
    return seen[k]


start = tuple(int(np.abs(v).argmin()) for v in (ys, zs, degs))
best, prev, heap, end = {start: depth(start)}, {}, [(depth(start), start[1], start)], None
while heap:
    cost, _, k = heapq.heappop(heap)
    if moved(cloud, *place(k))[:, 2].max() < outside:
        end = k
        break
    for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1), (0, -1, 1), (0, -1, -1)):
        q = tuple(np.add(k, d))
        if all(0 <= i < n for i, n in zip(q, (len(ys), len(zs), len(degs)))):
            v = max(cost, depth(q))
            if v < best.get(q, 1.5):
                best[q], prev[q] = v, k
                heapq.heappush(heap, (v, q[1], q))
path = [end]
while path[-1] in prev:
    path.append(prev[path[-1]])
path = path[::-1]
worst = max(path, key=depth) if end else None
check("Pack swings in from outside the controller", end is not None and depth(worst) <= c.SNAP + 0.1,
      f"tightest point needs {depth(worst):.2f} mm of flex, {len(path)} steps" if end else "no path")
if end:
    p = moved(cloud, *place(worst))
    at = cloud[shell.distance(p).argmin()]
    print(f"      contact point on the pack: x {at[0]:.1f}, y {at[1]:.1f}, z {at[2]:.1f}")
    print("      free depth in front of the board at each contact, seated / on the way in (above that it must compress):")
    for n, (y, z, w, h) in c.contact.contacts().items():
        face = np.array([(c.CARRIER_X, a, b) for a in np.linspace(y - w / 2 + 0.5, y + w / 2 - 0.5, 7) for b in np.linspace(z - h / 2 + 0.8, z + h / 2 - 0.8, 9)])

        def free(k):
            for rise in np.arange(0.05, 4, 0.05):
                d = shell.distance(moved(face + (rise, 0, 0), *place(k)))
                if np.quantile(d, 0.05) <= 0.05:  # one scan burr on the window edge does not count
                    return rise - 0.05
            return 4.0
        print(f"      {n}: {free(start):.2f} / {min(free(k) for k in path if zs[k[1]] > -16):.2f} mm")
    print("      dy, dz, deg:", " ".join("({:g},{:g},{:g})".format(*place(k)) for k in path[::8]))

    # The controller's contacts are springs that slide over the ends of the pack on the way in, partly sideways.
    # Widths and heights are read from photos of a 1914 controller, positions from geometry.py
    GRID = 0.1
    gy, gz = np.arange(-26, 24, GRID), np.arange(-12, 16, GRID)
    way = np.array([place(k) for k in path[::-1]], float)
    way = np.c_[[np.convolve(np.pad(v, 2, mode="edge"), np.ones(5) / 5, "valid") for v in way.T]].T
    way = np.c_[[np.interp(np.linspace(0, len(way) - 1, 20 * len(way)), np.arange(len(way)), v) for v in way.T]].T

    def end_face(side):
        """How far the pack reaches along x at every (y, z)."""
        h = np.full((len(gy), len(gz)), 20.0)
        for x in np.arange(23.0, 27.0, GRID / 2):
            for m in everything.values():
                b = m.bounding_box()
                if b[0] < side * x < b[3]:
                    inside = np.zeros(h.shape, bool)
                    for q in c.section(m, side * x).to_polygons():
                        i, j = polygon((q[:, 0] - gy[0]) / GRID, (q[:, 1] - gz[0]) / GRID, h.shape)
                        inside[i, j] ^= True
                    h[inside] = x
        return h

    def ride(h, y, z0, z1, width):
        """Travel, and highest point of the pack under a spring of that width between z0 and z1."""
        a = np.radians(way[:, 2])
        u, v = y - c.PIVOT[0] - way[:, 0], (z0 + z1) / 2 - c.PIVOT[1] - way[:, 1]
        y, z = u * np.cos(a) + v * np.sin(a) + c.PIVOT[0], v * np.cos(a) - u * np.sin(a) + c.PIVOT[1]
        top = maximum_filter(h, size=(round(width / GRID), round((z1 - z0) / GRID)))
        return np.r_[0, np.cumsum(np.hypot(np.diff(y), np.diff(z)))], map_coordinates(top, ((y - gy[0]) / GRID, (z - gz[0]) / GRID), order=0, mode="nearest")

    near, far, steep = end_face(1), end_face(-1), {}
    for n, (y, z, _, _) in c.contact.contacts().items():
        s, x = ride(near, y, *((-4, 1.5, 4.5) if n in "AB" else (z - 0.4, z + 0.4, 0.75)))
        x = np.interp(np.arange(0, s[-1], 0.05), s, x)
        climb = (x[8:] - x[:-8])[x[:-8] > 24.6]  # over 0.4 mm of travel, from the cell ends up
        steep[n] = np.degrees(np.arctan2(climb.max(), 0.4))
    check("Controller contacts slide on over ramps", max(steep.values()) < 50, ", ".join(f"{n} {v:.0f}" for n, v in steep.items()) + " deg at most")
    reach = max(ride(far, y, -6, 3, 8.2)[1].max() for y in (-c.contact.AA_Y, c.contact.AA_Y))
    check("Far end slides over the spring clip", reach < c.END + 0.7, f"pushes it to {reach:.2f} mm from the centre, the cells alone to {c.CELL_L / 2:.2f}")
sys.exit(bool(failed))
