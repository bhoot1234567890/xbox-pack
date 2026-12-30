# /// script
# requires-python = ">=3.11"
# dependencies = ["gerbonara==1.6.3", "shapely==2.1.2"]
# ///
"""Run with uv run hardware/kicad/verify_assembly.py after the refilled DRC.

Inspect fresh single-board KiCad 10 X2 plots and write matched JLCPCB CSVs.
Nominal artwork only. This does not approve panel transforms, machine rotations,
registration tolerances, via processing, solderability or mechanical fit.
"""
import csv
import json
import math
import re
import subprocess
import tempfile
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

import gerbonara as gerber
import shapely as sh
from gerbonara import graphic_primitives as gp
from gerbonara.graphic_objects import Region

HERE = Path(__file__).resolve().parent
PCB = HERE / "xbox-pack.kicad_pcb"
BOM = HERE.parent / "ato/build/builds/default/default.bom.csv"
FAB = HERE.parents[1] / "fab"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def plot(directory):
    for command, options, dest in (
        ("pos", ["--format", "csv", "--side", "both", "--units", "mm"], directory / "pos.csv"),
        ("gerbers", ["--layers", "F.Cu,B.Cu,F.Paste,F.Mask,B.Mask,Edge.Cuts"], directory),
        ("drill", [], directory),
    ):
        subprocess.run(["kicad-cli", "pcb", "export", command, *options, "-o", str(dest), str(PCB)],
                       check=True, stdout=subprocess.DEVNULL)
    job = json.loads(next(directory.glob("*.gbrjob")).read_text())
    spec = job["GeneralSpecs"]
    require((spec["LayerNumber"], spec["BoardThickness"]) == (2, 0.8), "Wrong stackup")


def geometry(item):
    """KiCad's all-dark flashes, straight strokes and polygon fills, in mm."""
    pieces = []
    for p in item.to_primitives(gerber.MM):
        require(p.polarity_dark, "Clear primitive requires a polarity-aware review")
        if isinstance(p, gp.Circle):
            pieces.append(sh.Point(p.x, p.y).buffer(p.r, quad_segs=64))
        elif isinstance(p, gp.Line):
            pieces.append(sh.LineString([(p.x1, p.y1), (p.x2, p.y2)]).buffer(p.width / 2, quad_segs=64))
        elif isinstance(p, (gp.ArcPoly, gp.Rectangle)):
            poly = p if isinstance(p, gp.ArcPoly) else p.to_arc_poly()
            require(not any(poly.arc_centers), "Review curved polygon")
            # KiCad fills can have keyholes (a doubled edge to a hole).
            pieces.append(sh.Polygon(poly.outline).buffer(0))
        else:
            raise ValueError(f"Unsupported primitive {p}")
    return sh.union_all(pieces)


def copper(path):
    # Gerbonara 1.6.3 drops X2 object attributes on regions. Recover them
    # from the same file in plot order, including consecutive same-net fills.
    names = []
    net = None
    for line in path.read_text().splitlines():
        if line.startswith("%TO.N,"):
            net = line[6:-2]
        if line in ("%TD*%", "%TD.N*%"):
            net = None
        if line == "G36*":
            require(net, "Untagged fill")
            names.append(net)
    nets = defaultdict(list)
    pads = []
    for obj in gerber.GerberFile.open(path).objects:
        region = isinstance(obj, Region)
        net = names.pop(0) if region else obj.attrs[".N"][0]
        shape = geometry(obj)
        nets[net].append(shape)
        if not region and ".P" in obj.attrs:
            pads.append((obj.attrs[".P"][0], net, shape))
    require(not names and len(nets) > 1 and bool(pads) == (path.suffix == ".gtl"), "Incomplete X2 copper or rear land")
    return {n: sh.union_all(parts) for n, parts in nets.items()}, pads


def check_side(directory, side):
    top = side == "top"
    nets, pads = copper(next(directory.glob("*.gtl" if top else "*.gbl")))
    mask = gerber.GerberFile.open(next(directory.glob("*.gts" if top else "*.gbs")))
    openings = [(o.attrs[".C"][0], geometry(o)) for o in mask.objects]
    require(len(openings) == (137 if top else 0), f"Review {side} mask count")
    clearance = min(a.distance(b) for a, b in combinations(nets.values(), 2))
    # SLPS642 pp. 9-10. The two leads of each source join that source land.
    # Demand exactly two merged source apertures and no other joins.
    merged = list(sh.get_parts(sh.union_all([g for _, g in openings])))
    groups = [sorted(r for r, g in openings if g.intersects(piece)) for piece in merged]
    require([refs for refs in groups if len(refs) > 1] == ([["Q1"] * 3] * 2 if top else []),
            "Unexpected joined mask openings")
    web = min((a.distance(b) for a, b in combinations(merged, 2)), default=math.inf)
    gaps = []
    for ref, aperture in openings:
        owners = [net for r, net, pad in pads if ref == r and pad.covers(aperture.centroid)]
        require(len(set(owners)) == 1, f"{side} {ref} opening without a unique net")
        if ref == "U1" and aperture.area > .8:
            require(owners == ["GND", "GND"], "Missing U1 thermal base or solder land")
        gaps.append(min(aperture.distance(g) for n, g in nets.items() if n not in owners))
    if top:
        print(f"Front: {len(openings)} mask openings. Minimum web {web:.4f} mm, "
              f"foreign copper to opening {min(gaps):.4f} mm, different-net gap {clearance:.4f} mm")
    else:
        print(f"Back: no mask openings, different-net gap {clearance:.4f} mm")
    # Allow 1 µm for polygon approximation, below the CAD plotting tolerance.
    require(clearance >= .149 and (not top or (web >= .099 and min(gaps) >= .089)), f"Review {side} clearances")
    for x, edge in [(115.30, -105), (86.45, -95)]:
        keepout = sh.box(x - 2.65, edge, x + 2.65, edge + (.60 if edge == -105 else -.60))
        require(all(g.intersection(keepout).area < 1e-9 for g in nets.values()), "Copper at tab")
    if top:
        # U1 pin 25 is four solder lands on one continuous ground plane.
        # Confirm in the plot that filling left the EP fully metallized
        # and bonded to PGND 15–16, CE/EN/AGND 1–4 and ILIM/VDPM 22–23.
        for rect in [(101.25, -101.35, 103.95, -98.65),
                     (100.6375, -100.35, 101.25, -99.65),
                     (103.95, -101.375, 104.5625, -99.625),
                     (102.725, -101.9625, 103.475, -101.35)]:
            require(sh.box(*rect).difference(nets["GND"]).area < 1e-9, f"Missing U1 ground copper {rect}")
        # TI SLPS642 pp. 10–11 and TLV62569P pp. 29–30. Test the as-plotted
        # copper border around each mask-defined land, including the portion
        # supplied by filled planes. Never rely on a zone outline for coverage.
        borders = Counter()
        for ref, op in openings:
            x, y = op.centroid.coords[0]
            if ref == "Q1" and x > 117.85:
                net = "/CELL_N" if y > -98.01 else "/FET_S2"
            else:
                continue
            borders[ref] += 1
            require(nets[net].covers(op.buffer(.049)), f"{ref} at {x}, {y} missing copper border on {net}")
        require(borders == {"Q1": 6}, "Mask-defined pad count")
        for ref, dims in (("D1", (.4, .7)), ("D2", (.4, .7)), ("U3", (.67, .30))):
            match = [a for r, a in openings if r == ref]
            require(len(match) == (6 if ref == "U3" else 2) and all(
                abs(g.bounds[i+2] - g.bounds[i] - d) < 1e-5 for g in match for i,d in enumerate(dims)),
                f"{ref} mask dimensions")
        print("Front: Q1 source copper borders and all six U3 SOT-563 mask openings OK")
    return openings, pads


def check_drills(directory, openings, pads, fitted):
    drill = next(directory.glob("*.drl")).read_text()
    require("METRIC" in drill and re.findall(r"^T\d+C[.0-9]+$", drill, re.M) == ["T1C0.300"],
            "Unexpected tool. TH1 requires no drill")
    vias = [(float(x), float(y)) for x, y in re.findall(r"X([.\d]+)Y([-\d.]+)", drill.split("\nT1\n")[1])]
    require(len(vias) == len(set(vias)) == 77 and (105.69, -101.94) in vias, "Review vias or TH1 escape")
    hand = sorted(tuple(round(v, 4) for v in g.bounds) for ref, g in openings if ref == "TH1")
    require(hand == [(105.78, -103.82, 106.78, -102.42), (107.78, -103.82, 108.78, -102.42)],
            "Unexpected TH1 mask or position")
    cross = {(102.6 + x, -100 + y) for x, y in [(1, 0), (-1, 0), (0, 0), (0, 1), (0, -1)]}
    require(cross <= set(vias), "Missing thermal via")
    paste = gerber.GerberFile.open(next(directory.glob("*.gtp")))
    stencil = [(o.attrs[".C"][0], geometry(o)) for o in paste.objects]
    require(len(stencil) == 120 and {r for r, _ in stencil} == fitted - {"TH1"}, "Unexpected paste")
    # TI SLVSDG1C pp. 29-30, nominal stencil equals each of the six lands.
    for shapes in (openings, stencil, [(r, g) for r, _, g in pads]):
        lands = [g for r,g in shapes if r == "U3"]
        require(len(lands) == 6 and all(abs(g.area - (.67*.30 - (4-math.pi)*.05**2)) < .0001
                for g in lands), "U3 copper, mask or stencil area")
    for ref, window in stencil:
        # TI SLPS642 pp. 10–11. Q1 pins 1–4 have a specified 5 µm toe
        # overprint (1.37 + .97/2 versus 1.28 + 1.14/2 from centre).
        toe = ref == "Q1" and abs(window.bounds[0] - 115.995) < .00001
        require(any(r == ref and op.buffer(.00501 if toe else .001).covers(window) for r, op in openings),
                f"{ref} paste outside mask")
    for name, windows, size in [("mask", openings, 1.09), ("paste", stencil, 1.09)]:
        ep = [g for r, g in windows if r == "U1" and g.area > .8]
        require(len(ep) == 4 and all(abs(a - size) < 1e-5 for g in ep
                for a in (g.bounds[2] - g.bounds[0], g.bounds[3] - g.bounds[1])), f"Review U1 {name}")
        require(all(abs(g.area - .941070) < 1e-6 for g in ep), f"Wrong U1 {name} coverage")
        gap = min(sh.Point(pt).distance(g) - .15 for pt in cross for g in ep)
        print(f"U1 thermal via drill to {name} window {gap:.4f} mm")
        require(gap >= .315, "Thermal via too close")
    holes_to_paste = min(sh.Point(p).distance(g) - .15 for p in vias for _, g in stencil)
    gap = min(a.distance(b) for r, _, a in pads if r == "TH1" for t, _, b in pads if t in fitted - {"TH1"})
    print(f"All drills to paste {holes_to_paste:.4f} mm minimum, TH1 to SMT copper {gap:.4f} mm minimum")
    require(holes_to_paste >= .099 and gap >= .739, "Drill or manual access regression")


def assembly_lists(directory):
    with BOM.open() as f:
        bom = list(csv.DictReader(f))
    with (directory / "pos.csv").open() as f:
        pos = list(csv.DictReader(f))
    parts = {}
    for row in bom:
        refs = [s.strip() for s in row["Designator"].split(",")]
        require(row["Partnumber"] and re.fullmatch("C[0-9]+", row["LCSC Part #"]), "MPN or LCSC missing")
        require(len(refs) == int(row["Quantity"]), "Quantity mismatch")
        for ref in refs:
            require(ref not in parts, f"Duplicate {ref}")
            parts[ref] = row["Footprint"].split(":")[-1]
    require(len(parts) == len(pos) == 40 and len(bom) == 28 and set(parts) == {p["Ref"] for p in pos},
            "Placement references disagree with BOM")
    cpl = []
    for p in pos:
        ref = p["Ref"]
        x, y = float(p["PosX"]), float(p["PosY"])
        require(parts[ref] == p["Package"] and p["Side"] == "top", f"Footprint or side changed for {ref}")
        require(76 < x < 124 and -105 < y < -95, f"Placement origin error on {ref}")
        if ref == "TH1":
            require((x, y) == (107.28, -103.12), "Incorrect TH1 midpoint")
        cpl.append([ref, f"{x:.5f}", f"{y:.5f}", float(p["Rot"]) % 360, "Top"])
    check_side(directory, "bottom")
    openings, pads = check_side(directory, "top")
    check_drills(directory, openings, pads, set(parts))
    for name, headers, rows in [
        ("jlc-bom", ["Comment", "Designator", "Footprint", "LCSC Part #"],
         [[r["Partnumber"], r["Designator"], r["Footprint"].split(":")[-1], r["LCSC Part #"]] for r in bom]),
        ("cpl", ["Designator", "Mid X", "Mid Y", "Rotation", "Layer"], cpl),
    ]:
        with (FAB / f"rev2-{name}.csv").open("w", newline="") as f:
            csv.writer(f, lineterminator="\n").writerows([headers, *rows])
    print("PASS: 28 BOM lines, 39 top SMT, 1 manual TH1. Check supplier rotations before assembly.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        plot(Path(tmp))
        assembly_lists(Path(tmp))
