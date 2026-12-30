# Xbox Series controller battery pack licenses

Copyright © 2026 Chaitanya Malhotra

Project source location: <https://github.com/bhoot1234567890/xbox-pack>

Each license below applies to the original contributions in the listed files. The [third-party notes](#third-party-materials) apply throughout, including to files that combine original and third-party work.

## Hardware

**[CERN Open Hardware Licence Version 2 — Strongly Reciprocal](LICENSES/CERN-OHL-S-2.0.txt)** (`CERN-OHL-S-2.0`)

| Files | Scope |
| --- | --- |
| `hardware/` except the verification utilities and ignore files listed below | Both boards, the circuit and layout sources, project-specific parts, board and schematic generators, panel tooling and fabrication review archives |
| `docs/schematic.pdf`, `fab/rev2-jlc-bom.csv`, `fab/rev2-cpl.csv` | Schematic export, manufacturing bill of materials and placement data |
| `hardware/contact/geometry.py`, `blender/params.json`, `case/build_case.py`, `case/build_jig.py` | Shared dimensions and the generators for the case and measuring jig |
| `case/stl/`, `case/assembly/`, `case/jig/` | Original mechanical design contributions to the printable and assembly models |

This source describes Open Hardware and is licensed under the CERN-OHL-S v2.

You may redistribute and modify this source and make products using it under the terms of the [CERN-OHL-S v2](LICENSES/CERN-OHL-S-2.0.txt).

This source is distributed WITHOUT ANY EXPRESS OR IMPLIED WARRANTY, INCLUDING OF MERCHANTABILITY, SATISFACTORY QUALITY AND FITNESS FOR A PARTICULAR PURPOSE. Please see the CERN-OHL-S v2 for applicable conditions.

## Software utilities

**[MIT License](LICENSES/MIT.txt)** (`MIT`)

- Simulation and analysis scripts in `sim/*.py`
- Checks in `hardware/ato/verify_netlist.py`, `hardware/kicad/verify_*.py`, `case/verify_case.py` and `blender/check.py`
- Standalone tools in `case/render.py` and `case/slice.py`, plus the repository’s `.gitignore` files

The hardware license above covers the Python scripts that define the design. Running a utility on a design leaves the design’s license unchanged.

## Documentation and illustrations

**[Creative Commons Attribution-ShareAlike 4.0 International](LICENSES/CC-BY-SA-4.0.txt)** (`CC-BY-SA-4.0`)

This covers the original text in Markdown documentation, the illustrations in `docs/images/`, `case/render/` and `pack_section.png`, and the original content of the reports, cost studies, diagrams and previews in `fab/`. The manufacturing BOM and placement file are listed under [Hardware](#hardware). The license texts retain their own terms.

Suggested credit — [Xbox Series controller battery pack](https://github.com/bhoot1234567890/xbox-pack) by Chaitanya Malhotra, licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Indicate any changes when sharing an adaptation.

## Third-party materials

- **Controller geometry.** The case uses [Wesk’s Xbox Series Controller scans](https://bitbuilt.net/forums/threads/xbox-series-controller.6799/). The [mesh notes](blender/README.md) describe the omitted reference files. Some models and renders incorporate scan-derived geometry, including the cover skin. No rights in the scans or third-party geometry are granted here. Verify permissions with the relevant rights holders before redistributing those elements or manufacturing parts that reproduce them.
- **KiCad libraries.** Upstream symbols, footprints and models retain the [KiCad library terms](https://www.kicad.org/libraries/license/), including the exception for electronic designs. Check those terms if you extract or redistribute library files separately.
- **Reference material.** The [component references](datasheets/README.md), third-party schematics, vendor publications and [TI simulation model](sim/models/TLV62569P.md) remain subject to their respective owners’ terms.
- **Trademarks.** Xbox is a trademark of Microsoft. This independent project grants no trademark rights.
