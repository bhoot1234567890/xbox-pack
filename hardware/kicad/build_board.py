#!/usr/bin/env python3
"""
Build xbox-pack.kicad_pcb: outline, stackup, placement, planes and critical copper. Run with KiCad's Python.

Nets, values and part fields come from the generated schematic. Origin is the board centre, x along
the cells, contact end at negative x, y down as in KiCad. F.Cu faces the cells and carries every part.
Every net is placed here on purpose: autorouters cut the F.Cu power pours. DRC is the acceptance test.
"""
import json
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import pcbnew
from pcbnew import B_Cu, F_Cu, VECTOR2I, FromMM

HERE = Path(__file__).resolve().parent
PARTS = HERE.parent / "ato/parts"
OUT = HERE / "xbox-pack.kicad_pcb"
W, H, CX, CY = 48.0, 10.0, 100.0, 100.0

PLACE = {  # ref: (x, y, rotation)
    # Contact end: cell positives, wire pads to the contact board
    "J1": (-22.11, -3.09, 0), "J3": (-22.11, 3.09, 0), "J10": (-22.2, 0, 0),
    "F1": (-19.0, -3.83, 0), "F2": (-19.0, 3.83, 0),
    "J6": (-18.6, -1.75, 0), "J7": (-18.62, 1.76, 0),
    "J5": (-15.68, 1.77, 0), "D1": (-15.5, 0.10, 0), "D2": (-15.5, -1.02, 0),
    "J9": (-5.32, 3.88, 0), "J8": (-13.1, 3.88, 0),
    "JP1": (-10.87, 3.88, 180), "JP2": (-7.65, 3.88, 0), "R4": (-8.6, -4.00, 180), "R5": (-8.6, -2.62, 180),
    # TLV62569P: SW faces L2, VIN and GND face C8. FB senses at the output.
    "C9": (-13.5, 0, 270), "L2": (-11.18, -.70, 180), "C8": (-6.32, -.35, 270), "U3": (-8.60, -.20, 180),
    "R9": (-6.42, 2.02, 0), "R8": (-8.37, 1.32, 0),
    # Charger: SW, SYS and IN side towards the buck
    "C5": (-3.56, .02, 270), "L1": (-1.3, 0, 90), "U1": (2.6, 0, 180),
    "C1": (-1.65, 2.97, 180), "C2": (1.665, 3.553, 270), "C3": (3.22, 3.56, 270), "C4": (4.23, 3.585, 270),
    "C6": (-1.65, -2.93, 180), "R1": (2.32, -3.565, 90), "R3": (3.375, -3.569, 90), "R2": (5.3, -3.57, 270),
    "TH1": (7.28, 3.12, 0), "TP1": (7.43, -3.9, 0),
    # Protection and cell negatives
    "D3": (6.98, -0.93, 90), "R6": (6.91, 1.36, 0),
    "C13": (8.97, -1.04, 90), "C7": (10.94, -1.04, 90), "U2": (13.24, -2.07, 180),
    "R12": (15.20, -1.56, 270), "R14": (13.50, -0.545, 180),
    "R16": (12.17, -4.00, 180), "R15": (14.18, -3.8, 0),
    "R7": (11.46, 1.40, 0), "R13": (9.08, 1.28, 180),
    "C11": (10.39, 3.10, 270), "C12": (11.38, 3.20, 270), "C14": (12.37, 3.10, 270),
    "Q1": (17.85, -1.99, 0), "R11": (16.66, 1.91, 180), "J2": (22.14, -3.09, 0), "J4": (22.11, 3.09, 0),
}

LEGEND = {  # back side, under each wire pad
    "J1": "C1+", "J3": "C2+", "J2": "C1-", "J4": "C2-", "J6": "AA+", "J7": "AA-", "J5": "5V",
    "J8": "SCL", "J9": "SDA", "J10": "PNC", "TP1": "ST",
}

CLASSES = {"Default": (0.15, 0.2), "Power": (0.15, 0.4)}  # clearance, track
POWER = ["/VBAT", "/VSYS", "/AA_3V0", "/CTRL_5V", "/CELL_N", "/CELL1_P", "/CELL2_P", "/FET_MID", "/FET_S2",
         "/BUCK_SW", "/CHG_SW", "/CHG_PMID"]
VIA, DRILL = 0.6, 0.3


def pt(x, y):
    return VECTOR2I(FromMM(CX + x), FromMM(CY + y))


def netlist():
    out = Path(tempfile.mkdtemp()) / "net.xml"
    subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml", "-o", out,
                    HERE / "xbox-pack.kicad_sch"], check=True, capture_output=True)
    return ET.parse(out).getroot()


def write_project():
    pro = HERE / "xbox-pack.kicad_pro"
    data = json.loads(pro.read_text())
    data.setdefault("board", {}).setdefault("design_settings", {})["rules"] = {
        "min_clearance": 0.127, "min_track_width": 0.127, "min_via_diameter": 0.6, "min_through_hole_diameter": 0.3,
        "min_via_annular_width": 0.15, "min_copper_edge_clearance": 0.3, "min_hole_to_hole": 0.5,
        "min_hole_clearance": 0.2, "min_text_height": 1.0, "min_text_thickness": 0.15, "min_silk_clearance": 0.15,
        "min_resolved_spokes": 1,
    }
    data["net_settings"] = {
        "classes": [{"name": n, "clearance": c, "track_width": t, "via_diameter": VIA, "via_drill": DRILL,
                     "priority": 2147483647 if n == "Default" else i}
                    for i, (n, (c, t)) in enumerate(CLASSES.items())],
        "meta": {"version": 4},
        "netclass_assignments": None,
        "netclass_patterns": [{"netclass": "Power", "pattern": n} for n in POWER],
    }
    pro.write_text(json.dumps(data, indent=2) + "\n")


class Builder:
    def __init__(self):
        self.b = pcbnew.NewBoard(str(OUT))
        self.nets = {}

    def net(self, name):
        if name not in self.nets:
            self.nets[name] = pcbnew.NETINFO_ITEM(self.b, name)
            self.b.Add(self.nets[name])
        return self.nets[name]

    def outline(self, r=0.5):
        x, y = W / 2, H / 2
        for a, b in [((-x + r, -y), (x - r, -y)), ((x, -y + r), (x, y - r)), ((x - r, y), (-x + r, y)), ((-x, y - r), (-x, -y + r))]:
            s = pcbnew.PCB_SHAPE(self.b, pcbnew.SHAPE_T_SEGMENT)
            s.SetStart(pt(*a)), s.SetEnd(pt(*b))
            self.edge(s)
        k = r * (1 - 2 ** -0.5)
        for sx, sy in [(1, 1), (1, -1), (-1, 1), (-1, -1)]:
            s = pcbnew.PCB_SHAPE(self.b, pcbnew.SHAPE_T_ARC)
            s.SetArcGeometry(pt(sx * (x - r), sy * y), pt(sx * (x - k), sy * (y - k)), pt(sx * x, sy * (y - r)))
            self.edge(s)

    def edge(self, s):
        s.SetLayer(pcbnew.Edge_Cuts), s.SetWidth(FromMM(0.1))
        self.b.Add(s)

    def parts(self, root):
        pads = {(n.get("ref"), n.get("pin")): net.get("name") for net in root.iter("net") for n in net.iter("node")}
        refs = {c.get("ref"): c for c in root.iter("comp")}
        if refs.keys() != PLACE.keys():
            sys.exit(f"placement and schematic differ: {sorted(refs.keys() ^ PLACE.keys())}")
        for ref, comp in refs.items():
            lib, name = comp.findtext("footprint").split(":")
            fp = pcbnew.FootprintLoad(str(PARTS / lib), name)
            fp.SetFPID(pcbnew.LIB_ID(lib, name))
            fp.SetReference(ref), fp.SetValue(comp.findtext("value") or "")
            fp.SetPath(pcbnew.KIID_PATH("/" + comp.findtext("tstamps")))
            for f in comp.iter("field"):
                if f.get("name") in ("MPN", "Manufacturer", "LCSC", "Datasheet") and f.text:
                    fp.SetField(f.get("name"), f.text)
                    fp.GetField(f.get("name")).SetVisible(False)
            # The assembly set must include the manual thermistor but exclude
            # all bare pads, test points and solder jumpers.
            fp.SetExcludedFromBOM(not fp.HasField("LCSC"))
            fp.SetExcludedFromPosFiles(not fp.HasField("LCSC"))
            fp.Reference().SetLayer(pcbnew.F_Fab), fp.Reference().SetTextSize(VECTOR2I(FromMM(0.5), FromMM(0.5)))
            fp.Reference().SetTextThickness(FromMM(0.08)), fp.Value().SetVisible(False)
            fp.Reference().SetPosition(fp.GetPosition())
            x, y, rot = PLACE[ref]
            self.b.Add(fp)
            fp.SetPosition(pt(x, y)), fp.SetOrientationDegrees(rot)
            for p in fp.Pads():
                if (ref, p.GetNumber()) in pads:
                    p.SetNet(self.net(pads[ref, p.GetNumber()]))

    def pad(self, ref, num):
        p = next(p for p in self.b.FindFootprintByReference(ref).Pads() if p.GetNumber() == str(num))
        return p, (pcbnew.ToMM(p.GetPosition().x) - CX, pcbnew.ToMM(p.GetPosition().y) - CY)

    def track(self, start, *points, w, layer=F_Cu):
        """Locked track from a pad through points; a point is (x, y) or another (ref, pad)."""
        p, at = self.pad(*start)
        self.run(p.GetNetname(), at, *[self.pad(*q)[1] if isinstance(q[0], str) else q for q in points], w=w, layer=layer)

    def run(self, net, at, *points, w, layer):
        for q in points:
            t = pcbnew.PCB_TRACK(self.b)
            t.SetStart(pt(*at)), t.SetEnd(pt(*q)), t.SetWidth(FromMM(w)), t.SetLayer(layer)
            t.SetNet(self.net(net)), t.SetLocked(True)
            self.b.Add(t)
            at = q

    def vias(self, net, *points):
        for q in points:
            v = pcbnew.PCB_VIA(self.b)
            v.SetPosition(pt(*q)), v.SetWidth(FromMM(VIA)), v.SetDrill(FromMM(DRILL))
            v.SetNet(self.net(net)), v.SetLocked(True)
            self.b.Add(v)

    def zone(self, net, layers, poly, prio=0, solid=False):
        z = pcbnew.ZONE(self.b)
        ls = pcbnew.LSET()
        for layer in layers:
            ls.AddLayer(layer)
        z.SetLayerSet(ls), z.SetNet(self.net(net)), z.SetAssignedPriority(prio)
        if len(poly) == 2:
            (x0, y0), (x1, y1) = poly
            poly = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        z.Outline().NewOutline()
        for q in poly:
            z.Outline().Append(pt(*q))
        # Preserve the source mask borders at Q1 while giving the
        # ordinary component-side pours extra mask-registration room.
        gap = .17 if F_Cu in layers and net not in ("/CELL_N", "/FET_S2") else .15
        z.SetLocalClearance(FromMM(gap)), z.SetMinThickness(FromMM(0.15))
        z.SetThermalReliefGap(FromMM(0.20)), z.SetThermalReliefSpokeWidth(FromMM(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if solid else pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        self.b.Add(z)

    def legend(self):
        for ref, text in LEGEND.items():
            x, y = PLACE[ref][:2]
            x += {"J9": -0.65, "J8": 0.85, "TP1": -0.08,
                  "J1": 0.42, "J3": 0.42, "J2": -0.42, "J4": -0.42, "J10": 0.55}.get(ref, 0)
            self.text(text, x, y, width=1.0)
        self.text("XBOX REV2B", 14.1, -0.40, width=1.0)
        self.text("CELLS ON FRONT", 10.0, -1.95, width=1.0)
        # D3 cathode bar (MDD B5817WS p. 1) and pin-one dots.
        for a, b in [((6.12, 0.778), (7.78, 0.778)), ((5.23, 1.43), (5.35, 1.43)),
                     ((14.48, -1.51), (14.59, -1.51)), ((-7.44, 0.77), (-7.36, 0.77)),
                     ((15.81, -3.50), (15.90, -3.50))]:
            mark = pcbnew.PCB_SHAPE(self.b, pcbnew.SHAPE_T_SEGMENT)
            mark.SetStart(pt(*a)), mark.SetEnd(pt(*b))
            mark.SetWidth(FromMM(0.16)), mark.SetLayer(pcbnew.F_SilkS)
            self.b.Add(mark)

    def text(self, text, x, y, width):
        t = pcbnew.PCB_TEXT(self.b)
        t.SetText(text), t.SetPosition(pt(x, y)), t.SetLayer(pcbnew.B_SilkS), t.SetMirrored(True)
        t.SetTextSize(VECTOR2I(FromMM(width), FromMM(1.0))), t.SetTextThickness(FromMM(0.15))
        self.b.Add(t)


def critical_copper(c):
    # Balance reflow on the large local bypass parts by also joining
    # their return terminals directly to the plane.
    for ref in ("C1", "C5", "C6", "C8", "C9"):
        c.pad(ref, 2)[0].SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)

    e = 4.68  # routed edge, 0.32 mm copper setback
    # Recess both faces to 0.60 mm at the panel supports.
    top = [(-16.2, -e), (-16.2, -4.4), (-10.9, -4.4), (-10.9, -e)]
    bottom = [(17.95, e), (17.95, 4.4), (12.65, 4.4), (12.65, e)]
    # B.Cu is the main return. Keep both local switching loops on F.Cu.
    # No ground on the cell side near J1 and J3: a stray tab there would short a cell ahead of its fuse
    # Leave R7's sense track out of the load-carrying top pour until R11.
    c.zone("GND", [F_Cu], [(-20.4, -e), *top, (17.2, -e), (17.2, -0.5), (12.96, -0.5),
                          (12.96, 0.87), (11.8, 0.87), (11.8, 2.1), (12.96, 2.1), (12.96, 4.4), *bottom[2:], (-20.4, e)])
    for ref in ("J1", "J3"):
        c.pad(ref, 1)[0].SetLocalClearance(FromMM(0.8))
    c.zone("GND", [B_Cu], [(-23.68, -e), *top, (23.68, -e), (23.68, e), *bottom, (-23.68, e)])

    # After the two fuses, connect their vias around the contact end on the rear.
    # Keep VBAT away from return paths in centre of board.
    c.zone("/VBAT", [B_Cu], [
        (-21.85, -e), *top, (9.55, -e), (9.55, -3.36), (8.65, -3.36), (8.65, -3.12),
        (7.0, -3.12), (5.45, -4.29), (2.15, -4.29), (1.3, -3.12), (-4.65, -2.9),
        (-11.1, -2.38), (-18.25, -2.38), (-18.25, -1.0), (-20.6, -1.0),
        (-20.6, 3.43), (-16.55, 3.43), (-16.55, e), (-21.85, e)
    ], 1, True)
    # Local return on the cell side of the MOSFETs.
    c.zone("/CELL_N", [B_Cu], [(18.8, -e), (23.68, e)], 1, True)
    # Keep SYS on the component side. Feed C8 and VIN from C5 directly.
    c.zone("/VSYS", [F_Cu], [
        (-8.2, -2.0), (-4.76, -2.0), (-4.76, -2.10), (-1.4, -2.10),
        (0.9, -2.2), (0.9, -1.45), (1.1, -1.45), (1.1, -0.5),
        (-3.40, -0.5), (-3.90, 0.0), (-4.32, 0.0), (-4.56, -0.50), (-8.2, -0.50)
    ], 3, True)
    c.vias("GND", (-3.38, -2.45), (4.19, -3.85))
    c.track(("R3", 2), (4.19, -3.85), w=0.25)

    # Cell positives through one fuse each to VBAT
    for ref, fuse, s in (("J1", "F1", -1), ("J3", "F2", 1)):
        # Equal-width approaches to the two 0402 lands prevent a large
        # copper shoulder on only one end. Keep the wider tab run.
        c.track((ref, 1), (-21.3, s * 3.83), w=0.80)
        c.track((fuse, 1), (-21.3, s * 3.83), w=0.55)
        c.track((fuse, 2), (-16.9, s * 3.83), w=0.55)
        c.vias("/VBAT", (-17.7, s * 3.83), (-16.9, s * 3.83))

    # 5 V: wire pad, ESD, then the back layer to the charger input capacitor
    c.zone("/CTRL_5V", [F_Cu], [(-16.8, 0.0), (-13.7, 3.65)], 2, True)
    # Move 5 V toward the edge at the I2C crossing to widen the rear ground return.
    left = PLACE["C9"][0] + 0.16
    right = PLACE["C8"][0] + 0.45
    base, shift = 2.85, 0.36
    c.run("/CTRL_5V", (-17.15, base), (left, base), w=1.0, layer=B_Cu)
    c.run("/CTRL_5V", (left, base), (left + shift, base + shift), (-11.75, 3.21), (-11.16, 3.80), (-8.86, 3.80), (-8.27, 3.21), (right - shift, base + shift), (right, base), w=0.72, layer=B_Cu)
    c.run("/CTRL_5V", (right, base), (0.04, 2.95), w=1.0, layer=B_Cu)
    c.run("/CTRL_5V", (0.04, 2.95), (0.84, 3.12), w=0.80, layer=B_Cu)
    c.vias("/CTRL_5V", (-14.12, 2.30), (-14.32, 3.08), (-17.15, 2.85), (0.04, 2.95), (0.84, 3.12))
    c.track(("D1", 1), ("J5", 1), w=0.4)
    c.track(("J5", 1), (-17.15, 2.85), w=0.5)
    c.zone("/CTRL_5V", [F_Cu], [(-1.4, 2.5), (1.15, 4.1)], 2, True)
    # Exit IN before the turn toward C1, clear of the adjacent PMID land.
    c.track(("U1", 19), (1.20, 2.65), (0.84, 2.95), ("C1", 1), w=0.21)

    # Charger power stage
    c.track(("C2", 1), (1.85, 2.9), ("U1", 20), w=0.25)
    c.zone("/CHG_SW", [F_Cu], [(-2.1, 0.55), (1.1, 1.65)], 3, True)
    c.vias("/CHG_SW", (-0.19, 1.55), (2.44, 4.02))  # short bootstrap return
    c.track(("C3", 2), (2.44, 4.02), w=0.45)
    c.run("/CHG_SW", (2.44, 4.02), (2.44, 2.55), (0.73, 1.55), (-0.19, 1.55), w=0.3, layer=B_Cu)
    c.track(("U1", 21), (2.35, 2.65), ("C3", 1), w=0.2)
    c.track(("U1", 24), (3.80, 2.64), ("C4", 1), w=0.2)
    c.track(("U1", 10), ("R1", 1), w=0.2)
    c.track(("U1", 9), (2.85, -2.65), ("R3", 1), w=0.2)
    c.zone("/VBAT", [F_Cu], [(-1.4, -4.4), (1.75, -4.4), (1.75, -3.0), (2.0, -2.4), (2.0, -1.6), (1.1, -1.6), (1.1, -2.4), (-1.4, -2.4)], 3, True)
    c.vias("/VBAT", (-0.7, -4.05), (0.1, -4.05), (0.9, -4.05))
    # U1 exposed pad, TI SLUSBA1H p. 43 and SLUA271C pp. 7, 11.
    # Return directly from PGND and grounded straps into solid local plane.
    x, y = PLACE["U1"][:2]
    c.vias("GND", (x, y), (x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))
    c.vias("GND", (-4.25, 0.51), (-3.45, 0.49), (-2.65, 0.51), (0.83, 4.04), (4.99, 3.73))
    c.track(("C5", 2), (-3.45, 0.49), w=0.62)

    # TI SLVSDG1C pp. 3, 13 and 29–30. DRL pads 3 and 5 share VIN.
    c.track(("U3", 4), ("L2", 1), w=.28)
    c.zone("/BUCK_SW", [F_Cu], [(-10.97, -1.59), (-10.07, .19)], 3, True)
    c.track(("U3", 5), (-8.60, -.20), (-8.60, -.70), ("U3", 3), w=.20)
    c.track(("U3", 2), (-7.12, -.20), ("C8", 2), w=.28)
    c.vias("GND", (-5.12, .10), (-5.12, .94), (-5.12, 1.82))
    c.zone("/AA_3V0", [F_Cu], [(-20.0, -3.3), (-17.2, -4.4), (-13.4, -4.4), (-11.3, -2.0), (-11.3, 0.8), (-12.15, 0.8), (-12.15, -0.25),
                               (-14.4, -0.25), (-14.4, -1.5), (-15.55, -1.5), (-15.55, -0.6), (-17.0, -0.6), (-17.0, -0.4), (-20.0, -0.4)], 3, True)
    c.track(("D2", 2), (-14.54, -0.6), (-14.47, -0.02), w=0.3)
    c.track(("D1", 2), (-14.47, -0.02), w=0.3)
    c.vias("GND", (-13.0, 1.95), (-12.2, 1.95), (-14.47, -0.02))

    # Keep the FB tap out of the switching loop. PG is unused.
    c.track(("U3", 1), ("R8", 2), w=.20)
    c.track(("R8", 2), ("R9", 1), w=.20)
    c.track(("R9", 2), (-5.12, 1.82), w=.20)
    c.track(("R8", 1), (-9.52, 1.32), (-9.92, .92), (-11.83, .92), ("L2", 2), w=.2)
    c.track(("R5", 2), (-9.89, -3.40), (-13.1, -3.40), w=.20)

    # AA- pad: vias around it, not in the hand-soldered copper
    c.vias("GND", (-19.4, 0.06), (-18.6, 0.2), (-17.8, 0.2), (-17.15, 0.98), (-17.15, 1.78), (-20.1, 0.5), (-16.98, 0.18))

    # Protection. Two drain lands, two separate exposed sources per SLPS642
    # pp. 9-11. Both gate drives stay on top. No via under a Q1 or R11 land.
    # The two adjacent drain pads are a common high-current node.
    # Two parallel bridges stay within the land edges at both ends.
    a, b = (c.pad("Q1", pin) for pin in (2, 3))
    for dx in (-0.29, 0.29):
        c.run(a[0].GetNetname(), (a[1][0] + dx, a[1][1]), (b[1][0] + dx, b[1][1]), w=0.40, layer=F_Cu)
    c.track(("U2", 3), (14.49, -2.57), ("Q1", 1), w=0.2)
    c.track(("U2", 2), (14.48, -2.07), ("R12", 1), w=0.2)
    c.track(("R12", 2), ("Q1", 4), w=0.2)
    c.track(("R15", 1), ("R16", 1), w=0.2)
    c.track(("R15", 1), ("U2", 3), w=0.2)
    c.track(("R15", 2), (15.46, -3.8), w=0.2)
    c.vias("/CELL_N", (15.46, -3.8))
    c.track(("R16", 2), (11.69, -3.24), (11.96, -2.84), (11.96, -2.07), ("U2", 5), w=0.2)
    c.run("/PROT_COUT", (14.48, -2.07), (14.48, -1.12), (14.01, -0.545), w=0.2, layer=F_Cu)
    # TI SLPS642 p.10: both source groups use the plane as metal
    # under the mask. Check the full copper border in plotted Gerbers.
    c.zone("/CELL_N", [F_Cu], [(17.35, -e), (23.68, -e), (23.68, e), (20.53, e),
                                (20.53, -2.045), (17.35, -2.045)], 3, True)
    c.vias("/CELL_N", (20.175, -3.8), (20.175, -3.0), (20.175, -2.2),
           (20.85, -0.8), (20.85, 0), (20.85, 0.8), (21.65, 0))
    # The ONLY return from S2 to system ground is through R11.
    c.zone("/FET_S2", [F_Cu], [(17.35, -1.89), (20.3, 3.8)], 3, True)
    c.zone("GND", [F_Cu], [(12.96, -0.35), (17.2, 4.4)], 2, True)
    c.vias("GND", *[(x, y) for x in (15.10, 15.90) for y in (0.45, 1.3, 2.15, 3.0)],
           (16.70, 0.45), (16.70, 2.55), (16.70, 3.45))
    c.track(("R7", 2), (13.465, 1.40), ("R11", 2), w=0.2)
    c.track(("R7", 1), (11.35, 0.76), (11.72, 0.76), (11.92, 0.56), (11.93, 0.10), (12.42, -0.57), (12.42, -1.10), ("U2", 6), w=0.2)
    c.track(("R7", 1), ("R13", 1), w=0.2)
    c.track(("R13", 2), (8.57, 1.93), (9.68, 2.08), ("C11", 1), ("C12", 1), ("C14", 1), w=0.2)
    c.track(("C11", 2), ("C12", 2), ("C14", 2), w=0.2)
    c.vias("/VM_FILTER", (12.49, 0.53), (11.46, 1.93))
    c.track(("C12", 1), (11.46, 1.93), w=0.2)
    c.track(("R14", 2), (12.49, 0.53), w=0.2)
    c.run("/VM_FILTER", (12.49, 0.53), (11.46, 1.61), (11.46, 1.93), w=0.2, layer=B_Cu)
    c.track(("C7", 1), (11.96, -1.075), (11.96, -2.07), w=0.20)
    c.track(("D3", 1), (7.81, 0.145), ("C13", 1), ("C7", 1), w=0.45)
    c.track(("R6", 2), (7.69, 0.62), (7.69, 0.145), w=0.2)
    # Separate VBAT sense feed after both fuses. D3 cathode faces the BAT filter.
    c.vias("/VBAT", (8.68, -3.91))
    c.track(("D3", 2), (7.66, -2.005), (7.92, -2.465), (8.68, -3.20), (8.68, -3.91), w=0.3)
    c.track(("R6", 1), (6.17, 0.76), (6.17, -2.005), ("D3", 2), w=0.2)
    # VSS pickup at S1 stays outside the high-current path from the cell tabs.
    c.track(("C13", 2), ("C7", 2), w=0.4)
    c.track(("U2", 4), (12.665, -3.18), w=0.2)
    c.vias("/CELL_N", (12.665, -3.18))
    c.run("/CELL_N", (12.665, -3.18), (12.665, -3.8), w=0.2, layer=B_Cu)
    c.vias("/CELL_N", (10.38, -2.99), (17.95, -4.05), (9.56, 3.41))
    c.track(("C7", 2), (10.38, -2.99), w=0.2)
    c.track(("C11", 2), (9.56, 3.41), w=0.48)
    c.run("/CELL_N", (9.56, 3.41), (10.38, 2.89), (10.38, -2.99),
          (11.19, -3.8), (15.46, -3.8), (15.63, -4.05), (17.95, -4.05), w=0.2, layer=B_Cu)

    # Tie the shield beside the buck to the rear plane.
    c.vias("GND", (-9.70, -1.82))
    # I2C: over the charger on the back, past the pull-ups, down behind L2 to the isolation jumpers
    c.vias("/CHG_SCL", (5.47, -1.45), (-7.0, -3.455), (-10.45, 1.93))
    c.vias("/CHG_SDA", (5.47, -0.65), (-7.0, -2.34), (-9.55, 1.93))
    c.track(("U1", 6), (5.26, -1.25), (5.47, -1.45), w=0.2)
    c.track(("U1", 5), (5.25, -0.75), (5.47, -0.65), w=0.2)
    c.run("/CHG_SCL", (5.47, -1.45), (5.47, -1.91), (3.94, -3.33), (1.0, -3.40), (-7.0, -3.455), (-7.54, -3.22), (-10.65, -2.98), (-11.65, -1.98), (-11.65, 0.86), (-10.45, 1.93), w=0.2, layer=B_Cu)
    c.run("/CHG_SDA", (5.47, -0.65), (5.10, -0.82), (3.79, -2.93), (0.7, -3.05), (-6.2, -3.015), (-7.0, -2.34), (-10.20, -2.45), (-10.95, -1.70), (-10.95, 0.86), (-10.30, 1.18), (-9.55, 1.93), w=0.2, layer=B_Cu)
    c.track(("R4", 1), (-7.0, -3.455), w=0.2)
    c.track(("R5", 1), (-7.0, -2.34), w=0.2)
    c.track(("R4", 2), ("R5", 2), w=0.2)
    c.track(("JP1", 1), (-10.45, 1.93), w=0.2)
    c.track(("JP2", 1), (-8.30, 2.61), (-9.55, 1.93), w=0.2)
    c.track(("J8", 1), ("JP1", 2), w=.2)
    c.track(("J9", 1), ("JP2", 2), w=.2)

    # Charger status, thermistor and its bias
    c.track(("U1", 7), (3.85, -2.65), (4.12, -2.65), (5.48, -2.43), (6.31, -2.40), (7.0, -3.25), ("TP1", 1), w=0.2)
    c.track(("R3", 1), ("R2", 2), (6.19, -3.24), w=0.2)
    c.vias("/CHG_TS", (6.19, -3.24))
    # MF52 pp. 1–2 type A1. Keep the covered TS escape clear of the
    # hand-soldered flat lead and leave the back fully masked.
    ts_exit = (5.69, 1.94)
    c.run("/CHG_TS", (6.19, -3.24), (6.80, -2.55), (6.80, 1.71), (6.57, 1.94), ts_exit, w=0.2, layer=B_Cu)
    c.vias("/CHG_TS", ts_exit)
    c.track(("TH1", 1), ts_exit, w=0.2)
    c.vias("/CHG_LDO", (4.91, 2.6), (6.10, -4.05))
    c.track(("C4", 1), (4.91, 2.6), w=0.2)
    c.run("/CHG_LDO", (4.91, 2.6), (4.95, 1.82), (6.37, 0.40), (6.37, -2.27), (5.55, -2.90), (5.70, -3.86), (6.10, -4.05), w=0.2, layer=B_Cu)
    c.track(("R2", 1), (6.10, -4.05), w=0.2)

    # Plane stitching along the free right half
    c.vias("GND", (15.70, 4.05))


def main():
    write_project()
    c = Builder()
    c.b.SetCopperLayerCount(2)
    ds = c.b.GetDesignSettings()
    ds.SetBoardThickness(FromMM(0.8))
    c.outline()
    c.parts(netlist())
    critical_copper(c)
    c.legend()
    pcbnew.ZONE_FILLER(c.b).Fill(c.b.Zones())
    c.b.BuildConnectivity()
    pro = (HERE / "xbox-pack.kicad_pro").read_text()
    pcbnew.SaveBoard(str(OUT), c.b)
    (HERE / "xbox-pack.kicad_pro").write_text(pro)  # SaveBoard rewrites it with defaults
    print(f"{OUT.name}: {len(c.b.GetFootprints())} parts, {len(c.b.GetTracks())} locked tracks and vias, {c.b.GetAreaCount()} zones. "
          f"Initial connectivity before CLI refill: {c.b.GetConnectivity().GetUnconnectedCount(False)} open")


main()
