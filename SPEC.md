# Xbox Series battery pack: specification

Rev 2B main power board routed for two layers. Fabrication review, bench validation and the **MEASURE** items below remain open. The contact positions are provisional.

## Product

- Two unprotected flat-top 14500 cells (max 14.3 x 49.4 mm) in parallel, welded tabs.
- One-piece pack: its outer wall replaces the controller's battery cover.
- Replaces two AA cells electrically: 3.0 V on the AA+ and AA- bay contacts.
- **Power input is the controller's 5 V bay contact only.** No USB connector on the pack.

## Electrical

| Item | Requirement | Set by |
|---|---|---|
| Input | 4.35 to 5.5 V, 500 mA limit | U1 EN1 = EN2 = 0 |
| Charge | 4.20 V, 0.49 A nominal | U1 default, R1 = 510 Ω |
| Charge temperature | stops below about 0 C and above about 48 C | R2, R3, TH1 |
| Output | 3.018 V nominal in regulation, 2 A converter rating | U3, R8, R9 |
| Load assumed | 0.8 A peak (controller label 2.4 W) | |
| Cell overvoltage / undervoltage | 4.275 V / 2.8 V | U2 |
| Discharge over-current | 1.0 to 2.9 A over temperature and MOSFET spread | U2 sensing across Q1 and R11 |
| Per-cell fault | 1 A fuse per cell | F1, F2 |

Rules:

- The buck is always on. PNC only goes to pad J10 until its polarity is measured.
- I2C is isolated from the controller. JP1 and JP2 connect it if ever needed. J9 (SDA) moved 10.28 mm toward the board centre in Rev 2B. Check the insulated lead length and clearance in the case.
- An open thermistor must stop charging, never disable the check.
- After welding the cells, plug in USB once: the protector may stay off until it sees a charger.
- Solder the thermistor leads at least 5 mm from the bead.
- `CELL_N` is not `GND`. Q1 and the 50 mΩ R11 sit between them. Never join them in copper or with a tab.

## Mechanical (from the 3D scan)

- Main PCB in the groove between the cells, 48 × 10 mm, two layers, 0.8 mm FR-4 with 1 oz copper.
- F.Cu carries the parts, switching stages, VSYS and output pours. B.Cu carries the main ground return, fused VBAT, local CELL_N, 5 V and signal crossings. Keep the ground return continuous.
- Parts on the cell-facing side only. The other side faces the cover with about 0.4 mm gap.
- Part height: at least 0.25 mm below a 14.3 mm cell everywhere, checked by `verify_layout.py`.
- Cover the parts side with polyimide film before the cells go in: the cell cans are at `CELL_N`.
- Hand-solder TH1 on the front after reflow. Insulate and stake the leads, keeping the termination at or below 0.75 mm. Follow the [sensor instructions](fab/th1-review.md).
- No ground on the cell side near J1 and J3, which are ahead of the fuses. Keep it that way.
- Use a routed assembly panel with rails and fiducials. Keep break tabs on the empty long edge between TH1 and Q1. Confirm the tab plan and thermal via tenting with the fabricator.
- Contact board: separate board at the bay's contact end, see below. Outer face 26.15 mm from the pack centre.
- Bay features at that end: two recesses about 6 mm wide, 0.7 mm deep, about 7.5 mm either side
  of centre; a central 8.5 x 9.5 mm window for the 4-pin connector.

## Contact board

- 21 x 12 mm (the tab follows `PIN_Z`), 2-layer, 0.8 mm, ENIG, no components. Built from `hardware/contact/geometry.py`, which the case also reads.
- Contacts face the controller; tracks and wire pads face the carrier. Wires run through the carrier window and the
  groove between the cells to J5 to J10. 26 AWG for A and B, 30 AWG for the rest, PTFE.
- Contacts are named by position, and the wiring sets the polarity and pin order, so neither changes the board.
- Expected wiring, read from the photo of Microsoft's 1556 board (5 V trace and D1 are next to the AA- post).
  A and B agree with photos of batteries in a 1914 controller (iFixit guide 160495). The order of 1 to 4 contradicts the
  forum order (AA+, 5V, SCL, SDA, PNC, AA-). **Probe before soldering.**

| Contact | A (trigger side) | 1 | 2 | 3 | 4 | B (grip side) |
|---|---|---|---|---|---|---|
| Expected signal | AA- | 5V | SCL | SDA | PNC | AA+ |
| Main board pad | J7 | J5 | J8 | J9 | J10 | J6 |

- A, B and the 5 V contact are required. The other three are optional: I2C is isolated and PNC is unused.
- Polyimide film over the cell ends and tabs behind the window: the tabs are ahead of the fuses.
- The controller's side is sprung (photos: iFixit guide 160495, imgur.com/a/cyCghmB): A and B are leaf springs about 4.5 mm
  wide with a dimple and a bent-back lip, 1 to 4 are curved fingers about 0.75 mm wide. The far end has a folded spring clip.
- The pins slide onto their pads from the deep end, so the vias sit at the other end, out of the way.
- Contact height is open: the photos do not show the depth to better than about 1 mm. The bare pads sit about 0.55 mm behind the bay's end wall and 1.0 mm in front of the AA recess floor.
  Microsoft's posts stand about 1.25 mm off its board and its 4 small contacts about 1.8 mm (both scaled from photos).
  Anything rigid on our pads can be at most 0.4 mm high, or the pack cannot swing in; taller contacts must be springs.

## Case

Three printed parts, generated by `case/build_case.py`. Print files are in `case/stl/`, already oriented.

| Part | Job | Print (PETG, 0.4 mm nozzle, 0.15 mm layers, 4 walls) |
|---|---|---|
| base | back cover, cell cradle, board pocket | on its end, supports and brim |
| keeper | holds the cells down from the groove between them | flange down, supports from the bed |
| carrier | holds and insulates the contact board, ramps for the controller's contacts | flat, no supports |

- The pack hooks in at the front and swings shut. The original door slides about 2 mm, which the cells prevent,
  so its rear tabs are replaced by snap bumps (`SNAP`).
- **Fitting the pack: USB unplugged.** Tuck the three tabs under the lip on the grip side, swing the trigger side down,
  press until it clicks (`case/render/insertion.png`).
- On the way in the controller's contacts slide about 8 mm across the pack's end, B over its grip side. The carrier has
  ramps on every edge they cross: 17 degrees for A and B, 45 for the pins. Sand them smooth. The plate at the far end is
  thin (`FAR`) and bevelled so the spring clip slides over it. `verify_case.py` checks the whole route and every ramp.
- **Try the swing first with `case/stl/fit_test.stl`**, the whole pack as one block without electronics. Colour its contact end
  with a marker: the scratches show where each contact slides and lands, the shallow outlines show the pads.
  `case/slice.py case/stl/fit_test.stl PLA enable_support=1 "support_type=tree(auto)" support_on_build_plate_only=1 wall_loops=2 sparse_infill_density=10% brim_type=outer_only brim_width=4`
- Assembly: tape the main board into the pocket (tape up to 0.5 mm), click in the carrier, wire the contact board,
  lay in the welded cells, hook the keeper into the carrier and snap it into the pillar.
- Nothing printed fits between the cells and the controller: the gap there is 0.31 mm. Film only.
- The seated position comes from the scan, about 0.3 mm accurate. Test-print the base alone before fitting cells.

## MEASURE before ordering

Item 1 can change the charger input. Item 2 only changes the wiring. Items 3 and 4 go into `hardware/contact/geometry.py`;
set `MEASURED = True` there afterwards. The main board is not affected by any contact dimension.

1. 5 V on the bay's 5 V pin with USB plugged in and no pack fitted, then under a 0.5 A load.
2. Which AA contact is positive, and which small pin carries 5 V.
3. The 4 small pins: pitch, offset from the middle of the bay, and height. Placeholders: 1.6 mm, 0, and tips 3.75 to 5.95 mm
   towards the controller from the cell centre line. The board builds for `PIN_Z` 4.35 to 5.05 and pitches 1.4 to 2.0 mm.
4. Depth: how far each AA contact and each small pin tip is from the bay's end wall, and whether it is sprung. The pack is
   51.1 mm long to the bare pads (cells, tabs, film, carrier and contact board); two AA cells are at most 50.5 mm.
5. PNC voltage with the controller off, on, and on USB.

Items 3 and 4 can be read with the printed jig, `case/jig/print_plate.stl` (built and checked by `case/build_jig.py`):

- Every scale reads 10.0 with the tip level with the end wall. Lower: the contact stands out into the bay. One vernier line is 0.2 mm.
- Zero check first: feet and all three tips against a flat surface must read 10.0. Subtract any error from later readings.
- Bare contact pads reach an AA contact that reads 9.5 or less at first touch.
- Putty slider: 1 mm per notch, wide notch = middle of the bay. The putty runs from 2.7 to 6.5 mm in `PIN_Z` terms; the notched rim starts at 6.5.
- G-code for the Elegoo Centauri Carbon: `case/slice.py case/jig/print_plate.stl PLA wall_loops=3 brim_type=outer_only brim_width=4`.
  Keep 0.2 mm layers: the scale marks fall on whole layers.
