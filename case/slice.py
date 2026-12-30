#!/usr/bin/env python3
"""
Slice an STL for the Elegoo Centauri Carbon (0.4 mm nozzle) with ElegooSlicer's own profiles.

usage: slice.py part.stl [PLA|PETG|ABS] [setting=value ...]     writes part-<filament>.gcode next to the STL
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

APP = Path("/Applications/ElegooSlicer.app/Contents")
PROFILES = APP / "Resources/profiles/Elegoo"
MACHINE, PROCESS = "Elegoo Centauri Carbon 0.4 nozzle", "0.20mm Standard @Elegoo CC 0.4 nozzle"
FILAMENT = {"PLA": "Elegoo PLA @ECC", "PETG": "Elegoo PETG @ECC", "ABS": "Elegoo ABS @ECC"}
INDEX = {}
for f in PROFILES.rglob("*.json"):
    INDEX.setdefault((f.relative_to(PROFILES).parts[0], f.stem), f)


def flat(kind, name):
    """The CLI does not follow "inherits", so merge the preset with its parents."""
    d = json.loads(INDEX[kind, name].read_text())
    out = flat(kind, d["inherits"]) if d.get("inherits") else {}
    for extra in d.get("include", []):
        out.update(flat(kind, extra))
    out.update(d)
    out.pop("inherits", None), out.pop("include", None)
    return out


def main():
    stl, args = Path(sys.argv[1]).resolve(), sys.argv[2:]
    material = args.pop(0) if args and "=" not in args[0] else "PLA"
    tmp = Path(tempfile.mkdtemp())
    presets = {"machine": flat("machine", MACHINE), "process": flat("process", PROCESS), "filament": flat("filament", FILAMENT[material])}
    presets["process"].update({"curr_bed_type": "Textured PEI Plate"}, **dict(a.split("=", 1) for a in args))
    for kind, d in presets.items():
        (tmp / f"{kind}.json").write_text(json.dumps(d))
    run = subprocess.run([APP / "MacOS/ElegooSlicer", "--datadir", tmp / "data", "--load-settings", f"{tmp}/machine.json;{tmp}/process.json",
                          "--load-filaments", tmp / "filament.json", "--arrange", "1", "--orient", "0", "--ensure-on-bed", "--slice", "0",
                          "--debug", "2", "--outputdir", tmp, stl], capture_output=True, text=True, cwd=tmp)
    made = list(tmp.glob("*.gcode"))
    if run.returncode or len(made) != 1:
        sys.exit(f"slicing failed ({run.returncode}):\n{(run.stdout + run.stderr)[-3000:]}")
    out = stl.with_name(f"{stl.stem}-{material}.gcode")
    out.write_bytes(made[0].read_bytes())
    print("\n".join(x for x in (run.stdout + run.stderr).splitlines() if "[error]" in x or "[warning]" in x))
    print(out)


main()
