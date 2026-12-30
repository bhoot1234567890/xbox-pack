# Hardware Engineering Contract

## Non-Negotiable Rules
1. **Datasheet-First:** Never guess pin numbers, diode/LED pad polarity, I2C addresses, strap resistors, or feedback Vref from memory. Read the PDF in `./datasheets/` and cite page/table numbers before wiring.
2. **Real Stocked Parts Only:** Every BOM item must carry verified `MPN` and `LCSC` properties from the offline catalog or distributor API. Standardize passives onto 0402/0603 JLCPCB Basic reels unless voltage/tolerance/Q requires Extended.
3. **Never Trust 0-ERC Alone:** After every schematic edit, export `kicad-cli sch export netlist --format kicadxml` and verify every IC pin, exposed thermal pad, and multi-pad connector shell/power pin against `SPEC.md` and the datasheet.
4. **Derating Required:** Apply >=50% voltage margin + DC-bias C-vs-V derating on MLCCs (prefer 0603/0805 X5R/X7R on power rails) and >=2x power derating on resistors.
5. **No Raw LLM Trace Coordinates:** Never emit `(segment ...)` coordinates by hand in LLM tokens. Pre-route/lock physics-critical loops via deterministic scripts or GUI, then delegate bulk routing to `fastroute`, `DeepPCB`, `Quilter`, or a compiled DRC-verified router.
6. **Never Text-Swap `"F.Cu"` → `"B.Cu"`:** Moving footprints to `B.Cu` MUST call `pcbnew.FOOTPRINT.Flip()`, which negates local pad Y coordinates. Raw string replacement mirror-inverts every chiral package (SOT-23, QFN, TDFN, JST).
7. **Zero-Trust File & Gate Safety:** Never lower `.kicad_pro` DRC/ERC rule severities to hide errors. Confirm no `*.lck` lock files exist before disk edits, run live CLI checks (`kicad-cli`, `kct`, `kicad-happy`), and commit after each gate.

## This project

- Requirements: `SPEC.md`. Pin tables: `datasheets/extracted-notes.md`.
- Schematic source: `hardware/ato/`. `hardware/kicad/xbox-pack.kicad_sch` is generated from it; never edit it by hand.
- Board: `hardware/kicad/build_board.py` generates `xbox-pack.kicad_pcb` (placement, copper, zones). Edit the script,
  not the board: a rebuild overwrites it. No autorouter: it cuts the F.Cu power pours.
- After any change run, from the project root:

```bash
python3 sim/check_values.py
(cd hardware/ato && ato --non-interactive build && python3 verify_netlist.py)
(cd hardware/kicad && python3 generate_schematic.py && python3 verify_parity.py &&
  kicad-cli sch erc --severity-all --exit-code-violations --format json -o ../../fab/erc.json xbox-pack.kicad_sch)
KPY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
(cd hardware/kicad && $KPY build_board.py && kicad-cli pcb drc --refill-zones --save-board --schematic-parity --severity-all \
  --exit-code-violations --format json -o ../../fab/drc.json xbox-pack.kicad_pcb && $KPY verify_layout.py)
python3 sim/run_spice.py quick   # omit "quick" when the buck, its load or its input path changed
```

- Contact board: `hardware/contact/geometry.py` holds every contact dimension, for the board and the case.
  It has no components, so no schematic: nets are named after the contacts. After any change also run the case checks:

```bash
(cd hardware/contact && $KPY build_contact.py && kicad-cli pcb drc --severity-all --exit-code-violations \
  --format json -o ../../fab/contact-drc.json contact.kicad_pcb)
```

- Case: `case/build_case.py` generates every STL; edit the script, never the STLs. Contact-dependent sizes come
  from `hardware/contact/geometry.py`. After any change:

```bash
(cd case && python3 verify_case.py && python3 build_case.py)
```

- If a footprint changes, delete `hardware/ato/layouts/default/default.kicad_pcb` before building:
  atopile can leave the new part without nets on the first incremental build.
