#!/usr/bin/env python3
"""Compare KiCad's own netlist export of the schematic with the atopile build. Exits non-zero on drift."""
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

from generate_schematic import HERE, NAME, read_atopile

out = Path(tempfile.mkdtemp()) / "netlist.xml"
subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml", "-o", out, HERE / f"{NAME}.kicad_sch"],
               check=True, capture_output=True)
root = ET.parse(out).getroot()
want = read_atopile()
errors = []

comps = {c.get("ref"): c for c in root.iter("comp")}
if comps.keys() != want.keys():
    errors.append(f"designators differ: {sorted(comps.keys() ^ want.keys())}")
for ref in comps.keys() & want.keys():
    fields = {f.get("name"): f.text for f in comps[ref].iter("field")}
    if comps[ref].findtext("footprint") != want[ref]["footprint"]:
        errors.append(f"{ref} footprint: {comps[ref].findtext('footprint')} != {want[ref]['footprint']}")
    if (fields.get("MPN") or "") != want[ref].get("mpn", ""):
        errors.append(f"{ref} MPN: {fields.get('MPN')} != {want[ref].get('mpn')}")
    if (fields.get("LCSC") or "") != want[ref].get("lcsc", ""):
        errors.append(f"{ref} LCSC: {fields.get('LCSC')} != {want[ref].get('lcsc')}")

# Pads that share a net with nothing else are unconnected in both tools, whatever the net is called
sch = {}
for net in root.iter("net"):
    nodes = [(n.get("ref"), n.get("pin")) for n in net.iter("node")]
    if len(nodes) > 1:
        sch.update({n: net.get("name").lstrip("/") for n in nodes})
members = {}
for ref, part in want.items():
    for num, name in part["nets"].items():
        members.setdefault(name, []).append((ref, num))
ato = {n: name for name, nodes in members.items() if len(nodes) > 1 for n in nodes}
for node in sorted(sch.keys() | ato.keys()):
    if sch.get(node) != ato.get(node):
        errors.append(f"{'.'.join(node)}: schematic {sch.get(node)}, atopile {ato.get(node)}")

print("\n".join(errors) or f"PASS: {len(comps)} parts and {len(ato)} connected pads match atopile")
sys.exit(bool(errors))
