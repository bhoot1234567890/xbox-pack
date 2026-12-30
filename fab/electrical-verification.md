# Xbox pack Rev 2B power board

**Hold the order for assembly review and bay measurements.** [Five assembled prototypes](rev2-cost-5.md) are estimated at **$119.87 with X-ray** assuming the promotional R16 fee exemption, before freight, tax and custom work. All 28 part numbers had sufficient listed stock at the check. This revision replaces the unavailable regulator, clears 158 of 164 strict warnings and clears all five earlier EMC errors. The strict checker still fails on six warnings. The assembly frames address fiducials. Charger vias need process approval. The earlier Rev 2 RFQ and Rev 2A artwork are obsolete.

Use the [single-board review archive](../hardware/kicad/build/rev2-prototype-review.zip) for five prototypes. Both reviewed archives carry the SHA-256 of the [board](../hardware/kicad/xbox-pack.kicad_pcb) in `REVIEW-ONLY.txt`. Check the back legend for **XBOX REV2B**. Before attaching cells, qualify the hardware with a current-limited cell simulator. The protection model assumes latching and has less than a millivolt of margin on COUT in some tests.

![Rev 2B component side](render-top.png)

![Rev 2B cover side](render-bottom.png)

## Parts and layout

| Reference | Fitted part | Purpose |
|---|---|---|
| L1 | LanTu Micro STC201610-1R0MT, C22468829 | 1 µH charger inductor, 43 mΩ maximum at 25 °C |
| L2 | LanTu Micro STC201610-1R0MT, C22468829 | 1 µH output inductor, 43 mΩ maximum at 25 °C |
| U3 | TI TLV62569PDRLR, C398364 | 2 A rated synchronous buck in SOT-563, enabled from VSYS |
| R8, R9 | Yageo RT0402BRD0766K5L and Viking ARG02BTC1652 | 66.5 kΩ and 16.5 kΩ, both 0.1%, 25 ppm/K |
| Q1 | TI CSD87313DMS, C2863848 | Common-drain pair with separate exposed source lands |
| R11 | Vishay WSL2512R0500FEA, C413486 | 50 mΩ in series with Q1 for discharge and charge current sensing |
| C5 | Murata GRM31CR61A107MEA8L, C883598 | Local SYS bypass, estimated 23.80 µF at 4.5 V |
| R1 | UNI-ROYAL 0402WGF5100TCE, C25123 | Basic 510 Ω ISET resistor, 490 mA nominal |
| C1 | Samsung CL10A106MA8NRNC, C96446 | Estimated 2.92 µF at IN |
| C8, C9 | Samsung CL21A226MAQNNNE, C45783 | Estimated 8.00 µF at 4.5 V input and 10.54 µF at 3.1 V output |
| R2, R3 | Viking ARG02, 7.32 kΩ and 16.5 kΩ | 0.1% temperature divider with 25 ppm/K drift |
| R6, C7, C13 | 2.0 kΩ, two 22 µF capacitors | Maintain BAT during the detection delay |
| R7 | UNI-ROYAL 0603WAF2701T5E, C13167 | 2.7 kΩ sense resistor, Basic 0603 |
| D1, D2 | Nexperia PTVS5V5D1BLYL, C553450 | Bidirectional clamps on CTRL_5V and AA_3V0 |
| D3 | MDD B5817WS, C114023 | Restore BAT quickly after load disconnect |
| R12, R14 | 1.27 MΩ and 820 kΩ | Isolate the charge gate and bias COUT toward filtered V− |
| R13, C11, C12, C14 | 12 kΩ, three 1 µF capacitors | Attenuate the initial V− step |
| R15, R16 | 402 kΩ and 10 MΩ | Bias DOUT between VSS and BAT |

The [schematic](../hardware/kicad/xbox-pack.kicad_sch) and [board](../hardware/kicad/xbox-pack.kicad_pcb) come from the atopile sources and board generator. See the [pin and pulse notes](../datasheets/extracted-notes.md) and [capacitor data](../datasheets/capacitor-bias.md). The capacitor estimates include DC bias, tolerance and temperature allowances. Manufacturer bias curves are typical.

The standalone BQ24250, BQ29700, Q1, R11, two fuses and thermistor are unchanged. U3 needs no firmware. R8 and R9 set **3.018 V nominal**. PG is open. C10 and R10 are removed. The reference limits at 25 °C plus the resistor tolerance and drift screen give 2.945–3.092 V. Verify over temperature and load.

There is an idle-current cost. The [new device](https://www.ti.com/lit/ds/symlink/tlv62569.pdf#page=4) draws 35 µA typical without switching versus [4 µA previously](https://www.ti.com/lit/ds/symlink/tps62825.pdf). Divider current increases from about 6 to 36 µA. That adds about 61 µA across the two rails. Actual battery drain depends on voltage, conversion loss and switching behaviour. Measure sleep current in the controller.

The 48 × 10 × 0.8 mm board has all parts on F.Cu. Check the length, insulation and strain relief of the wire to J9, which moved 10.28 mm toward the centre. Keep JP1 and JP2 open. Hand-solder and stake the insulated [TH1 leads](th1-review.md) after reflow. Secure the bead to a cell away from the charger. See the [frame drawings and counts](rev2-panel-plan.md).

## Verification results

- Clean atopile build and netlist audit passed for 53 footprints, 40 fitted references and 132 logical pins. Exported KiCad XML and copper comparison matched 128 connected pins and 137 physical pad shapes. U3 has six lands with FB on pin 1 and PG on pin 6.
- [ERC](erc.json), [refilled DRC with schematic parity](drc.json) and kct drc reported no violations or opens. The [layout check](../hardware/kicad/verify_layout.py) confirmed power pours, stencil, land patterns and minimum modeled component-to-cell gap of 0.26 mm at R11. No rule severities changed.
- Fresh Gerber and drill readback confirmed two layers, 77 vias, 120 paste apertures and both tab recesses. Both [assembly frames](rev2-panel-plan.md) passed route, drill, fiducial and placement checks.
- The contact-board build, DRC, 23 case checks and case rebuild passed on a working-tree copy. Contact positions remain provisional. The mechanical mesh does not verify wire dress or actual controller clearance.
- [39 component limits and 431 ngspice checks](rev2-electrical-checks.txt) passed in the full run, including six converter tests and [14 intact-fuse fault cases](rev2-fault-limits.csv) across 43 decks. The quick run passed all 405 checks. Its 37 decks matched the full run after temporary path normalization. All [96 tolerance cases](rev2-resistor-corners.csv) matched the saved results.
- USB attachment and insertion with power present peaked at 6.816 V and 5.853 V at the charger input. The model uses the upper breakdown and pulse clamp values from [Nexperia Table 6](https://assets.nexperia.com/documents/data-sheet/PTVS5V5D1BL.pdf#page=4). The input never reached the 7.6 V modeled knee in these two cases. Neither this result nor component ESD ratings demonstrate system ESD or reverse-contact protection.
- With 1% NTC resistance and beta tolerances, the modeled cold stop is −1.19 to +2.03 °C and the hot stop is 46.78 to 49.23 °C. Open TH1 gives 69.16–69.38% of LDO and a short gives at most 0.014%. Only 0.62 percentage point separates the worst open result from the 70% disable level. These estimates cannot guarantee a 0 °C cold cutoff. Test attachment, disconnection, shorts and restart after a near-full cold fault.

### Two-layer current paths

The front carries the switching stages, output and SYS link. The back carries the main ground return, fused VBAT and local CELL_N, with 5 V and signal crossings. The [layout check](../hardware/kicad/verify_layout.py) subtracts drilled holes from the refilled zones. It checks the GND and VBAT trunks at 0.75 mm width and VSYS at 0.70 mm using connected regions after shrinking the boundaries. These checks cover the specified spans. They do not establish a uniform width at every pad or an uninterrupted reference plane.

A 0.05 mm DC sheet model used balanced cells, equal input and load currents of 0.8 A near dropout, a 60% pad contact model, 35 µm foil and 18 µm via plating. The loop estimate is 23.19 mΩ at 20 °C and 29.12 mΩ at 85 °C, or 18.6–23.3 mV drop. At 85 °C with 30 µm foil and 15 µm plating the estimate is 34.01 mΩ against a 40 mΩ routing allowance. The sense path contributes about 0.39 mΩ at 20 °C against the 5 mΩ allowance. These estimates exclude components, joints, wires, contacts and switching inductance. The SPICE source includes the routing allowance. Check the actual stack and resistance on a sample.

### Converter load steps

| Cell voltage | Series resistance added to TI model | Mean at 0.8 A | Ripple | Minimum during step to 0.8 A |
|---|---:|---:|---:|---:|
| 4.2 V | 0 | 3.017 V | 13.66 mV | 2.920 V |
| 3.7 V | 0 | 3.017 V | 9.35 mV | 2.945 V |
| 3.0 V | 0 | 2.776 V | — | — |
| 4.2 V | 90 mΩ | 3.017 V | 13.05 mV | 2.920 V |
| 3.7 V | 90 mΩ | 3.017 V | 9.73 mV | 2.947 V |
| 3.0 V | 90 mΩ | 2.703 V | — | — |

The [model notes](../sim/models/TLV62569P.md) explain how to obtain the TI library locally and why the sensitivity run adds 90 mΩ. The vendor macro uses 10 mΩ per switch. TI gives 100 mΩ typical high-side resistance at 5 V, 25 °C. Both runs include a 230 mΩ source, 31 µF on SYS, 10.5 µF at the output and L2 at 1 µH and 43 mΩ. Maximum measured inductor current during the loaded window was 1.222 A versus the [2.5 A minimum limit](https://www.ti.com/lit/ds/symlink/tlv62569.pdf#page=5). Peak after load release was 3.141 V.

At 3.0 V the converter enters dropout. Only the 0.8 A mean was checked against 2.55–3.05 V in those cases. The 2.703 V sensitivity result is about 61 mV below Rev 2A’s model result. At the modeled 2.8 V cell cutoff the static drop screen reaches 2.493 V. Verify operation as battery voltage falls and with hot parts. These simulations do not establish continuous 2 A pack operation, absolute temperature limits or charger stability.

### Fault screens

- The estimated discharge trip range is 1.010–2.335 A. R14 adds up to 15.15 mV to the sense node in the DC estimate. The 3.3 A overload triggered in 20.00 ms. The 3.33 A charge fault triggered in 9.605 ms and fell below 10 mA at 15.61 ms. R12 added 6.01 ms after the command, leaving 0.39 ms to the 16 ms project limit. Measure gate leakage and turn-off across temperature.
- With 4.2 V, a 5 mΩ fault, intact fuses and the 375 µs timer, Q1 peaked at 30.85 A and fell below 10 mA in 472 µs. Q1 dissipated 2.67 mJ and R11 absorbed 21.29 mJ. The [1 ms SOA](https://www.ti.com/lit/ds/symlink/csd87313dms.pdf#page=5) screen assumes 25 °C. The largest simulated partial-fault shunt energy was 160.1 mJ. The analytical step estimate including filter delay was 244.9 mJ against 255.8 mJ after applying a factor of two.
- In the 2.8 V, 142 mΩ test, V− stayed 32.86 mV below BAT. The job checks [TI recommended limits](https://www.ti.com/lit/ds/symlink/bq2970.pdf#page=5) on V−, COUT and DOUT, the pre-trip operating voltage and the held-fault release condition. Minimum pre-trip BAT−V− among partial faults was 1.540 V. The smallest 300 ms hold margins were 3.11 mV on V− and 0.132 mV on COUT.
- The D3 first-tab calculation reached 13.34 A with 153 mΩ total series resistance and 20 nH. The 25 A surge rating and fitted diode model cannot guarantee insertion under lower impedance. Test both attachment and recovery with a current-limited fixture and precharge the capacitors before any future cell assembly.

### High-resistance cells near cutoff

R6 increases BAT hold-up time. R7 and R14 change the initial V− step and its DC offset. R12 limits charge coupled back into COUT as Q1 opens. Both [original faults](rev2-fault-limits.csv) used 2.75 V per cell, 100 mΩ cell and tab resistance per leg ahead of a 130 mΩ fuse, 21 µF effective BAT capacitance and 1.35 µF on the sense branch. Both fuses were held intact through the maximum detection delay, even past the estimated melting integral.

| Fault | Previous minimum BAT−V− | Revised minimum BAT−V− | Previous peak V− relative to BAT | Revised peak V− relative to BAT |
|---|---:|---:|---:|---:|
| 90 mΩ | 1.485 V | **1.612 V** | +34.77 mV | **−32.15 mV** |
| 100 mΩ | 1.532 V | **1.653 V** | +25.55 mV | **−32.32 mV** |

Both tripped in 24.002 ms. The regression also tests 60.8 µF on BAT, 3.81 µF on the filter, alternate cell pairs and two points near the fast-trip boundary. A [separate 96-run sensitivity screen](rev2-resistor-corners.csv) varied R6, R7, R12 and R13 independently by ±2%, with R14 opposite R12, on six fault and capacitance combinations. All 96 passed the listed limits. Minimum pre-trip headroom was 1.532 V. The closest approaches to BAT were 2.09 mV on V− and 0.117 mV on COUT. This covers selected combinations only.

**Limits of these results.** The behavioral model assumes latching and approximates gate drive from static limits. TI specifies several characteristics at 3–4.2 V and tests short release with 2.2 kΩ, while R7 is now 2.7 kΩ. The [TI datasheet, pp. 5–6 and 16–17](https://www.ti.com/lit/ds/symlink/bq2970.pdf#page=5) gives the operating range and release behavior. R6 can introduce roughly 48 mV of offset at 24 µA before accounting for D3 conduction. Measure the true cell voltage at cutoff and verify against the selected cell's limits. Characterize D3 reverse leakage at the actual bias and temperature, and test slow and fast disconnects. The [diode's 20 V leakage rating](https://jlcpcb.com/partdetail/C114023) does not establish leakage under these conditions.

## Manufacturing and open decisions

The [strict JLCPCB scan](rev2-dfm.csv) ran 82 rules for two layers and 1 oz copper. **0 errors, 6 warnings, 213 informational findings and 0 waivers.** Strict verdict **FAIL** because warnings count. Repeat from `hardware/kicad` with `kct check xbox-pack.kicad_pcb --strict --layers 2 --copper 1 --mfr jlcpcb --format json`.

| Strict warning class | Rev 2A | Rev 2B | Action |
|---|---:|---:|---|
| Mask to copper | 122 | 0 | Moved via annuli, changed track approaches, local pours and U1 windows |
| Negative expansion and mask clearance | 6 | 0 | Replaced DMQ footprint with the DRL pattern |
| Thermal imbalance | 7 | 0 | Rebalanced solder-land connections and removed R10 |
| Pad alignment | 13 | 0 | Adjusted component positions |
| Pour slots and stepped tracks | 10 | 0 | Rerouted the control bus and simplified bends |
| Vias under U1 | 5 | 5 | Keep the five thermal returns. Approve tenting and X-ray the hidden joints |
| Missing board fiducials | 1 | 1 | Use the three global marks on each assembly frame |

### Warnings and separate checks

- The [secondary PCB check](rev2-secondary-checks.csv) reports ten errors and 14 warnings on the unframed board. Nine errors use a generic component-edge check on bare J1–J4, J8, J9, JP1, JP2 and TP1. The tenth concerns panel fiducials. Check the actual tab, wire and fixture clearances. Other warnings cover edge proximity, test access and Q1 cooling. Verify wetting and Q1 temperature. Do not join either switched source to the ground plane with a thermal via.
- All five earlier EMC errors cleared. CHG_SW follows the bootstrap return, R14 sits beside U2 to shorten PROT_COUT, J9 routes to JP2 on the front and CHG_SDA/SCL follow revised rear paths. The EMC screen has **0 errors, 15 warnings, 7 informational findings**. Partial reference coverage remains on CHG_LDO, CELL_N, CTRL_5V and CHG_TS. Other warnings concern ground coverage, stitching at transitions and U3 harmonics. The sampling algorithm cannot establish continuous return paths or EMC compliance. Probe converter ringing, return currents and protection behaviour under load.
- Four schematic warnings concern pull-ups and the VBAT source. R4/R5 bias the isolated bus, STAT is an open-drain test pad, and the battery sources are fused. Schematic-to-board and Gerber cross-checks reported zero findings. The cross-check omitted 13 pad-only or jumper references without MPNs. The separate parts audit covers every fitted reference. The supplemental circuit analyzer passed 13 tests, returned three informational results and skipped R14/C11 because its sweep started at 0.1 Hz. A separate 0.001–10 Hz ngspice sweep of R14 driving C11, C12 and C14 in parallel gave 0.064697 Hz at half power, matching 1/(2π × 820 kΩ × 3 µF). This is an isolated RC check. The fault runs exercise the full modeled path. The thermal analyzer lacked loss inputs. The LCSC-only lifecycle audit returned unknown for 27 records. Check [current stock for all 28 MPNs](rev2-bom-5.csv) separately.
- kct lacked explicit current targets, branch paths, body envelopes and a net-class map for optional tests. The custom generator checks the two review frames separately. DC estimates cannot establish ampacity, temperature rise or actual assembly yield.

### Artwork and assembly evidence

Run `uv run hardware/kicad/verify_assembly.py` after refilling and checking the board. This [readback](../hardware/kicad/verify_assembly.py) checks fresh plots before factory compensation and registration error. Use green mask. Confirm the [JLCPCB process limits](https://jlcpcb.com/capabilities/pcb-capabilities) on the actual CAM preview.

| Minimum spacing on the finished board | Front | Back |
|---|---:|---:|
| Different-net copper | 0.1505 mm | 0.1502 mm |
| Mask opening to other-net copper | 0.1615 mm | No openings |
| Mask bridge between separate openings | 0.2000 mm | No openings |
| U1 drill wall to mask and paste | 0.3167 mm | No openings |
| TH1 pad to SMT copper | 0.7400 mm | No lands |

- **Q1 and U3.** The [Q1 source pattern](https://www.ti.com/lit/ds/symlink/csd87313dms.pdf#page=10) intentionally joins two pins to each exposed source. Its two source groups are the only merged mask openings. Pins 1–4 use TI's 0.005 mm toe overprint. [U3 DRL](https://www.ti.com/lit/ds/symlink/tlv62569.pdf#page=29) has six rounded 0.67 × 0.30 mm lands, with matching mask and paste. Verify pin 1 at the lower right as seen from the component side.
- **U1.** The [charger layout](https://www.ti.com/lit/ds/symlink/bq24250.pdf#page=43) retains a continuous 2.70 mm square exposed-pad copper area before drilling. The four printed areas cover 51.6% of this square, within [TI's general 50–70% QFN guidance, p. 11](https://www.ti.com/lit/an/slua271c/slua271c.pdf#page=11). This is a change from the RGE example. Confirm stencil transfer, tenting of the five 0.30 mm vias, solder voids and heat transfer. A plotted mask does not prove the holes will seal. Require X-ray on U1, U2, U3 and Q1 on every board.
- **D1 and D2.** [Nexperia Fig. 15](https://assets.nexperia.com/documents/data-sheet/PTVS5V5D1BL.pdf#page=9) shows 0.05 mm mask expansion. Rev 2B uses 1:1 green LDI mask openings on 0.40 × 0.70 mm copper while keeping 0.30 × 0.60 mm paste. Obtain approval of this process change.
- **TH1.** The [BOM](rev2-jlc-bom.csv) and [placement list](rev2-cpl.csv) match all 40 fitted references. Treat TH1 as manual, with two 1.00 × 1.40 mm lands on 2.00 mm centres and no paste. The [assembly requirements](th1-review.md) include minimum bead clearance, insulated lead overlap, staking and a 0.75 mm termination height limit. Inspect pull resistance, strain relief, cell attachment and enclosure fit on samples.
- **Panel.** Confirm the opposite-edge tab exception, fixture access, frame rigidity, flush trim within 0.10 mm, machine rotations, pin 1, diode polarity and X-ray billing. Use the [current frame files](rev2-panel-plan.md) for review.

## Before connecting cells

1. On a current-limited cell simulator, scope BAT, V−, COUT, DOUT and both gate-to-source voltages during startup, charger attachment, cutoff and recovery. Measure actual cell overvoltage and undervoltage thresholds and timing, including DC error from gate bias and R6. Resolve any out-of-range pin transients with TI before using cells.
2. Check actual fuse behaviour, trip current, SYS startup, ripple, transient response and heating with the intended cells' impedance range represented. Avoid direct shorts on real cells.
3. Validate the 510 Ω ISET resistor on a cell simulator. The [BQ24250 pin description](https://www.ti.com/lit/ds/symlink/bq24250.pdf#page=7) includes 490 mA while the [fast-charge table](https://www.ti.com/lit/ds/symlink/bq24250.pdf#page=11) starts at 500 mA. Measure the programmed current, the separate 500 mA input limit and the open-thermistor response. See [pin notes](../datasheets/extracted-notes.md).
4. Confirm the controller stays on through low-cell dropout. Scope startup, switching noise and the 0.1–0.8 A load step. Measure charger-pad, inductor and protection-device temperatures in the closed case.
5. Before placing a prototype order, obtain CAM and assembly approval, confirm U3 sourcing and complete the bay measurements in [SPEC.md](../SPEC.md#measure-before-ordering).
