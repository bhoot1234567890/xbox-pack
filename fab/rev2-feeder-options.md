# Lower feeder fees for five Rev 2B prototypes

**Keep the Rev 2B manufacturing files unchanged.** Budget **$119.87 for five** with four inspected packages per board, including **$52.19** in loading charges. The [order assumptions](rev2-cost-5.md) cover estimated manual soldering and exclude custom work, shipping and taxes. No files were submitted to assemblers for this comparison. All prices are USD for five boards as of 30 December 2026 UTC.

## One saving with no PCB change

[JLCPCB charges $3.07](https://jlcpcb.com/help/article/pcb-assembly-price) once per paid Extended SMT part number on Economic orders. It [exempts promotional Extended parts](https://jlcpcb.com/help/article/pcb-assembly-faqs). The 18 Extended lines in the original estimate include R16. Searching [C26082](https://jlcpcb.com/parts/componentSearch?searchTxt=C26082) with only **Promotional Extended** selected and clicking **Apply** returned the same 10 MΩ 0402. The general Extended label alone missed this exemption. If checkout charges for it, the original $122.94 estimate applies.

| Rev 2B part group | Paid reels | Loading |
|---|---:|---:|
| Charger, protector, regulator and MOSFET pair, U1–U3 and Q1 | 4 | $12.28 |
| TVS pair, D3, fuses, shared inductors and shunt | 5 | $15.35 |
| C3 and C5 | 2 | $6.14 |
| R2, R3/R9 and R8 | 3 | $9.21 |
| R12, R14 and R15 | 3 | $9.21 |
| Nine Basic lines, promotional R16 and manual TH1 | 0 | $0 |
| **Total** | **17** | **$52.19** |

Switching to Standard would cut loading to $41.31 for all 27 SMT part numbers. Setup and stencil would rise from $9.71 to $33.77. That change costs **$13.18 more** even before other Standard charges. Confirm Economic eligibility for the frame and TH1 lead work.

## Design options for a future revision

These are priced concepts only. The [comparison CSV](rev2-feeder-savings.csv) includes reel minimums, component losses, shared inventory, and two additional joints per new passive at $0.0016 per joint. The [catalog snapshot](rev2-feeder-candidates.csv) identifies the exact alternatives. Each row below saves one paid reel. R8 reuses R3/R9’s existing precision reel. The other replacements use Basic parts.

| Change | Proposed population per board | Net batch saving | New placements per board |
|---|---|---:|---:|
| R8 | Four [16.5 kΩ](https://jlcpcb.com/partdetail/C2441158) 0.1% in series, 66 kΩ total | $3.15 | +3 |
| R15 | Two [200 kΩ](https://jlcpcb.com/partdetail/C25764) plus existing R6 type, 2 kΩ in series | $3.04 | +2 |
| R12 | [1 MΩ](https://jlcpcb.com/partdetail/C26083) + [150 kΩ](https://jlcpcb.com/partdetail/C22807) + [120 kΩ](https://jlcpcb.com/partdetail/C25808) | $3.05 | +2 |
| R14 | [510 kΩ](https://jlcpcb.com/partdetail/C23192) + [300 kΩ](https://jlcpcb.com/partdetail/C23024) + existing R4 type, 10 kΩ | $2.99 | +2 |
| C3 | [Samsung 33 nF 50 V X7R](https://jlcpcb.com/partdetail/C21117) in 0603 | $2.89 | 0 |
| C5 | Three of the existing [22 µF 25 V](https://jlcpcb.com/partdetail/C45783) in parallel | $3.61 | +2 |

**Four resistor changes together** give a theoretical $107.65 total with 13 paid reels, using unrounded amounts. The design grows from 40 to 49 fitted references. The increase of five 0402 and four 0603 parts needs roughly 23.4 mm² of additional courtyard area using the project footprints. Space near the feedback divider and protector is particularly tight. Extra joints and longer connections add failure and noise risks. No placement, routing, clearance, EMC or assembly pass is claimed for these substitutions.

**Both capacitor changes as well** would yield $101.15 with 11 paid reels and 51 fitted references. This is a cost exercise. C3 cannot simply be enlarged. With its current centre and rotation, the 0603 courtyard overlaps C4 by about 0.18 mm. The project’s 1.7 × 0.9 × 0.9 mm 0603 body envelope also intersects the maximum cell by about 0.23 mm. The assembly needs a 0.25 mm gap. Three C5 replacements give about 24 µF at 4.5 V under the [existing derating assumptions](../datasheets/capacitor-bias.md). Local placement, ripple, DC bias and charger stability require new checks. The [Basic 6.3 V 100 µF](https://jlcpcb.com/partdetail/C15008) falls short of the project's 6.75 V rating requirement.

## Electrical screening in isolated copies

- The four resistor strings were modeled as separate series components in [the converter](../sim/run_spice.py) and [the protection circuit](../sim/protection.py). Original capacitors, diode and electrical acceptance limits were retained. All 39 component screens and 431 ngspice checks passed. R8 and R9 set 3.000 V nominal, with a 2.928–3.073 V reference and tolerance screen. Simulations gave 2.999 V at 0.8 A from both 3.7 V and 4.2 V. Dropout remained 2.703 V at 3.0 V with the 90 mΩ sensitivity term.
- The [96 fault corners](rev2-resistor-corners.csv) were repeated with all elements of each R12 and R14 string tracking the corresponding ±2% endpoint. The strings moved in opposite directions. All passed. Minimum BAT−V− was 1.53165 V. COUT reached just 0.117 mV below BAT. This narrow margin, assumed latching and the absence of board parasitics make hardware verification essential. No series-element open or short failures were simulated.
- **Reject the cheaper D3.** The [Basic Hottech 1N5819WS](https://jlcpcb.com/partdetail/C191023) would save $3.34. Its [datasheet, p. 1](https://www.lcsc.com/datasheet/C191023.pdf) lists 0.60 and 0.90 V maxima at 1 and 3 A, 0.15 V higher than [the fitted MDD B5817WS](https://jlcpcb.com/partdetail/C114023). In a separate run with the original resistor network, setting the assist diode to Is = 44.93376 nA, N = 1.07, Rs = 0.1349 Ω, Cjo = 110 pF and BV = 40 V approximated that shift at 25 °C. First-tab peak was 12.83 A but 24 protection checks failed, 18 on V− and six on COUT. V− exceeded BAT in all 96 tolerance cases, by up to 94.4 mV. This sensitivity result uses a fitted model. Actual device behavior still needs measurement.

[Side-by-side fault results](rev2-feeder-screen.csv) use the same case numbering as the existing corner table. Keep the original D3, protection network and land patterns in the review files.

## Competing assemblers

- [PCBasic fabrication](https://www.pcbasic.com/standard_pcb.html) returned $13 for five 68 × 30 mm one-up frames, two layers, 0.8 mm, green, 1 oz, lead-free HASL. The [prototype calculator](https://www.pcbasic.com/pcb-prototype.html) returned $72.76 for assembly with 28 part numbers, 40 placements, one 16+ pin IC and two manual joints per board. Using JLCPCB's $30.6938 parts allowance gives **$116.45 before X-ray and extras**. It only beats $119.87 if the net increase for parts, inspection and additional operations is under $3.42 combined. Its [first-order assembly offer](https://www.pcbasic.com/pcba-x/prototype_pcb_assembly.html) could change the comparison. No waiver was included in the calculator result.
- [ALLPCB’s prototype promotion](https://www.allpcb.com/activity/PCBAFreeProto) advertises five boards, assembly and X-ray, with a 100 × 150 mm limit and up to 60 part types. This one-up frame fits those two limits. It requires an eligible organization, application and component sourcing through ALLPCB. The October–December terms omit the year. Availability, stackup, custom hand work and inspection coverage are unconfirmed.
