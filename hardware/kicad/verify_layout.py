#!/usr/bin/env python3
"""Check xbox-pack.kicad_pcb against the cell geometry and the atopile netlist. Run with KiCad's Python."""
from collections import Counter
import json
import math
import sys

import pcbnew

from generate_schematic import HERE, read_atopile

MARGIN = 0.25  # mm between a part's top and the largest allowed cell
BODY = {  # footprint: (length along pads, width, maximum height), datasheet maxima or the case-size standard
    # MF52 p. 2 A1. This bound covers only the formed, insulated leads
    # at the termination. The bead must be mounted remotely on the cell.
    "MF52A_HandLap_P2.00mm": (3.0, 1.4, 0.75),
    "R_UNI_ROYAL_0603": (1.70, 0.90, 0.55),
    "R_0402_1005Metric": (1.1, 0.6, 0.4), "C_0402_1005Metric": (1.1, 0.6, 0.55), "C_0603_1608Metric": (1.7, 0.9, 0.9),
    "D_MDD_SOD323": (2.8, 1.45, 1.10),  # MDD B5817WS p. 1 including leads
    "C_Murata_GRM31_1206": (3.5, 1.9, 1.9),
    "Texas_DMS_VSON-8_3.3x3.3mm_P0.65mm": (3.4, 3.4, 0.8),
    "R_Vishay_WSL2512_7mR-500mR": (6.604, 3.434, 0.889),
    "C_0805_2012Metric": (2.2, 1.45, 1.45), "Fuse_0402_1005Metric": (1.1, 0.6, 0.56),
    "L_STC201610": (2.2, 1.8, 1.0), "Nexperia_SOD882": (1.02, 0.62, 0.50),
    "WSON-6_1.5x1.5mm_P0.5mm": (1.6, 1.6, 0.8), "Texas_DRL0006A_SOT-563_1.6x1.6mm_P0.5mm": (1.7, 1.7, 0.6),
    "Texas_RGE0024H_VQFN-24-1EP_4x4mm_P0.5mm_EP2.7x2.7mm": (4.1, 4.1, 1.0),
}
BARE = ("TestPoint", "SolderJumper")  # copper only
geo = json.loads((HERE.parents[1] / "blender/params.json").read_text())


def headroom(y):
    """Distance from the board surface to the nearest cell at |y| from the centre line."""
    r, d = geo["D"] / 2, geo["sep"] / 2 - abs(y)
    return geo["h"] - math.sqrt(r * r - d * d) if abs(d) < r else geo["h"]


b = pcbnew.LoadBoard(str(HERE / "xbox-pack.kicad_pcb"))
errors, tightest = [], (99, "")
for fp in b.GetFootprints():
    name, ref = str(fp.GetFPID().GetLibItemName()), fp.GetReference()
    if fp.GetLayer() != pcbnew.F_Cu:
        errors.append(f"{ref} is not on the cell side")
    if name.startswith(BARE):
        continue
    length, width, height = BODY[name]
    if ref == "C1":  # 10 µF CL10A106MA8NRNC, maximum, p. 1
        length, width, height = 1.8, 1.0, 1.0
    a = math.radians(fp.GetOrientationDegrees())
    half = (abs(length * math.sin(a)) + abs(width * math.cos(a))) / 2
    edge = abs(pcbnew.ToMM(fp.GetPosition().y) - 100) + half
    gap = headroom(edge) - height
    tightest = min(tightest, (gap, ref))
    if gap < MARGIN:
        errors.append(f"{ref}: {gap:.2f} mm to the cell, body edge at {edge:.2f} mm")

want = read_atopile()
have = {fp.GetReference(): fp for fp in b.GetFootprints()}
if want.keys() != have.keys():
    errors.append(f"parts differ: {sorted(want.keys() ^ have.keys())}")
count = 0
for ref in want.keys() & have.keys():
    if have[ref].GetFPIDAsString() != want[ref]["footprint"]:
        errors.append(f"{ref}: footprint {have[ref].GetFPIDAsString()} != {want[ref]['footprint']}")
    for field in ("LCSC", "MPN"):
        part_id = want[ref].get(field.lower())
        if part_id and (not have[ref].HasField(field) or have[ref].GetField(field).GetText() != part_id):
            errors.append(f"{ref}: {field} does not match atopile")
    for pad in have[ref].Pads():
        net, ato = pad.GetNetname().lstrip("/"), want[ref]["nets"].get(pad.GetNumber(), "")
        if pad.GetNumber() and not net.startswith("unconnected-"):
            count += 1
            if net != ato:
                errors.append(f"{ref}.{pad.GetNumber()}: board {net}, atopile {ato}")

# LanTu STC201610 p. 2 and Murata GRM31CR61A107MEA8L p. 26, Table 2.
# UNI-ROYAL p. 5 section 8 and Nexperia PTVS5V5D1BL pp. 2, 8–9.
for ref, pitch, size in (("R7", 1.51, (0.61, 0.80)), ("D3", 2.15, (0.7, 0.7)), ("L1", 1.30, (0.8, 1.7)), ("L2", 1.30, (0.8, 1.7)), ("C5", 3.00, (1.0, 1.7))):
    fp = have[ref]
    pads = sorted(fp.Pads(), key=lambda p: p.GetNumber())
    if [p.GetNumber() for p in pads] != ["1", "2"]:
        errors.append(f"{ref}: expected two lands")
        continue
    angle = math.radians(fp.GetOrientationDegrees())
    for pad, offset in zip(pads, (-pitch / 2, pitch / 2)):
        delta = pad.GetPosition() - fp.GetPosition()
        expected = (round(offset * math.cos(angle), 6), round(-offset * math.sin(angle), 6))
        if (pcbnew.ToMM(delta) != expected or pcbnew.ToMM(pad.GetSize()) != size
                or (pad.GetOrientationDegrees() - fp.GetOrientationDegrees()) % 180 != 0
                or not all(pad.IsOnLayer(layer) for layer in (pcbnew.F_Cu, pcbnew.F_Mask, pcbnew.F_Paste))):
            errors.append(f"{ref}.{pad.GetNumber()}: incorrect land, mask or paste")

# TLV62569P, SLVSDG1C pp. 3, 28–30. DRL0006A pin 1 faces lower
# right after the 180 degree rotation. Verify all six leads including PG.
u3 = have["U3"]
if abs(u3.GetOrientationDegrees()) != 180 or len(list(u3.Pads())) != 6:
    errors.append("U3: incorrect angle or pad count")
for i, xy in enumerate([(.74, .5), (.74, 0), (.74, -.5), (-.74, -.5), (-.74, 0), (-.74, .5)], 1):
    pad = u3.FindPadByNumber(str(i))
    if (pcbnew.ToMM(pad.GetPosition() - u3.GetPosition()) != xy
            or pcbnew.ToMM(pad.GetSize()) != (.67, .30)
            or pad.GetLocalSolderMaskMargin() not in (None, 0)
            or pad.GetLocalSolderPasteMargin() not in (None, 0)
            or set(pad.GetLayerSet().Seq()) != {pcbnew.F_Cu, pcbnew.F_Mask, pcbnew.F_Paste}):
        errors.append(f"U3.{i}: wrong SOT-563 land")

for ref in ("D1", "D2"):
    fp = have[ref]
    for number, offset in (("1", -0.35), ("2", 0.35)):
        pad = fp.FindPadByNumber(number)
        if (pcbnew.ToMM(pad.GetPosition() - fp.GetPosition()) != (offset, 0)
                or pcbnew.ToMM(pad.GetSize()) != (0.4, 0.7)
                or pad.GetLocalSolderMaskMargin() not in (None, 0)
                or not pad.IsOnLayer(pcbnew.F_Mask) or pad.IsOnLayer(pcbnew.F_Paste)):
            errors.append(f"{ref}.{number}: incorrect TVS copper or mask")
    stencil = sorted((pcbnew.ToMM(p.GetPosition() - fp.GetPosition()), pcbnew.ToMM(p.GetSize()))
                     for p in fp.Pads() if p.IsOnLayer(pcbnew.F_Paste))
    if stencil != [((x, 0), (0.3, 0.6)) for x in (-0.35, 0.35)]:
        errors.append(f"{ref}: incorrect TVS stencil")

# Multiple primitives share Q1 pin numbers. Check the two large source
# lands and their independent stencil openings, which net parity cannot see.
# TI SLPS642 pp. 10–11, mask-defined 1.66 × 1.28 mm at S1 and S2.
q1 = list(have["Q1"].Pads())
sources = {(p.GetNumber(), p.GetNetname()) for p in q1
           if pcbnew.ToMM(p.GetSize()) == (1.66, 1.28) and p.IsOnLayer(pcbnew.F_Mask)
           and p.GetLocalSolderMaskMargin() in (None, 0)}
if sources != {("8", "/CELL_N"), ("5", "/FET_S2")}:
    errors.append(f"Q1 exposed source lands or mask incorrect: {sources}")
paste = Counter(pcbnew.ToMM(p.GetSize()) for p in q1 if p.IsOnLayer(pcbnew.F_Paste))
if paste != {(0.97, 0.32): 4, (0.39, 0.32): 4, (1.52, 1.19): 2}:
    errors.append(f"Q1 stencil apertures incorrect: {paste}")

# TI SLUA271C pp. 7, 11. GND fills the entire 2.70 mm square behind
# the four solder lands. Verify that continuous copper in the Gerbers.
u1 = have["U1"]
ep = [p for p in u1.Pads() if p.GetNumber() == "25" and p.GetShape() == pcbnew.PAD_SHAPE_RECT]
lands = Counter((pcbnew.ToMM(p.GetPosition() - u1.GetPosition()), pcbnew.ToMM(p.GetSize())) for p in ep)
if (lands != Counter(((x, y), (1.09, 1.09)) for x in (-.805, .805) for y in (-.805, .805))
        or any(p.GetNetname() != "GND" or set(p.GetLayerSet().Seq()) != {pcbnew.F_Cu}
               for p in ep)):
    errors.append("U1.25: incorrect thermal lands")
# TI SLUA271C p. 11. Keep 51.6% gross paste coverage, with the
# masked web broadened at each via. Vertices are relative to U1.
profile = [(.26, .4), (.26, .606), (.35, .68), (.43, .795), (.468, .935),
           (.468, 1.065), (.43, 1.205), (.392, 1.27), (.392, 1.35)]
outline = profile + [(1.35, 1.35)] + [(y, x) for x, y in reversed(profile)]
expected = Counter(frozenset((a * x, b * y) for x, y in outline) for a in (-1, 1) for b in (-1, 1))
for layer in (pcbnew.F_Mask, pcbnew.F_Paste):
    polygons = Counter()
    for pad in u1.Pads():
        if pad.GetNumber() == "25" and pad.IsOnLayer(layer):
            if pad.GetNetname() != "GND" or not pad.IsOnLayer(pcbnew.F_Cu):
                errors.append("U1.25 aperture missing ground")
            poly = pad.GetEffectivePolygon(layer)
            if poly.OutlineCount() != 1 or poly.HasHoles():
                errors.append("U1.25: disconnected or perforated stencil or mask")
                continue
            ring = poly.Outline(0)
            polygons[frozenset(pcbnew.ToMM(ring.CPoint(i) - u1.GetPosition()) for i in range(ring.PointCount()))] += 1
    if polygons != expected:
        errors.append(f"U1.25: incorrect {b.GetLayerName(layer)} openings")

# MF52A103F3950 pp. 1–2 A1. Remote bead. Manually solder the parallel
# lead ends flat to the component face after reflow, then stake both.
th = have["TH1"]
for pin, x in (("1", -1.0), ("2", 1.0)):
    p = th.FindPadByNumber(pin)
    if (pcbnew.ToMM(p.GetPosition() - th.GetPosition()) != (x, 0.0)
            or pcbnew.ToMM(p.GetDrillSize()) != (0.0, 0.0)
            or pcbnew.ToMM(p.GetSize()) != (1.00, 1.40)
            or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD
            or set(p.GetLayerSet().Seq()) != {pcbnew.F_Cu, pcbnew.F_Mask}):
        errors.append(f"TH1.{pin}: wrong pitch or manual lead termination")

for fp in have.values():
    for q in fp.Pads():
        if q.IsOnLayer(pcbnew.B_Mask):
            errors.append(f"{fp.GetReference()}: reverse solder access requires review")

# Check all paste, including same-net drills that clearance rules cannot catch.
vias = [v for v in b.GetTracks() if v.Type() == pcbnew.PCB_VIA_T]
thermal = [v for v in vias if max(map(abs, pcbnew.ToMM(v.GetPosition() - u1.GetPosition()))) <= 1.35]
if (Counter(pcbnew.ToMM(v.GetPosition() - u1.GetPosition()) for v in thermal)
        != Counter([(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)])
        or any(v.GetNetname() != "GND" or v.GetDrillValue() != pcbnew.FromMM(0.3) for v in thermal)):
    errors.append("U1.25: expected five 0.30 mm grounded thermal vias")
for ref, fp in have.items():
    for pad in fp.Pads():
        if pad.IsOnLayer(pcbnew.F_Paste):
            for via in vias:
                if pad.GetBoundingBox().GetInflated(via.GetDrillValue() // 2).Contains(via.GetPosition()):
                    errors.append(f"{ref}.{pad.GetNumber()}: via drill overlaps paste")
        if pad.IsOnLayer(pcbnew.F_Mask):
            box = pad.GetBoundingBox()
            for via in vias:
                pt = via.GetPosition()
                dx = max(box.GetLeft() - pt.x, pt.x - box.GetRight(), 0)
                dy = max(box.GetTop() - pt.y, pt.y - box.GetBottom(), 0)
                distance, clearance = math.hypot(dx, dy), 0.10
                if ref == "U1" and pad.GetNumber() == "25":
                    distance, clearance = pad.GetEffectivePolygon(pcbnew.F_Mask).Distance(pt), 0.316
                if distance < via.GetDrillValue() / 2 + pcbnew.FromMM(clearance):
                    errors.append(f"{ref}.{pad.GetNumber()}: less than {clearance:.3f} mm from drill to mask opening")

if b.GetCopperLayerCount() != 2 or b.GetDesignSettings().GetBoardThickness() != pcbnew.FromMM(0.8):
    errors.append("expected two copper layers on a 0.80 mm board")

# Test the refilled pours independently of net continuity. Remove all drills,
# then erode by half the required width. A neck narrower than the specified
# width cuts the connection between the two test points. Positions are in mm
# relative to the board centre, as in build_board. Local pad escapes are
# checked separately by DRC and are outside these trunk width checks.
holes = pcbnew.SHAPE_POLY_SET()
precision = pcbnew.FromMM(0.001)
for item in vias + [p for fp in have.values() for p in fp.Pads() if p.GetDrillSize().x]:
    item.GetEffectiveHoleShape().TransformToPolygon(holes, precision, pcbnew.ERROR_OUTSIDE)


def check_pour(net, layer, width, points):
    copper = pcbnew.SHAPE_POLY_SET()
    for z in b.Zones():
        if z.GetNetname() == net and z.IsOnLayer(layer):
            filled = pcbnew.SHAPE_POLY_SET(z.GetFilledPolysList(layer))
            filled.Unfracture()
            copper.BooleanAdd(filled)
    copper.BooleanSubtract(holes)
    if copper.OutlineCount() != 1:
        errors.append(f"{net}: expected one continuous pour on {b.GetLayerName(layer)}")
        return
    copper.Deflate(pcbnew.FromMM(width / 2), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, precision)
    anchors = [pcbnew.VECTOR2I(pcbnew.FromMM(100 + x), pcbnew.FromMM(100 + y)) for x, y in points]
    if not any(all(copper.Contains(point, i) for point in anchors) for i in range(copper.OutlineCount())):
        errors.append(f"{net}: no continuous {width:.2f} mm pour between {points}")


check_pour("GND", pcbnew.B_Cu, 0.75, [(-18, -0.5), (-17, -1.5), (0, -1.5), (16.9, 1.5)])
check_pour("/VBAT", pcbnew.B_Cu, 0.75, [(-19, 4.1), (-19, -4.1), (-2, -4.2)])
check_pour("/VSYS", pcbnew.F_Cu, 0.70, [(-7.5, -1.4), (-6.32, -1.33), (-3.56, -1.48), (0, -1.25)])

print("\n".join(errors) or f"PASS: {len(have)} parts, {count} connected copper pads match atopile, "
                          f"two layers, GND/VBAT/VSYS pours OK, Q1/U1/U3/L1/L2/C5/R7/D1-D3/TH1 lands and stencil OK, "
                          f"tightest part-to-cell gap {tightest[0]:.2f} mm ({tightest[1]})")
sys.exit(bool(errors))
