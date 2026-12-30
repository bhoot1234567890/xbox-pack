#!/usr/bin/env python3
"""
Generate xbox-pack.kicad_sch from the atopile build, for ERC and schematic analysis.

Connectivity, footprints and part numbers come only from the atopile PCB and BOM.
This file adds pin types (from the datasheets), values and drawing positions.
Do not edit the schematic by hand; change hardware/ato and rerun.
"""
import csv
import re
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
ATO = HERE.parent / "ato"
KICAD_SYMBOLS = Path("/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols")
NAME = "xbox-pack"
U = 2.54
NS = uuid.UUID("6f3e4a52-0d6b-4b0e-9d53-5a4f2f0b7c11")

VALUES = {
    "C4109": "2k 1%", "C25752": "12k 1%", "C423247": "1.27M 1%", "C67558": "820k 1%", "C26082": "10M 1%",
    "C25785": "402k 1%", "C25741": "100k 1%", "C25123": "510R 1%", "C407666": "7.32k 1%",
    "C2684542": "7.32k 0.1%", "C2441158": "16.5k 0.1%",
    "C25135": "820R 1%", "C25770": "270k 1%", "C13167": "2.7k 1%", "C25744": "10k 1%",
    "C852884": "66.5k 0.1%", "C326974": "33nF 25V X7R",
    "C96446": "10uF 25V X5R", "C883598": "100uF 10V X5R", "C413486": "50mR 1% 1W",
    "C52923": "1uF 25V X5R", "C19666": "4.7uF 16V X5R", "C45783": "22uF 25V X5R",
    "C22468828": "470nH", "C22468829": "1uH", "C136321": "1A", "C5439706": "10k B3950",
}
DATASHEETS = {
    "R2": "Viking-ARG.pdf", "R3": "Viking-ARG.pdf",
    "U1": "BQ24250.pdf", "U2": "BQ29700.pdf", "U3": "TLV62569.pdf", "Q1": "CSD87313DMS.pdf",
    "R1": "UNI-ROYAL-0402.pdf", "R11": "WSL.pdf", "R6": "UNI-ROYAL-0402.pdf", "C5": "GRM31CR61A107MEA8L.pdf",
    "R12": "UNI-ROYAL-0402.pdf", "R13": "UNI-ROYAL-0402.pdf", "C11": "CL05A105KA5NQNC.pdf",
    "C1": "CL10A106MA8NRNC.pdf", "C8": "CL21A226MAQNNNE.pdf",
    "C7": "CL21A226MAQNNNE.pdf", "C9": "CL21A226MAQNNNE.pdf",
    "C13": "CL21A226MAQNNNE.pdf", "C14": "CL05A105KA5NQNC.pdf",
    "D3": "B5817WS.pdf", "C12": "CL05A105KA5NQNC.pdf",
    **{f"R{i}": "UNI-ROYAL-0402.pdf" for i in range(14, 17)},
    "D1": "PTVS5V5D1BL.pdf", "D2": "PTVS5V5D1BL.pdf", "F1": "JFC0402.pdf", "F2": "JFC0402.pdf",
    "R8": "RT0402BRD0766K5L.pdf", "R9": "Viking-ARG.pdf",
    "L1": "STC201610.pdf", "L2": "STC201610.pdf", "TH1": "MF52A103F3950.pdf",
}

# Project symbols: side -> [(number, name, electrical type)], pin types from the datasheets
SYMBOLS = {
    "BQ24250RGE": (8, {
        "L": [("19", "IN", "power_in"), ("20", "PMID", "passive"), ("6", "SCL", "input"),
              ("5", "SDA", "bidirectional"), ("10", "ISET", "input"), ("1", "~{CE}", "input"),
              ("2", "EN1", "input"), ("3", "EN2", "input"), ("22", "ILIM", "input"), ("23", "VDPM", "input")],
        "R": [("17", "SW", "output"), ("18", "SW", "passive"), ("21", "BOOT", "passive"),
              ("13", "SYS", "power_out"), ("14", "SYS", "passive"), ("11", "BAT", "bidirectional"),
              ("12", "BAT", "passive"), ("24", "LDO", "power_out"), ("9", "TS", "input"),
              ("7", "STAT", "open_collector"), ("8", "INT", "open_collector")],
        "B": [("4", "AGND", "power_in"), ("15", "PGND", "power_in"), ("16", "PGND", "power_in"),
              ("25", "EP", "power_in")]}),
    # TI SLVSDG1C p. 3 pin table, DRL variant.
    "TLV62569PDRL": (5, {
        "L": [("3", "VIN", "power_in"), ("5", "EN", "input")],
        "R": [("4", "SW", "output"), ("1", "FB", "input"), ("6", "PG", "open_collector")],
        "B": [("2", "GND", "power_in")]}),
    "BQ29700DSE": (5, {
        "L": [("5", "BAT", "input"), ("6", "V-", "input")],
        "R": [("3", "DOUT", "output"), ("2", "COUT", "output"), ("1", "NC", "no_connect")],
        "B": [("4", "VSS", "power_in")]}),
    "CSD87313DMS": (5, {
        "L": [("1", "G1", "input"), ("7", "S1", "passive"), ("8", "S1", "passive")],
        "R": [("4", "G2", "input"), ("5", "S2", "passive"), ("6", "S2", "passive")],
        "T": [("2", "D", "passive"), ("3", "D", "passive")]}),
}

BLOCKS = [  # title, x, y, w, h in grid units
    ("CHARGER  5V in, 500mA limit, 4.20V 0.49A", 5, 5, 86, 50),
    ("PROTECTION  1A fuse per cell, 4.275V / 2.8V", 94, 5, 64, 50),
    ("PROTECTOR  recovery and bias", 5, 98, 86, 13),
    ("BUCK  3.01V, always on", 5, 58, 86, 38),
    ("CONTACTS  controller bay side", 94, 58, 64, 38),
]

# ref: (symbol, x, y, rotation) in grid units
PLACE = {
    "U1": ("BQ24250RGE", 40, 21, 0), "J5": ("Connector:TestPoint", 100, 68, 0),
    "C1": ("Device:C_Small", 9, 42, 0), "D1": ("Device:D_TVS", 19, 42, 270),
    "C2": ("Device:C_Small", 31, 42, 0), "R1": ("Device:R_Small", 41, 42, 0),
    "L1": ("Device:L_Small", 60, 13, 0), "C3": ("Device:C_Small", 68, 13, 0),
    "C5": ("Device:C_Small", 76, 13, 0), "C6": ("Device:C_Small", 84, 13, 0),
    "C4": ("Device:C_Small", 60, 28, 0), "R2": ("Device:R_Small", 68, 28, 0),
    "R3": ("Device:R_Small", 76, 28, 0), "TH1": ("Device:Thermistor_NTC", 84, 28, 0),
    "R4": ("Device:R_Small", 60, 42, 0), "R5": ("Device:R_Small", 68, 42, 0),
    "TP1": ("Connector:TestPoint", 80, 42, 0),
    "J1": ("Connector:TestPoint", 99, 14, 0), "J2": ("Connector:TestPoint", 108, 14, 0),
    "J3": ("Connector:TestPoint", 117, 14, 0), "J4": ("Connector:TestPoint", 126, 14, 0),
    "F1": ("Device:Fuse_Small", 137, 14, 270), "F2": ("Device:Fuse_Small", 147, 14, 270),
    "R6": ("Device:R_Small", 99, 30, 0), "C7": ("Device:C_Small", 107, 30, 0),
    "U2": ("BQ29700DSE", 122, 29, 0), "R7": ("Device:R_Small", 99, 44, 0),
    "R13": ("Device:R_Small", 141, 28, 0), "C11": ("Device:C_Small", 150, 28, 0),
    "R12": ("Device:R_Small", 150, 45, 0),
    "Q1": ("CSD87313DMS", 122, 45, 0), "R11": ("Device:R_Small", 141, 45, 0),
    "D3": ("Device:D_Schottky", 11, 105, 270),
    "C13": ("Device:C_Small", 22, 105, 0), "C14": ("Device:C_Small", 33, 105, 0),
    "C12": ("Device:C_Small", 43, 105, 0), "R14": ("Device:R_Small", 54, 105, 0),
    "R15": ("Device:R_Small", 64, 105, 0), "R16": ("Device:R_Small", 77, 105, 0),
    "C8": ("Device:C_Small", 10, 72, 0),
    "U3": ("TLV62569PDRL", 34, 72, 0), "L2": ("Device:L_Small", 52, 72, 0),
    "R8": ("Device:R_Small", 60, 72, 0),
    "R9": ("Device:R_Small", 60, 86, 0), "C9": ("Device:C_Small", 76, 72, 0),
    "D2": ("Device:D_TVS", 84, 72, 270),
    "J6": ("Connector:TestPoint", 109, 68, 0), "J7": ("Connector:TestPoint", 118, 68, 0),
    "J8": ("Connector:TestPoint", 127, 68, 0), "J9": ("Connector:TestPoint", 136, 68, 0),
    "J10": ("Connector:TestPoint", 145, 68, 0),
    "JP1": ("Jumper:SolderJumper_2_Open", 110, 84, 0), "JP2": ("Jumper:SolderJumper_2_Open", 138, 84, 0),
}
# Real sources the symbols cannot express: the controller's 5V and the welded cells
FLAGS = [("CTRL_5V", 154, 68), ("GND", 154, 76), ("CELL_N", 154, 14)]


def uid(*key):
    return str(uuid.uuid5(NS, "/".join(map(str, key))))


def q(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'


def f(v):
    return f"{v:.4f}".rstrip("0").rstrip(".")


def block_at(text, i):
    depth, in_str = 0, False
    for j in range(i, len(text)):
        c = text[j]
        if c == '"' and text[j - 1] != "\\":
            in_str = not in_str
        elif not in_str and c == "(":
            depth += 1
        elif not in_str and c == ")":
            depth -= 1
            if depth == 0:
                return text[i:j + 1]
    raise ValueError("unbalanced")


def kicad_symbol(lib_id):
    lib, name = lib_id.split(":")
    text = (KICAD_SYMBOLS / f"{lib}.kicad_sym").read_text()
    body = block_at(text, text.index(f'(symbol "{name}"'))
    pins = {}
    for m in re.finditer(r'\(pin (\w+) \w+\s*\(at ([-\d.]+) ([-\d.]+)', body):
        pin = block_at(body, m.start())
        pins[re.search(r'\(number "([^"]*)"', pin)[1]] = (float(m[2]), float(m[3]))
    return body.replace(f'(symbol "{name}"', f'(symbol "{lib_id}"', 1), pins


def project_symbol(name):
    half, sides = SYMBOLS[name]
    rows = max(len(sides.get("L", [])), len(sides.get("R", [])))
    top = rows + 1
    w, ht, hb = half * U, top / 2 * U, top / 2 * U
    pins, out = {}, []

    def pin(num, pname, typ, x, y, angle):
        pins[num] = (x, y)
        out.append(f'(pin {typ} line (at {f(x)} {f(y)} {angle}) (length {U}) '
                   f'(name {q(pname)} (effects (font (size 1.27 1.27)))) (number {q(num)} (effects (font (size 1.27 1.27)))))')

    y0 = round((rows - 1) / 2) * U
    for i, (n, pn, t) in enumerate(sides.get("L", [])):
        pin(n, pn, t, -w - U, y0 - i * U, 0)
    for i, (n, pn, t) in enumerate(sides.get("R", [])):
        pin(n, pn, t, w + U, y0 - i * U, 180)
    ht = y0 + U
    hb = (rows - 1) * U - y0 + U
    for key, y, ang in (("B", -hb - U, 90), ("T", ht + U, 270)):
        row = sides.get(key, [])
        for i, (n, pn, t) in enumerate(row):
            pin(n, pn, t, (i - len(row) // 2) * U, y, ang)
    ref = "Q" if name.startswith("CSD") else "U"
    prop = lambda k, v, y, hide: (f'(property {q(k)} {q(v)} (at 0 {f(y)} 0) {"(hide yes) " if hide else ""}'
                                  f'(effects (font (size 1.27 1.27))))')
    head = (f'(symbol "{NAME}:{name}" (pin_names (offset 0.508)) (exclude_from_sim no) (in_bom yes) (on_board yes) '
            + prop("Reference", ref, ht + 1, False) + prop("Value", name, -hb - 1, False)
            + prop("Footprint", "", 0, True) + prop("Datasheet", "", 0, True) + prop("Description", "", 0, True))
    rect = (f'(symbol "{name}_0_1" (rectangle (start {f(-w)} {f(ht)}) (end {f(w)} {f(-hb)}) '
            '(stroke (width 0.254) (type default)) (fill (type background))))')
    return f'{head}{rect}(symbol "{name}_1_1" {" ".join(out)}) (embedded_fonts no))', pins, (ht, hb, w)


def sexp(text):
    stack, node = [], []
    for tok in re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+', text):
        if tok == "(":
            stack.append(node)
            node = []
        elif tok == ")":
            stack[-1].append(node)
            node = stack.pop()
        else:
            node.append(tok.strip('"'))
    return node[0]


def kids(node, key):
    return [n for n in node if isinstance(n, list) and n and n[0] == key]


def read_atopile():
    parts = {}
    for fp in kids(sexp((ATO / "layouts/default/default.kicad_pcb").read_text()), "footprint"):
        ref = next(p[2] for p in kids(fp, "property") if p[1] == "Reference")
        nets = {p[1]: kids(p, "net")[0][-1] for p in kids(fp, "pad") if p[1] and kids(p, "net")}
        parts[ref] = {"footprint": fp[1], "nets": nets}
    with (ATO / "build/builds/default/default.bom.csv").open() as fh:
        for row in csv.DictReader(fh):
            for ref in map(str.strip, row["Designator"].split(",")):
                parts[ref].update(mpn=row["Partnumber"], mfr=row["Manufacturer"], lcsc=row["LCSC Part #"])
    return parts


class Sheet:
    def __init__(self):
        self.items, self.libs, self.pins, self.gnd = [], {}, {}, 0

    def lib(self, lib_id):
        if lib_id not in self.libs:
            if ":" in lib_id:
                self.libs[lib_id], self.pins[lib_id] = kicad_symbol(lib_id)
                self.size = None
            else:
                body, pins, box = project_symbol(lib_id)
                self.libs[lib_id], self.pins[lib_id] = body, (pins, box)
        return self.pins[lib_id]

    def wire(self, a, b):
        self.items.append(f'(wire (pts (xy {f(a[0])} {f(a[1])}) (xy {f(b[0])} {f(b[1])})) '
                          f'(stroke (width 0) (type default)) (uuid "{uid("w", a, b)}"))')

    def junction(self, p):
        self.items.append(f'(junction (at {f(p[0])} {f(p[1])}) (diameter 0) (color 0 0 0 0) (uuid "{uid("j", p)}"))')

    def label(self, net, p, left=False):
        self.items.append(f'(label {q(net)} (at {f(p[0])} {f(p[1])} {180 if left else 0}) '
                          f'(effects (font (size 1.27 1.27)) (justify {"right" if left else "left"} bottom)) (uuid "{uid("l", net, p)}"))')

    def no_connect(self, p):
        self.items.append(f'(no_connect (at {f(p[0])} {f(p[1])}) (uuid "{uid("nc", p)}"))')

    def symbol(self, lib_id, ref, value, x, y, rot, props, pin_numbers, ref_at, val_at, bom=True, hide_ref=False):
        full = lib_id if ":" in lib_id else f"{NAME}:{lib_id}"
        s = (f'(symbol (lib_id "{full}") (at {f(x)} {f(y)} {rot}) (unit 1) (exclude_from_sim no) '
             f'(in_bom {"yes" if bom else "no"}) (on_board yes) (dnp no) (uuid "{uid("s", ref)}") ')
        for key, val, pos, hide in [("Reference", ref, ref_at, hide_ref), ("Value", value, val_at, not value)] + \
                [(k, v, (x, y), True) for k, v in props.items()]:
            s += (f'(property {q(key)} {q(val)} (at {f(pos[0])} {f(pos[1])} {90 if rot in (90, 270) else 0}) {"(hide yes) " if hide else ""}'
                  f'(effects (font (size 1.27 1.27)) (justify left))) ')
        s += "".join(f'(pin {q(n)} (uuid "{uid("p", ref, n)}")) ' for n in pin_numbers)
        s += f'(instances (project "{NAME}" (path "/{uid("root")}" (reference {q(ref)}) (unit 1)))))'
        self.items.append(s)

    def ground(self, p):
        self.lib("power:GND")
        self.gnd += 1
        self.symbol("power:GND", f"#PWR{self.gnd:02d}", "GND", p[0], p[1], 0, {}, ["1"], p, (p[0] - 1.9, p[1] + 3.8), hide_ref=True)


def main():
    parts = read_atopile()
    sh = Sheet()
    members = {}
    for ref, part in parts.items():
        for num, net in part["nets"].items():
            members.setdefault(net, set()).add((ref, num))
    if parts.keys() != PLACE.keys():
        raise SystemExit(f"placement and atopile differ: {sorted(parts.keys() ^ PLACE.keys())}")

    for ref, (lib_id, gx, gy, rot) in PLACE.items():
        part, x, y = parts[ref], gx * U, gy * U
        info = sh.lib(lib_id)
        pins, box = info if isinstance(info, tuple) else (info, None)
        rotate = {0: lambda a, b: (a, b), 90: lambda a, b: (-b, a), 270: lambda a, b: (b, -a)}[rot]
        at = {n: (round(x + rotate(*p)[0], 4), round(y - rotate(*p)[1], 4)) for n, p in pins.items()}
        lcsc = part.get("lcsc", "")
        value = VALUES.get(lcsc) or part.get("mpn") or {"J1": "CELL1+", "J2": "CELL1-", "J3": "CELL2+", "J4": "CELL2-",
                                                       "J5": "5V", "J6": "AA+", "J7": "AA-", "J8": "SCL", "J9": "SDA",
                                                       "J10": "PNC", "TP1": "STAT"}.get(ref, "open")
        props = {"Footprint": part["footprint"], "Datasheet": f"../../datasheets/{DATASHEETS[ref]}" if ref in DATASHEETS else "",
                 "Description": ""}
        if lcsc:
            props.update({"MPN": part["mpn"], "Manufacturer": part["mfr"], "LCSC": lcsc})
        if box:
            ht, hb, w = box
            ref_at, val_at = (x - w, y - ht - 1.6), (x + 3.2, y + hb + 1.8)
        elif "TestPoint" in lib_id:
            ref_at, val_at = (x + 2.2, y - 3.6), (x + 2.2, y - 1.6)
        elif "Jumper" in lib_id:
            ref_at, val_at = (x - 2.5, y - 3), (x - 2.5, y + 3)
        else:
            ref_at, val_at = (x + 2.4, y - 1.1), (x + 2.4, y + 1.1)
        sh.symbol(lib_id, ref, value, x, y, rot, props, pins, ref_at, val_at, bom=bool(lcsc))

        groups = {}
        for num, p in at.items():
            net = part["nets"].get(num)
            if net is None or len(members[net]) == 1:
                sh.no_connect(p)
                continue
            if box:
                dx, dy = p[0] - x, p[1] - y
                side = "B" if dy > box[1] else "T" if -dy > box[0] else "L" if dx < 0 else "R"
            elif abs(p[0] - x) > abs(p[1] - y):
                side = "L" if p[0] < x else "R"
            else:
                side = "T" if p[1] < y else "B"
            groups.setdefault((side, net), []).append(p)

        for (side, net), pts in groups.items():
            step = {"L": (-U, 0), "R": (U, 0), "T": (0, -U), "B": (0, U)}[side]
            ends = sorted((round(p[0] + step[0], 4), round(p[1] + step[1], 4)) for p in pts)
            for p, e in zip(sorted(pts), ends):
                sh.wire(p, e)
            for a, b in zip(ends, ends[1:]):
                sh.wire(a, b)
            for e in ends[1:-1]:
                sh.junction(e)
            if net == "GND":
                last = ends[-1]
                if side != "B":
                    down = (last[0], round(last[1] + U, 4))
                    sh.wire(last, down)
                    if len(ends) > 1:
                        sh.junction(last)
                    last = down
                sh.ground(last)
            else:
                sh.label(net, ends[0], left=side == "L")

    sh.lib("power:PWR_FLAG")
    for i, (net, gx, gy) in enumerate(FLAGS, 1):
        p, e = (gx * U, gy * U), (gx * U, round((gy + 1) * U, 4))
        sh.symbol("power:PWR_FLAG", f"#FLG{i:02d}", "PWR_FLAG", *p, 0, {}, ["1"], p, (p[0] - 4, p[1] - 3), hide_ref=True)
        sh.wire(p, e)
        sh.ground(e) if net == "GND" else sh.label(net, e)

    for i, (title, x, y, w, h) in enumerate(BLOCKS):
        sh.items.append(f'(rectangle (start {f(x * U)} {f(y * U)}) (end {f((x + w) * U)} {f((y + h) * U)}) '
                        f'(stroke (width 0.2) (type dash)) (fill (type none)) (uuid "{uid("r", i)}"))')
        sh.items.append(f'(text {q(title)} (exclude_from_sim no) (at {f((x + 1) * U)} {f((y + 1.4) * U)} 0) '
                        f'(effects (font (size 2 2) (bold yes)) (justify left)) (uuid "{uid("t", i)}"))')

    libs = "\n".join(sh.libs.values())
    (HERE / f"{NAME}.kicad_sch").write_text(
        f'(kicad_sch (version 20260306) (generator "eeschema") (generator_version "10.0") (uuid "{uid("root")}") (paper "A3")\n'
        f'(title_block (title "Xbox Series 2x14500 battery pack") (rev "2") (comment 1 "Generated from hardware/ato. Do not edit by hand."))\n'
        f'(lib_symbols {libs})\n' + "\n".join(sh.items) +
        '\n(sheet_instances (path "/" (page "1"))) (embedded_fonts no))\n')
    own = "\n".join(project_symbol(n)[0].replace(f'"{NAME}:{n}"', f'"{n}"', 1) for n in SYMBOLS)
    (HERE / f"{NAME}.kicad_sym").write_text(
        f'(kicad_symbol_lib (version 20251024) (generator "kicad_symbol_editor") (generator_version "10.0")\n{own}\n)\n')
    (HERE / "sym-lib-table").write_text(
        f'(sym_lib_table (version 7)\n  (lib (name "{NAME}")(type "KiCad")(uri "${{KIPRJMOD}}/{NAME}.kicad_sym")(options "")(descr ""))\n)\n')
    libs = sorted(p.name for p in (ATO / "parts").iterdir())
    (HERE / "fp-lib-table").write_text(
        "(fp_lib_table (version 7)\n" + "".join(
            f'  (lib (name "{n}")(type "KiCad")(uri "${{KIPRJMOD}}/../ato/parts/{n}")(options "")(descr ""))\n' for n in libs) + ")\n")
    project = HERE / f"{NAME}.kicad_pro"
    if not project.exists():
        project.write_text('{\n  "meta": {"filename": "xbox-pack.kicad_pro", "version": 3}\n}\n')
    print(f"wrote {NAME}.kicad_sch: {len(parts)} parts")


if __name__ == "__main__":
    main()
