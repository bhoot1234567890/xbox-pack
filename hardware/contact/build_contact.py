#!/usr/bin/env python3
"""
Build contact.kicad_pcb from geometry.py. Run with KiCad's Python.

Six straight-through connections and no components, so there is no schematic: the net of every pad is
its contact name. F.Cu faces the controller and carries only the contacts; tracks and wire pads are on
B.Cu, against the carrier. Seen from the controller: KiCad x = -y, KiCad y = z of the case frame.
"""
import json
from pathlib import Path

import pcbnew
from pcbnew import B_Cu, F_Cu, VECTOR2I, FromMM

import geometry as g

HERE = Path(__file__).resolve().parent
OUT = HERE / "contact.kicad_pcb"
VIA, DRILL, TRACK, GAP = 0.5, 0.3, 0.4, 0.2


def pt(y, z):
    return VECTOR2I(FromMM(100 - y), FromMM(100 + z))


b = pcbnew.NewBoard(str(OUT))
nets = {}
for name in "A1234B":
    nets[name] = pcbnew.NETINFO_ITEM(b, f"CONTACT_{name}")
    b.Add(nets[name])


def edge(points, inner=()):
    """Closed outline with rounded corners."""
    n, r = len(points), g.R
    ends = []
    for i, p in enumerate(points):
        a, c = points[i - 1], points[(i + 1) % n]
        toward = lambda q: tuple((q[k] > p[k]) - (q[k] < p[k]) for k in (0, 1))
        u, v = toward(a), toward(c)
        start, end = [(p[0] + d[0] * r, p[1] + d[1] * r) for d in (u, v)]
        k = r * (1 - 2 ** -0.5)
        mid = (p[0] + (u[0] + v[0]) * k, p[1] + (u[1] + v[1]) * k)
        s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_ARC)
        s.SetArcGeometry(pt(*start), pt(*mid), pt(*end))
        ends.append((start, end))
        add_edge(s)
    for i in range(n):
        s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pt(*ends[i][1])), s.SetEnd(pt(*ends[(i + 1) % n][0]))
        if s.GetLength() > 1000:
            add_edge(s)


def add_edge(s):
    s.SetLayer(pcbnew.Edge_Cuts), s.SetWidth(FromMM(0.1))
    b.Add(s)


def pad(ref, net, box, layer, mask):
    y, z, w, h = box
    fp = pcbnew.FOOTPRINT(b)
    fp.SetReference(ref), fp.SetValue(""), fp.SetPosition(pt(y, z))
    fp.SetExcludedFromBOM(True), fp.SetExcludedFromPosFiles(True), fp.SetAllowMissingCourtyard(True)
    fp.Reference().SetVisible(False), fp.Value().SetVisible(False)
    p = pcbnew.PAD(fp)
    p.SetNumber("1"), p.SetAttribute(pcbnew.PAD_ATTRIB_SMD), p.SetShape(pcbnew.PAD_SHAPE_ROUNDRECT)
    p.SetSize(VECTOR2I(FromMM(w), FromMM(h))), p.SetRoundRectCornerRadius(FromMM(0.15))
    layers = pcbnew.LSET()
    layers.AddLayer(layer), layers.AddLayer(mask)  # no paste: soldered by hand, or left bare
    p.SetLayerSet(layers), p.SetPosition(pt(y, z)), p.SetNet(nets[net])
    fp.Add(p)
    b.Add(fp)
    if layer == B_Cu:
        fp.SetLayer(B_Cu)


def track(net, *points, w=TRACK):
    for p, q in zip(points, points[1:]):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(pt(*p)), t.SetEnd(pt(*q)), t.SetWidth(FromMM(w)), t.SetLayer(B_Cu), t.SetNet(nets[net])
        b.Add(t)


def via(net, *points):
    for p in points:
        v = pcbnew.PCB_VIA(b)
        v.SetPosition(pt(*p)), v.SetWidth(FromMM(VIA)), v.SetDrill(FromMM(DRILL)), v.SetNet(nets[net])
        b.Add(v)


def text(s, y, z, front, size=0.9):
    t = pcbnew.PCB_TEXT(b)
    t.SetText(s), t.SetPosition(pt(y, z)), t.SetLayer(pcbnew.F_SilkS if front else pcbnew.B_SilkS), t.SetMirrored(not front)
    t.SetTextSize(VECTOR2I(FromMM(size), FromMM(size))), t.SetTextThickness(FromMM(0.13))
    b.Add(t)


b.SetCopperLayerCount(2)
b.GetDesignSettings().SetBoardThickness(FromMM(g.T))
W, z0, z1 = g.BODY
tw, tz = g.TAB
edge([(-W, z0), (W, z0), (W, z1), (tw, z1), (tw, tz), (-tw, tz), (-tw, z1), (-W, z1)])
sw, s0, s1 = g.SLOT
edge([(-sw, s0), (sw, s0), (sw, s1), (-sw, s1)])

contacts, wires = g.contacts(), g.wires()
for n in "A1234B":
    pad(f"K{n}", n, contacts[n], F_Cu, pcbnew.F_Mask)
    pad(f"W{n}", n, wires[n], B_Cu, pcbnew.B_Mask)

lane = {"1": sw + 1.2, "2": sw + 0.4, "3": -sw - 0.4, "4": -sw - 1.2}  # past the slot, two each side
for n, x in lane.items():
    y, z, _, h = contacts[n]
    vz = z - h / 2 + g.PIN_VIA
    wy, wz = wires[n][:2]
    s = 1 if x > 0 else -1
    if n in "14":
        y = s * max(abs(y), sw + 1.0)  # keeps the via clear of the inner lane
    turn = s1 + 0.25 + abs(x - y) if n in "23" else vz  # outer pair moves to its lane first
    edge_y = wy + s * g.WIRE_PAD[0] / 2 if n in "14" else wy
    via(n, (y, vz))
    track(n, (y, vz), (y, turn), (x, turn - abs(x - y)), (x, wz + abs(x - edge_y)), (edge_y, wz), (wy, wz), w=0.4 if n in "14" else 0.3)

for n, s in (("A", 1), ("B", -1)):
    y, z, w, h = contacts[n]
    vz = z - h / 2 + 0.45
    via(n, *[(y + i * 1.1, vz) for i in (-2, -1, 0, 1, 2)])
    wy, wz = wires[n][:2]
    zone = pcbnew.ZONE(b)
    zone.SetLayer(B_Cu), zone.SetNet(nets[n])
    zone.Outline().NewOutline()
    low, high, inner = z0 + 0.3, wz + 0.45, s * (abs(lane["1"]) + 0.6)
    for p in ((wy, low), (s * (W - 0.3), low), (s * (W - 0.3), vz + 0.5), (inner, vz + 0.5), (inner, high), (wy, high)):
        zone.Outline().Append(pt(*p))
    zone.SetLocalClearance(FromMM(GAP)), zone.SetMinThickness(FromMM(0.2))
    zone.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    b.Add(zone)

text("A", 4.2, 0, True), text("B", -4.2, 0, True)
text("1", contacts["1"][0], 2.65, True), text("4", contacts["4"][0], 2.65, True)
text("XBOX CONTACT REV1", 0, -4.9, True)
if not g.MEASURED:
    text("NOT MEASURED", 0, -3.6, True)
for n, (y, z, _, _) in wires.items():
    text(n, 3.4 if y > 0 else -3.4, z, False)

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.BuildConnectivity()
pcbnew.SaveBoard(str(OUT), b)

pro = OUT.with_suffix(".kicad_pro")
data = json.loads(pro.read_text())
data["board"].setdefault("design_settings", {})["rules"] = {
    "min_clearance": 0.15, "min_track_width": 0.2, "min_via_diameter": 0.5, "min_through_hole_diameter": 0.3,
    "min_via_annular_width": 0.1, "min_copper_edge_clearance": 0.25, "min_hole_to_hole": 0.25, "min_hole_clearance": 0.2,
    "min_text_height": 0.8, "min_text_thickness": 0.12, "min_silk_clearance": 0.1,
}
pro.write_text(json.dumps(data, indent=2) + "\n")

box = b.GetBoardEdgesBoundingBox()
print(f"{OUT.name}: {pcbnew.ToMM(box.GetWidth()) - 0.1:.1f} x {pcbnew.ToMM(box.GetHeight()) - 0.1:.1f} mm, "
      f"{b.GetConnectivity().GetUnconnectedCount(False)} unrouted" + ("" if g.MEASURED else ", PLACEHOLDER contact positions"))
