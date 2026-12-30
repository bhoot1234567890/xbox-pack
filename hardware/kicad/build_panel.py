# /// script
# requires-python = ">=3.11"
# dependencies = ["gerbonara==1.6.3", "shapely==2.1.2"]
# ///
"""Make 1-up and 20-up CAM review sets from verified KiCad 10 plots. No order or upload.

Run uv run hardware/kicad/build_panel.py. All positions are in mm from
the panel's lower left. Repeat unrotated. Refuse unfamiliar plot commands.
"""
import csv
import hashlib
import re
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

import gerbonara as gerber
import shapely as sh
from verify_assembly import FAB, HERE, PCB, assembly_lists, plot, require

TABS = [(-13.55, 5.8), (15.30, -5.8)]
UMM = 1_000_000  # KiCad Gerber metric 4.6
END = "G04 APERTURE END LIST*\n"


@dataclass(frozen=True)
class Panel:
    width: int
    height: int
    # Each tuple gives the suffix for X2 attributes, BOM and CPL, then the
    # board centre in millimetres from the lower left of the panel.
    units: tuple[tuple[str, float, float], ...]
    archive: str

    @property
    def fids(self):
        return [(3.85, self.height - 3.85), (self.width - 3.85, self.height - 3.85), (3.85, 3.85)]

    @property
    def tools(self):
        return [(3.85, self.height - 8), (self.width - 3.85, self.height - 8), (self.width - 3.85, 8)]

    @property
    def bites(self):
        return [(cx + x + i * .95, cy + y) for _, cx, cy in self.units for x, y in TABS for i in range(-2, 3)]


PROTOTYPE = Panel(68, 30, (("", 34, 15),), "rev2-prototype-review.zip")
ARRAY = Panel(120, 160, tuple((f"_{col}{row+1:02}", x, round(148.4 - 15.2 * row, 2))
                              for row in range(10) for col, x in (("A", 33.4), ("B", 86.6))),
              "rev2-panel-review.zip")


def xy(x, y):
    return f"X{round(x * UMM)}Y{round(y * UMM)}"


def repeat(src, output, panel):
    # Translate only. Preserve the input aperture macros and filled polygons.
    head, body = src.read_text().split(END)
    require("%FSLAX46Y46*%" in head and "%MOMM*%" in head and body.endswith("M02*\n"),
            f"Review plot format for {src.name}")
    head = re.sub(r"^%TF.ProjectId,.*\n", "", head, flags=re.M)
    flashes = []
    if src.suffix in (".gtl", ".gts"):
        flashes.append((1.0 if src.suffix == ".gtl" else 3.0, panel.fids))
    if src.suffix in (".gts", ".gbs"):
        flashes.append((1.152 + 2 * .148, panel.tools))
    # A fully tented board has no B.Mask apertures until we add tooling clearances.
    existing = [int(n) for n in re.findall(r"%ADD(\d+)", head)]
    require(existing or src.suffix == ".gbs", f"Missing aperture list on {src.name}")
    start = max(existing, default=9) + 1
    extra = ""
    for tool, (dia, points) in enumerate(flashes, start):
        head += f"%ADD{tool}C,{dia:.6f}*%\n"
        extra += f"D{tool}*\n" + "".join(xy(x, y) + "D03*\n" for x, y in points)
    with output.open("w") as f:
        f.write(head + END)
        for suffix, cx, cy in panel.units:
            for line in body.removesuffix("M02*\n").splitlines():
                match = re.fullmatch(r"X(-?\d+)Y(-?\d+)(D0[123]\*)", line)
                if match:
                    line = xy(int(match[1])/UMM + cx - 100, int(match[2])/UMM + cy + 100) + match[3]
                elif line.startswith(("%TO.P,", "%TO.C,", "%TO.N,")):
                    line = re.sub(r"^(%TO\.[PCN],)([^*,]+)", rf"\1\2{suffix}", line)
                else:
                    require(re.fullmatch(r"(D\d+|G01|G36|G37)\*|%T[AD].*\*%", line), f"Review {line}")
                f.write(line + "\n")
            f.write("%TD*%\n")
        f.write(extra + "M02*\n")
    a = gerber.GerberFile.open(src).objects
    b = gerber.GerberFile.open(output).objects
    require(len(b) == len(a)*len(panel.units) + sum(len(pts) for _, pts in flashes), f"Object count {src.name}")
    # Independently read the flattened artwork and verify each repeated object.
    for index, (suffix, cx, cy) in enumerate(panel.units):
        for old, new in zip(a, b[index * len(a):(index + 1) * len(a)], strict=True):
            require(type(old) is type(new), f"Changed object {suffix}")
            for (x, y), (u, v) in zip(old.bounding_box(), new.bounding_box(), strict=True):
                require(abs(u - x - cx + 100) < 1e-5 and abs(v - y - cy - 100) < 1e-5,
                        f"Shifted artwork {suffix} {src.name}")
    rail = [(x, y, dia) for dia, pts in flashes for x, y in pts]
    for obj, (x, y, dia) in zip(b[len(a) * len(panel.units):], rail, strict=True):
        require(abs(obj.x - x) < 1e-5 and abs(obj.y - y) < 1e-5 and abs(obj.aperture.diameter - dia) < 1e-5,
                f"Rail flash position or diameter in {src.name}")
    print(f"{src.suffix}: {len(b)} objects including rail features")


def profile(folder, panel):
    # Each unit has two closed milling slots with R0.8 ends.
    # The 20-up array also has a 2 mm spine and 2 mm webs between rows.
    w, h = panel.width, panel.height
    lines = ["%TF.FileFunction,Profile,NP*%", "%FSLAX46Y46*%", "%MOMM*%",
             "%ADD10C,0.100000*%", "D10*", "G75*", "G01*"]
    for i, p in enumerate([(0, 0), (w, 0), (w, h), (0, h), (0, 0)]):
        lines.append(xy(*p) + ("D02*" if i == 0 else "D01*"))
    for _, cx, cy in panel.units:
        for sign in (1, -1):
            # Generate the right slot by rotating the left slot about the unit.
            hi, lo = (TABS if sign == 1 else reversed(TABS))
            top = sign * hi[0] - 3.4
            bottom = sign * lo[0] - 3.4
            def point(x, y):
                return xy(cx + sign*x, cy + sign*y)
            def arc(direction, x, y, i, j):
                lines.extend([direction + "*", point(x, y) +
                              f"I{round(sign*i*UMM)}J{round(sign*j*UMM)}D01*", "G01*"])
            lines.append(point(top, 5) + "D02*")
            lines.append(point(-23.5, 5) + "D01*")
            arc("G03", -24, 4.5, 0, -.5)
            lines.append(point(-24, -4.5) + "D01*")
            arc("G03", -23.5, -5, .5, 0)
            lines.append(point(bottom, -5) + "D01*")
            arc("G02", bottom, -6.6, 0, -.8)
            lines.append(point(-24.8, -6.6) + "D01*")
            arc("G02", -25.6, -5.8, 0, .8)
            lines.append(point(-25.6, 5.8) + "D01*")
            arc("G02", -24.8, 6.6, .8, 0)
            lines.append(point(top, 6.6) + "D01*")
            arc("G02", top, 5, 0, -.8)
    path = folder / "panel.gm1"
    path.write_text("\n".join(lines + ["M02*", ""]))
    # Read back arcs as line strings. Require closed, disjoint cutouts and
    # verify the narrow tab sections independently of the preview drawing.
    objs = gerber.GerberFile.open(path).objects
    count = 2 * len(panel.units)
    require(len(objs) == 4 + 12 * count, "Unexpected profile")
    outer = sh.box(0, 0, w, h)
    outline = sh.union_all([sh.LineString([(o.x1, o.y1), (o.x2, o.y2)]) for o in objs[:4]])
    require(outer.boundary.equals(outline), "Panel size or outer frame")
    polygons = []
    for i in range(4, len(objs), 12):
        points = []
        for obj in objs[i:i+12]:
            require(not points or sh.Point(points[-1]).distance(sh.Point(obj.x1, obj.y1)) < 1e-5, "Open path")
            if hasattr(obj, "approximate"):
                points.extend((p.x1, p.y1) for p in obj.approximate(max_error=.001))
            points.append((obj.x2, obj.y2))
        require(sh.Point(points[-1]).distance(sh.Point(objs[i].x1, objs[i].y1)) < 1e-5, "Open slot")
        poly = sh.Polygon(points)
        require(poly.is_valid, "Invalid slot")
        polygons.append(poly)
    slots = sh.union_all(polygons)
    margin = outer.boundary.distance(slots)
    require(outer.contains(slots) and len(slots.geoms) == count and margin >= 4.999, "Rails")
    for x, y in panel.fids + panel.tools:
        require(outer.contains(sh.Point(x, y).buffer(1.5)) and slots.distance(sh.Point(x, y)) >= 1.5,
                "Rail marker or tooling hole too close to a cut")
    for _, cx, cy in panel.units:
        for a, b in TABS:
            mid = cy + b
            test = sh.LineString([(cx+a-4, mid), (cx+a+4, mid)])
            require(abs(test.difference(slots).length - 5.2) < .005, "Tab width")
    require(all(slots.distance(sh.Point(p)) > .69 for p in panel.bites), "Bite touches route")
    print(f"{count} closed routed slots, {count} support necks, 3 fiducials, 3 tooling holes, "
          f"{margin:.2f} mm minimum rail")


def drills(source, folder, panel):
    text = next(source.glob("*.drl")).read_text()
    require(re.findall(r"^T\d+C[.0-9]+$", text, re.M) == ["T1C0.300"], "Review drill table")
    via = text.split("\nT1\n")[1]

    def repeat_hits(s):
        return [(cx+float(x)-100, cy+float(y)+100) for _, cx, cy in panel.units
                for x, y in re.findall(r"X([.\d]+)Y([-\d.]+)", s)]

    for kind, groups in [("PTH", [(.3, repeat_hits(via))]),
                         ("NPTH", [(.6, panel.bites), (1.152, panel.tools)])]:
        path = folder / f"panel-{kind}.drl"
        with path.open("w") as f:
            f.write("M48\nFMAT,2\nMETRIC\n")
            for i, (d, _) in enumerate(groups, 1):
                f.write(f"T{i}C{d:.3f}\n")
            f.write("%\nG05\n")
            for i, (_, pts) in enumerate(groups, 1):
                f.write(f"T{i}\n")
                for x, y in pts:
                    f.write(f"X{x:.5f}Y{y:.5f}\n")
            f.write("M30\n")
        holes = gerber.ExcellonFile.open(path, plated=kind == "PTH").objects
        actual = {(round(h.x, 5), round(h.y, 5), h.aperture.diameter) for h in holes}
        n = len(panel.units)
        require(len(holes) == (77 * n if kind == "PTH" else 10 * n + 3) and len(holes) == len(actual)
                and actual == {(round(x, 5), round(y, 5), d) for d, pts in groups for x, y in pts},
                f"{kind} count or positions")
        print(f"{kind}: {len(actual)} holes")


def placements(folder, panel):
    with (FAB / "rev2-cpl.csv").open() as f:
        positions = list(csv.DictReader(f))
    with (FAB / "rev2-jlc-bom.csv").open() as f:
        bom = list(csv.DictReader(f))
    cpl = []
    for suffix, cx, cy in panel.units:
        for p in positions:
            x, y = cx + float(p["Mid X"]) - 100, cy + float(p["Mid Y"]) + 100
            require(abs(x - cx) < 24 and abs(y - cy) < 5, "Placement outside circuit")
            cpl.append(dict(p, Designator=f"{p['Designator']}{suffix}",
                            **{"Mid X": f"{x:.5f}", "Mid Y": f"{y:.5f}"}))
    for row in bom:
        refs = row["Designator"].split(", ")
        row["Designator"] = ",".join(f"{r}{suffix}" for suffix, _, _ in panel.units for r in refs)
    placed = {p["Designator"] for p in cpl}
    refs = [r for row in bom for r in row["Designator"].split(",")]
    require(len(placed) == len(cpl) == len(refs) == 40 * len(panel.units) and placed == set(refs),
            "Mismatched panel BOM")
    pads = gerber.GerberFile.open(folder / "panel.gtp").objects
    refs = {pad.attrs[".C"][0] for pad in pads}
    manual = {f"TH1{suffix}" for suffix, _, _ in panel.units}
    require(manual <= placed and refs == placed - manual and len(pads) == 120 * len(panel.units),
            "Paste / CPL mismatch or TH1 on stencil")
    for filename, rows in [("panel-cpl.csv", cpl), ("panel-bom.csv", bom)]:
        with (folder / filename).open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    print(f"{len(cpl)} matched placements per panel, including {len(manual)} manual TH1")


def build(source, dest, panel):
    n = len(panel.units)
    print(f"Checking {n}-up {panel.width} × {panel.height} mm")
    profile(dest, panel)
    for ext in ["gtl", "gbl", "gts", "gbs", "gtp", "gto", "gbo"]:
        repeat(next(source.glob("*." + ext)), dest / ("panel." + ext), panel)
    drills(source, dest, panel)
    placements(dest, panel)
    (dest / "REVIEW-ONLY.txt").write_text(
        f"Rev 2B, {n}-up {panel.width} x {panel.height} mm panel. CAM review only. No authorization to produce.\n"
        "BOM and CPL describe one complete panel. Do not multiply the placements again.\n"
        "CPL in mm from the panel lower left, Y up, component side. Confirm rotations and polarity.\n"
        "Review 0.8 mm frame stiffness, opposed tabs and fixture-supported flush routing.\n"
        "Use green LDI 1:1 on D1/D2. Retain Q1 copper borders, U3 SOT-563 apertures and U1 mask webs.\n"
        "Confirm tenting over the 5 U1 thermal vias and 51.6% stencil. X-ray U1, U2, U3 and Q1 on every board.\n"
        "U3 is TLV62569PDRLR C398364, DRL SOT-563, pin 1 at lower right on component face. Check rotation.\n"
        "TH1 (C5439706) requires manual lap soldering on top after reflow, no paste and no auto-placement.\n"
        "Use insulated leads with 1.2 mm nominal overlap on the two 1.00 x 1.40 mm lands, 2 mm pitch.\n"
        "Keep solder at least 5 mm from the bead. Verify fillets before staking both leads to the board.\n"
        "Limit termination height to 0.75 mm. Secure the remote bead for transit. Quote hand work separately.\n"
        f"Single PCB SHA256 {hashlib.sha256(PCB.read_bytes()).hexdigest()}\n")
    archive = HERE / "build" / panel.archive
    archive.parent.mkdir(exist_ok=True)
    with ZipFile(archive, "w", compression=ZIP_DEFLATED) as z:
        for file in sorted(dest.iterdir()):
            z.write(file, file.name)
    print(archive)


def main(source):
    plot(source)
    assembly_lists(source)
    subprocess.run(["kicad-cli", "pcb", "export", "gerbers", "--layers",
                    "F.Silkscreen,B.Silkscreen", "-o", str(source), str(PCB)],
                   check=True, stdout=subprocess.DEVNULL)
    for panel in (PROTOTYPE, ARRAY):
        with tempfile.TemporaryDirectory() as dest:
            build(source, Path(dest), panel)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as src:
        main(Path(src))
