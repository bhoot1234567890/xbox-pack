# Power capacitor checks

Stock shown is from the [priced BOM](../fab/rev2-bom-5.csv), 30 December 2026 UTC.

| Ref | Manufacturer part number | LCSC | Stock | Nominal | Rating | Package |
|---|---|---|---:|---:|---:|---|
| C1 | Samsung CL10A106MA8NRNC | C96446 | 5,853,104 | 10 µF | 25 V | 0603 |
| C5 | Murata GRM31CR61A107MEA8L | [C883598](https://jlcpcb.com/partdetail/C883598) | 39,397 | 100 µF | 10 V | 1206 |
| C11, C12, C14 | Samsung CL05A105KA5NQNC | C52923 | 14,830,713 | 1 µF | 25 V | 0402 |
| C7, C8, C9, C13 | Samsung CL21A226MAQNNNE | C45783 | 4,020,689 | 22 µF | 25 V | 0805 |

## Bias estimates

For each part, interpolate the manufacturer's typical DC bias curve at the stated voltage.
Round the percentage loss up to the next 0.01 percentage point. Apply the −20% tolerance
and −15% X5R temperature allowances to the remaining capacitance. C11, C12 and C14 each use ±10% tolerance.

`estimate = nominal × (1 − loss / 100) × 0.80 × 0.85`

| Ref | Bias | Loss | Estimate | Local requirement |
|---|---:|---:|---:|---:|
| C1 IN | 5.5 V | 57.04% | 2.921 µF | >2 µF |
| C5 SYS | 4.5 V | 65.00% | 23.800 µF | >20 µF |
| C8 VIN | 4.5 V | 46.52% | 8.001 µF | ≥4.7 µF |
| C7, C13 BAT, each | 4.5 V | 46.52% | 8.001 µF | ≥8 µF design target |
| C9 OUT | 3.019 V | 28.39% | 10.713 µF | ≥10 µF |
| C9 OUT | 3.1 V | 29.54% | 10.541 µF | ≥10 µF |

[BQ24250 p. 7](https://www.ti.com/lit/ds/symlink/bq24250.pdf#page=7) gives the IN and SYS bypass values.
[TLV62569P pp. 9–10, Table 4 and §8.2.2.5](https://www.ti.com/lit/ds/symlink/tlv62569.pdf#page=9) give nominal choices for 1 µH.
Here the design screens the effective C8 and C9 against 4.7 and 10 µF. For C9, interpolate
the 28.29% loss at 3.012 V and 29.54% loss at 3.1 V at the rounded-up setpoint of 3.019 V.
[The check](../sim/capacitors.py) applies a 1.5× voltage margin and checks C5 and C8
individually. For the lumped SPICE model it rounds their 31.80 µF sum down to 31 µF, C1 to
2.9 µF and C9 to 10.5 µF. The protection model uses 16 µF across C7 and C13,
or 21 µF near cutoff based on the 3.1 V curve. The upper sensitivity test
uses 60.8 µF across the pair. C11, C12 and C14 together span 1.35–3.81 µF. These estimates use typical bias curves. Verify ripple and
load steps on hardware because bias varies with temperature, lot and age.

## Curve sources

- **C1** uses [Samsung's DC Bias Characteristics](https://product.samsungsem.com/mlcc/CL10A106MA8NRN.do)
  at 25 °C, 1 kHz and 1 Vrms. The [CL10A106MA8NRNC specification, pp. 1–2](https://jlcpcb.com/partdetail/C96446)
  covers rating, dimensions, tolerance and temperature.
- **C5** uses [Murata SimSurfing](https://ds.murata.com/simsurfing/mlcc.html?partnumbers=%5B%22GRM31CR61A107MEA8%22%5D)
  for `GRM31CR61A107MEA8`. At 25 °C with 0.5 Vrms, the typical capacitance is 103.924 µF
  at 0 V and 39.567 µF at 4.5 V. For small ripple, the 10 mVrms curve yields 36.3764 µF
  at 4.5 V. Use the smaller biased value against the 0.5 Vrms zero-bias reference to
  include the AC amplitude effect. The resulting loss rounds up to 65.00%. Applying
  this to the nominal value gives `100 × 0.35 × 0.80 × 0.85 = 23.80 µF`.
  [Murata p. 1](https://jlcpcb.com/partdetail/C883598) lists 100 µF ±20%, 10 V, X5R and a maximum
  body size of 3.5 × 1.9 × 1.9 mm. For the ±0.30 mm case tolerance, [p. 26, Table 2](https://jlcpcb.com/partdetail/C883598)
  gives the reflow pattern. The [footprint](../hardware/ato/parts/Capacitor_SMD/C_Murata_GRM31_1206.kicad_mod)
  uses a 2.00 mm gap and two 1.00 × 1.70 mm lands.
- **C7, C8, C9 and C13** use [Samsung's DC Bias Characteristics](https://product.samsungsem.com/mlcc/CL21A226MAQNNN.do)
  at 25 °C, 120 Hz and 0.5 Vrms. The [CL21A226MAQNNNE specification, pp. 1–2](https://jlcpcb.com/partdetail/C45783)
  covers rating, dimensions, tolerance and temperature.
- **C11, C12 and C14** use [Samsung’s DC bias curve](https://product.samsungsem.com/mlcc/CL05A105KA5NQN.do)
  and [CL05A105KA5NQNC, pp. 1–2](https://jlcpcb.com/partdetail/C52923). At 4.5 V use
  40.10% loss, −10% tolerance and −15% temperature, giving 0.458 µF.
  For transients check both 0.45 µF and the unbiased upper estimate
  of 1.27 µF (1 × 1.1 × 1.15 rounded up).
