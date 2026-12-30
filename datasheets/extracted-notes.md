# Datasheet notes

The [reference index](README.md) links to vendor documents and exact part listings. Verify the revision and page numbers in the original documents before changing the design.

## BQ24250RGER (SLUSBA1H)

- Pins (RGE): 1 CE, 2 EN1, 3 EN2, 4 AGND, 5 SDA, 6 SCL, 7 STAT, 8 INT, 9 TS, 10 ISET, 11-12 BAT,
  13-14 SYS, 15-16 PGND, 17-18 SW, 19 IN, 20 PMID, 21 BOOT, 22 ILIM, 23 VDPM, 24 LDO.
- Table 1: EN2 = EN1 = 0 gives a 500 mA input limit and 4.36 V VIN_DPM.
- [SLUSBA1H pp. 11, 21](https://www.ti.com/lit/ds/symlink/bq24250.pdf#page=11) gives 250 / RISET in amperes nominal.
  The Basic 510 Ω resistor R1 (C25123) sets 490 mA. The programmed-current estimate spans
  448–533 mA including resistor tolerance, temperature coefficient and IC spread. The EN straps
  still select the separate 500 mA input limit. Keep ISET connected.
  The [pin description on p. 7](https://www.ti.com/lit/ds/symlink/bq24250.pdf#page=7) specifies 300 mA to 2 A at ISET,
  while the p. 11 fast-charge table begins at 500 mA and the p. 41 example uses 500 Ω.
  Verify the actual standalone current around 490 mA. Treat the calculated spread as an estimate.
  See [UNI-ROYAL pp. 2, 4–5](https://jlcpcb.com/partdetail/C25123) for rating and derating.
- Exposed pad 25 connects to GND. See [BQ24250 p. 43](https://www.ti.com/lit/ds/symlink/bq24250.pdf#page=43),
  the [RGE drawing](https://www.ti.com/lit/ds/symlink/bq24250.pdf#page=54) and [TI QFN guidance pp. 7, 11](https://www.ti.com/lit/an/slua271c/slua271c.pdf#page=7).
  Rev 2B retains continuous 2.70 mm square copper and five 0.30 mm ground drills
  in a cross on 1.00 mm pitch. Each of the four shaped mask and paste openings
  has area 0.9411 mm². Their centres are 0.805 mm from each axis. Stencil coverage
  is 51.6% of the gross pad area, below the RGE example. The narrowest mask web
  is 0.52 mm, widening at the vias. Plotted hole edges clear both openings by
  at least 0.3167 mm. Confirm stencil transfer, tenting, voiding and temperature rise.
- C5 is now the [Murata 100 µF, 10 V X5R](https://jlcpcb.com/partdetail/C883598).
  Its two 1.00 × 1.70 mm lands leave a 2.00 mm gap per Table 2 on p. 26.
  See [DC bias and tolerances](capacitor-bias.md) for the 23.8 µF SYS estimate.
- ILIM and VDPM may be shorted to GND for internal defaults.
- Bypass: IN > 2 uF, SYS > 20 uF, BAT > 1 uF, LDO 1 uF, PMID 1 uF, BOOT-SW 33 nF rated > 15 V.
- TS as a share of LDO: hot 30 %, warm 38.3 %, cool 56.5 %, cold 60 %. **TS disabled above 70 to 73 %.**
- The temperature network uses Viking ARG02BTC7321 and ARG02BTC1652, 7.32 kΩ and
  16.5 kΩ, 0.1% and 25 ppm/K. See [Viking ARG pp. 2–3](https://jlcpcb.com/partdetail/C2441158).
  Account for both resistor errors and the 1% R25 and B uncertainties of TH1.
  The [charger TS thresholds](https://www.ti.com/lit/ds/symlink/bq24250.pdf#page=13) leave 0.619 percentage point
  to the lowest disable threshold when TH1 opens. Test a near-full cold fault
  and restart in standalone mode per [Figure 23](https://www.ti.com/lit/ds/symlink/bq24250.pdf#page=29).
- Warm region lowers the charge voltage to 4.06 V; cool region halves the charge current.
- BAT to SYS FET in the QFN: 30 mR typical, 40 mR maximum. Discharge limit 4 A.
- Any I2C write starts host mode, so the controller could then change the charge settings.

## TLV62569PDRLR (TI SLVSDG1C, U3, C398364)

Use the six-pin DRL **P** variant, [p. 3, pin functions, top view](https://www.ti.com/lit/ds/symlink/tlv62569.pdf#page=3).
The 180° rotation places pin 1 at the lower right on the populated board.

| Pin | Function | Board connection |
|---|---|---|
| 1 | FB | BUCK_FB between R8 and R9 |
| 2 | GND | Ground plane and C8 return |
| 3 | VIN | VSYS, C8 |
| 4 | SW | BUCK_SW to L2 pad 1 |
| 5 | EN | VSYS, always enabled |
| 6 | PG | Open, unused |

- [Pages 4–6](https://www.ti.com/lit/ds/symlink/tlv62569.pdf#page=4) give a 2.5–5.5 V operating range, 2 A output rating,
  35 µA typical non-switching supply current, 100/60 mΩ typical switches, 2.5 A minimum
  DRL current limit and 100% duty mode. Full load regulation needs headroom.
- [Pages 9–10, Eq. 2 and Table 4](https://www.ti.com/lit/ds/symlink/tlv62569.pdf#page=9) give the divider and LC options.
  R8 = [66.5 kΩ](https://jlcpcb.com/partdetail/C852884) and R9 = [16.5 kΩ](https://jlcpcb.com/partdetail/C2441158), both
  0.1% and 25 ppm/K. The divider draws 36.4 µA at 3.018 V. Use no feedforward
  capacitor. The 0.588–0.612 V reference limits apply at 25 °C under the stated test
  conditions. The computed 2.945–3.092 V spread includes resistor drift over 65 K.
  Verify temperature, line, ripple and load dependence on hardware.
- [Layout p. 13](https://www.ti.com/lit/ds/symlink/tlv62569.pdf#page=13) and [DRL0006A pp. 28–30](https://www.ti.com/lit/ds/symlink/tlv62569.pdf#page=28).
  Use 0.67 × 0.30 mm lands, 0.05 mm corner radius, 0.50 mm pitch and 1.48 mm row
  spacing. Check the 1:1 green mask and stencil with CAM. Inspect orientation at placement.
  [Transient model and dropout assumptions](../sim/models/TLV62569P.md).

## Nexperia PTVS5V5D1BLYL (D1 and D2, C553450)

- [Page 2, Table 2](https://assets.nexperia.com/documents/data-sheet/PTVS5V5D1BL.pdf#page=2) identifies K1 on pad 1 and K2
  on pad 2 of the bidirectional part. Pad 1 connects to CTRL_5V or AA_3V0.
  Pad 2 goes to GND. Neither clamp provides series reverse-current blocking.
- Pages 3–4, Tables 5–6 specify 5.5 V standoff, 100 nA maximum at 5.5 V
  and 25 °C, 30 kV contact and air, 35 A at 8/20 µs and 84 pF maximum at zero bias.
  These are component ratings. Check the assembled interface separately.
- Pages 8–9, Figures 14–15 specify a maximum body of 1.02 × 0.62 × 0.50 mm,
  0.70 mm pitch, 0.40 × 0.70 mm lands, 0.50 × 0.80 mm mask openings and
  0.30 × 0.60 mm paste apertures. Rev 2B retains the lands and paste, with a
  process deviation for [JLCPCB 1:1 green LDI](https://jlcpcb.com/capabilities/pcb-capabilities).
  The openings are 0.40 × 0.70 mm. Confirm alignment and solderability before release.

## BQ29700DSER (SLUSBU9I)

- Pins: 1 NC, 2 COUT, 3 DOUT, 4 VSS, 5 BAT, 6 V-.
- OVP 4.275 V, UVP 2.8 V, discharge OCD 100 mV, charge OCC -100 mV, short 500 mV.
- Tolerance over temperature: OCD and OCC +/-15 mV, OVP +/-20 mV. Delays: OCD 20 ms, short 250 us +/-50 %.
- At first battery connection discharge may stay off. Check startup with a charger on a current-limited cell simulator.
- The example on p. 19 uses 330 Ω and 0.1 µF on BAT, 2.2 kΩ from V− to PACK−.
  VSS goes to cell negative. Pages 5, 20 and 22 describe the operating range,
  filter purpose and placement. During a short, BAT−V− should stay above 1.5 V
  while the detector times out. The example RC lost that margin in simulation.
- R6 is 2.0 kΩ, C7 and C13 are 22 µF each. When D3 is reverse biased the nominal
  time constant is 88 ms. The operating current and the gate bias loads produce
  a DC error. At 4.3 V, ignoring D3 conduction and assuming high outputs, the
  8 µA model load, R15 and R14 together can draw about 24 µA. That corresponds
  to roughly 48 mV across R6 before any drop in fuses and copper. The 4.275 V
  protector threshold is measured at its pin. Verify the actual cell voltage
  at both cutoffs, including part spread and leakage.

### Disconnect transients

- [BQ29700 pp. 4–6](https://www.ti.com/lit/ds/symlink/bq2970.pdf#page=4) specify the upper recommended V−, COUT
  and DOUT levels at BAT. DOUT must also stay at or above VSS. The absolute
  maximum of BAT + 0.3 V does not establish acceptable operating margin.
  The 8–24 µA V− sink switches on after discharge overcurrent or short detection.
  [Section 8.4.4](https://www.ti.com/lit/ds/symlink/bq2970.pdf#page=17) describes release at BAT−V− of 1 V.
  The sink is off in the over-discharge and charge-overcurrent states.
- D3 is an [MDD B5817WS](https://jlcpcb.com/partdetail/C114023). Its bar marks the cathode, assigned
  to pad 1 at PROT_BAT. Pad 2 is the anode at fused VBAT. It recharges the
  hold-up capacitors when the load disconnects. It cannot block a reversed
  controller contact. [Page 3](https://jlcpcb.com/partdetail/C114023) specifies 0.70 mm square
  lands, 2.15 mm centers. The 25 A non-repetitive rating at 8.3 ms is a
  screening limit only. Page 2 plots a different diode in the family. The
  model fits the B5817WS voltage limits at 1 and 3 A on page 1, with assumed
  ideality and extrapolated current. Measure inrush and recovery.
- R12 is 1.27 MΩ in series with G2. R14 is 820 kΩ from COUT to VM_FILTER.
  Its bias adds up to about 15.15 mV to the steady current-sense estimate.
  R15 is 402 kΩ from DOUT to CELL_N. R16 is 10 MΩ from DOUT to PROT_BAT.
  These are external bias networks. The model uses the fitted resistors and
  the BQ29700 static drive limits instead of assuming extra 5 MΩ resistors.
- R7 is 2.7 kΩ. R13 is 12 kΩ, followed by C11, C12 and C14 in parallel to
  CELL_N. The initial V− step is about 81.6% of a PACK− step. Include the
  filter delay in sizing R11. See [UNI-ROYAL pp. 2, 4–5](https://jlcpcb.com/partdetail/C25123)
  and the [priced BOM](../fab/rev2-bom-5.csv) for resistor ratings and IDs.
  These values depart from TI's example and require bench validation.
  The 2.7 kΩ R7 uses the 0603 land limits in section 8, p. 5. Its gap is
  0.90 mm and both lands are 0.61 × 0.80 mm with 2.12 mm overall span.
  TI specifies the p. 5 Vshort test condition at 2.2 kΩ. Scope actual
  release, reverse connection and held-fault operation with 2.7 kΩ.
  [High-resistance tests](../fab/rev2-fault-limits.csv) cover both ends
  of the modeled capacitor range at 2.75 V.

## CSD87313DMS (Texas Instruments, SLPS642, Q1, LCSC C2863848)

- Page 9, Table 1 and drawing 4222980/A, top view. Pin 1 is G1 (DOUT), 2 and 3 are
  common drain, 4 is G2 (COUT), 5 and 6 share S2 (R11), 7 and 8 share S1 (CELL_N).
  Solder both exposed source lands. Use the mask pattern on p. 10 and stencil on p. 11.
  The thermal vias are optional. No vias under these lands.
- Page 3, the **pair** has typical / maximum resistance of 6.7 / 9.6 mΩ at 2.5 V
  and 4.6 / 5.5 mΩ at 4.5 V at 25 °C. Do not double those figures.
- Page 1 limits the 120 A pulse rating to 300 µs. Check the 1 ms SOA on p. 5,
  Fig. 11, separately for a late protector trip. The test board and starting
  temperature matter. Confirm gate waveforms and current on hardware.

## WSL2512R0500FEA (Vishay 30100, R11, LCSC C413486)

- BQ29700 pp. 3–4, Table 5-1 and §§5.1.2–3. VSS senses S1, V− senses PACK−
  through R7. The measured drop includes Q1 and R11. Carry load current from
  S2 through R11 to GND. There must be no parallel copper path.
- Vishay pp. 1–2. 50 mΩ ±1%, 75 ppm/°C, 1 W at 70 °C. For 7–500 mΩ,
  use two 1.65 × 3.68 mm lands separated by 4.06 mm.
- [Vishay single pulse calculator](https://www.vishay.com/en/resistors/power-metal-strip-calculator/),
  [WSL2512, 0.05 Ω](https://www.vishay.com/api/designtools/calculator-power-metal-strip/calculator-pms?type=getPMSValuesRange&model=WSL2512&res=0.05).
  Below the 120 ms crossover at 85 °C, use the single-pulse energy limit.
  The 25 °C allowance is 12.55 × 0.05 J.
  At 85 °C the allowance is 627.5 × (350 − 85) / 325 ≈ 512 mJ. Keep at least
  2× energy margin and check continuous power separately. Repeated shorts
  require a separate thermal assessment.

JLCPCB library check on 2026-12-29 UTC found 929 C2863848 and 32,055 C413486.
See [capacitor-bias.md](capacitor-bias.md) for C1, C5, C8 and C9.

## JFC0402-1100FS fuse

- 1 A, 130 mR typical, 0.040 A2s typical melting energy, 35 A breaking limit at 32 V.
- Time-current curve, 1 A part: about 1.6 A at 100 s, 2.7 A at 1 s, 3.5 A at 0.1 s, 6 A at 10 ms.

## LanTu Micro STC201610 inductors

[STC201610 p. 2, dimensions and electrical characteristics](https://jlcpcb.com/partdetail/C22468829)
gives the following ratings at 25 °C. Use the smaller of the two current
figures in each pair. Saturation is a 30% drop in inductance. The heat rating
is for a 40 °C temperature rise under DC load.

| Ref | Part | Nominal ±20% | Max DCR | Saturation | Heat rating |
|---|---|---|---|---|---|
| L1, L2 | [STC201610-1R0MT](https://jlcpcb.com/partdetail/C22468829) C22468829 | 1 µH | 43 mΩ | 4.2 A | 4.1 A |

The nonpolar parts share a 2.0 ±0.2 × 1.6 ±0.2 mm body, 1.0 mm maximum height.
The recommended pattern has a 2.1 mm outer span (E), 0.5 mm gap (F) and
1.7 mm width (H). Each pad is 0.8 × 1.7 mm, centred at x = ±0.65 mm.
Pad 1 goes to SW on both converters. Pad 2 goes to VSYS on L1 and AA_3V0 on L2.

## MF52A103F3950 thermistor

- [MF52 p. 1](https://jlcpcb.com/partdetail/C5439706) specifies 10 kΩ ±1%, B25/50 3950 ±1%.
  Keep the solder joint at least 5 mm from the bead.
- [JLCPCB C5439706](https://jlcpcb.com/partdetail/C5439706) lists 2 mm pitch.
  See [A1 dimensions on p. 2](https://jlcpcb.com/partdetail/C5439706). Leads are up to 0.35 mm
  across at 2 ±0.5 mm pitch. Rev 2B uses two top-side 1.00 × 1.40 mm hand-solder
  lands on 2.00 mm centres. The bead belongs on a cell. Validate this custom
  [lead form, insulation and staking](../fab/th1-review.md) on samples. The
  0.75 mm local height limit includes wire, solder, insulation and adhesive.

## Controller 1914 (third-party reverse-engineered schematic)

- AA+ passes two P-MOSFETs to B+, which feeds TPS613221 (3.3 V) and TPS613226 (3.6 V) boosts.
- TPS61322x: 5.5 V recommended maximum input, 6.0 V absolute maximum; regulates only while VIN < VOUT.
