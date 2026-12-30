#!/usr/bin/env python3
"""
Audit the atopile output against the datasheet pin tables.

EXPECTED is written from the datasheets, not from the .ato files: every pad of every IC,
plus the parts whose orientation matters. Exits non-zero on any mismatch.
"""
import csv
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PCB = HERE / "layouts/default/default.kicad_pcb"
BOM = HERE / "build/builds/default/default.bom.csv"
NC = None

EXPECTED = {
    # BQ24250RGER, SLUSBA1H pin functions (RGE column)
    "U1": dict(zip(map(str, range(1, 26)), [
        "GND", "GND", "GND", "GND", "CHG_SDA", "CHG_SCL", "CHG_STAT", NC, "CHG_TS", "CHG_ISET",
        "VBAT", "VBAT", "VSYS", "VSYS", "GND", "GND", "CHG_SW", "CHG_SW", "CTRL_5V", "CHG_PMID",
        "CHG_BOOT", "GND", "GND", "CHG_LDO", "GND"])),
    # BQ29700DSER, SLUSBU9I Table 5-1
    "U2": {"1": NC, "2": "PROT_COUT", "3": "GATE_DSG", "4": "CELL_N", "5": "PROT_BAT", "6": "PROT_VM"},
    # TPS62825DMQR, SLVSEF9I Table 5-1
    "U3": {"1": "BUCK_FB", "2": "GND", "3": "VSYS", "4": "BUCK_SW", "5": "VSYS", "6": NC},
    # TI SLPS642 p. 9, Table 1. Both source lands include the thermal contact.
    "Q1": {"1": "GATE_DSG", "2": "FET_MID", "3": "FET_MID", "4": "GATE_CHG",
           "5": "FET_S2", "6": "FET_S2", "7": "CELL_N", "8": "CELL_N"},
    "R11": {"1": "FET_S2", "2": "GND"},
    "R12": {"1": "PROT_COUT", "2": "GATE_CHG"},
    "R13": {"1": "PROT_VM", "2": "VM_FILTER"},
    "R14": {"1": "PROT_COUT", "2": "VM_FILTER"},
    "R15": {"1": "GATE_DSG", "2": "CELL_N"},
    "R16": {"1": "GATE_DSG", "2": "PROT_BAT"},
    # MDD 2025A4 p. 1, cathode bar on pad 1 of our p. 3 pattern
    "D3": {"1": "PROT_BAT", "2": "VBAT"},
    "C13": {"1": "PROT_BAT", "2": "CELL_N"},
    "C14": {"1": "VM_FILTER", "2": "CELL_N"},
    "C12": {"1": "VM_FILTER", "2": "CELL_N"},
    "C11": {"1": "VM_FILTER", "2": "CELL_N"},
    "F1": {"1": "CELL1_P", "2": "VBAT"},
    "F2": {"1": "CELL2_P", "2": "VBAT"},
    "J1": {"1": "CELL1_P"}, "J2": {"1": "CELL_N"}, "J3": {"1": "CELL2_P"}, "J4": {"1": "CELL_N"},
    "J5": {"1": "CTRL_5V"}, "J6": {"1": "AA_3V0"}, "J7": {"1": "GND"},
    "J8": {"1": "CTRL_SCL"}, "J9": {"1": "CTRL_SDA"}, "J10": {"1": "CTRL_PNC"},
    "D1": {"1": "CTRL_5V", "2": "GND"}, "D2": {"1": "AA_3V0", "2": "GND"},
    "L1": {"1": "CHG_SW", "2": "VSYS"}, "L2": {"1": "BUCK_SW", "2": "AA_3V0"},
    "C1": {"1": "CTRL_5V", "2": "GND"}, "C2": {"1": "CHG_PMID", "2": "GND"},
    "C3": {"1": "CHG_BOOT", "2": "CHG_SW"}, "C4": {"1": "CHG_LDO", "2": "GND"},
    "C5": {"1": "VSYS", "2": "GND"}, "C6": {"1": "VBAT", "2": "GND"},
    "C7": {"1": "PROT_BAT", "2": "CELL_N"}, "C8": {"1": "VSYS", "2": "GND"},
    "C9": {"1": "AA_3V0", "2": "GND"},
    "R1": {"1": "CHG_ISET", "2": "GND"}, "R2": {"1": "CHG_LDO", "2": "CHG_TS"},
    "R3": {"1": "CHG_TS", "2": "GND"}, "TH1": {"1": "CHG_TS", "2": "GND"},
    "R4": {"1": "CHG_SCL", "2": "AA_3V0"}, "R5": {"1": "CHG_SDA", "2": "AA_3V0"},
    "R6": {"1": "VBAT", "2": "PROT_BAT"}, "R7": {"1": "PROT_VM", "2": "GND"},
    "R8": {"1": "AA_3V0", "2": "BUCK_FB"}, "R9": {"1": "BUCK_FB", "2": "GND"},
    "JP1": {"1": "CHG_SCL", "2": "CTRL_SCL"}, "JP2": {"1": "CHG_SDA", "2": "CTRL_SDA"},
    "TP1": {"1": "CHG_STAT"},
}


def parse(text):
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


board = parse(PCB.read_text())
actual = {}
for fp in kids(board, "footprint"):
    ref = next(p[2] for p in kids(fp, "property") if p[1] == "Reference")
    pads = actual.setdefault(ref, {})
    for pad in kids(fp, "pad"):
        if pad[1]:
            net = kids(pad, "net")
            pads.setdefault(pad[1], set()).add(net[0][-1] if net else None)

members = {}
for ref, pads in actual.items():
    for num, nets in pads.items():
        for net in nets:
            members.setdefault(net, set()).add((ref, num))

errors = []
if actual.keys() != EXPECTED.keys():
    errors.append(f"designators differ: {sorted(actual.keys() ^ EXPECTED.keys())}")
for ref in actual.keys() & EXPECTED.keys():
    if actual[ref].keys() != EXPECTED[ref].keys():
        errors.append(f"{ref} pads differ: {sorted(actual[ref].keys() ^ EXPECTED[ref].keys())}")
        continue
    for num, want in EXPECTED[ref].items():
        got = actual[ref][num]
        if want is NC:
            shared = {m for net in got if net for m in members[net]} - {(ref, num)}
            if shared:
                errors.append(f"{ref}.{num} should be unconnected, shares a net with {sorted(shared)}")
        elif got != {want}:
            errors.append(f"{ref}.{num}: expected {want}, got {got}")

# The circuit checks depend on specific divider, inductor and protection parts.
qualified = {
    "R1": ("0402WGF5100TCE", "C25123"),
    "R2": ("ARG02BTC7321", "C2684542"), "R3": ("ARG02BTC1652", "C2441158"),
    "TH1": ("MF52A103F3950", "C5439706"),
    "U1": ("BQ24250RGER", "C180432"), "U2": ("BQ29700DSER", "C183096"),
    "U3": ("TLV62569PDRLR", "C398364"),
    "L1": ("STC201610-1R0MT", "C22468829"), "L2": ("STC201610-1R0MT", "C22468829"),
    "R8": ("RT0402BRD0766K5L", "C852884"), "R9": ("ARG02BTC1652", "C2441158"),
    "Q1": ("CSD87313DMS", "C2863848"), "R11": ("WSL2512R0500FEA", "C413486"),
    "R6": ("0402WGF2001TCE", "C4109"), "R7": ("0603WAF2701T5E", "C13167"),
    "R12": ("0402WGF1274TCE", "C423247"), "R13": ("0402WGF1202TCE", "C25752"),
    "R14": ("0402WGF8203TCE", "C67558"), "R15": ("0402WGF4023TCE", "C25785"),
    "R16": ("0402WGF1005TCE", "C26082"),
    "C13": ("CL21A226MAQNNNE", "C45783"), "C14": ("CL05A105KA5NQNC", "C52923"),
    "D1": ("PTVS5V5D1BLYL", "C553450"), "D2": ("PTVS5V5D1BLYL", "C553450"),
    "D3": ("B5817WS", "C114023"), "C12": ("CL05A105KA5NQNC", "C52923"),
    "C11": ("CL05A105KA5NQNC", "C52923"),
    "C1": ("CL10A106MA8NRNC", "C96446"), "C8": ("CL21A226MAQNNNE", "C45783"),
    "C5": ("GRM31CR61A107MEA8L", "C883598"),
    "C7": ("CL21A226MAQNNNE", "C45783"), "C9": ("CL21A226MAQNNNE", "C45783"),
}
with BOM.open() as f:
    parts = {d.strip(): (row["Partnumber"], row["LCSC Part #"])
             for row in csv.DictReader(f) for d in row["Designator"].split(",")}
in_bom = set(parts)
for ref, got in parts.items():
    if not all(got) or (ref in qualified and got != qualified[ref]):
        errors.append(f"{ref}: check part qualification for {got}, expected {qualified.get(ref)}")
want_bom = {r for r in EXPECTED if not r.startswith(("J", "TP"))}
if in_bom != want_bom:
    errors.append(f"BOM differs: {sorted(in_bom ^ want_bom)}")

pads = sum(len(p) for p in EXPECTED.values())
print("\n".join(errors) or f"PASS: {len(EXPECTED)} parts, {pads} pads, {len(want_bom)} BOM parts match the datasheet tables")
sys.exit(bool(errors))
