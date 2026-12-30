# Rev 2B main board · Five JLCPCB prototypes

**Estimate $119.87 for five assembled boards with X-ray, averaging $23.97 each.** This assumes Economic PCBA, the advertised R16 feeder exemption and one pooled inspection charge. JLCPCB listed enough parts for all 28 lines on 30 December 2026 UTC. No upload, reservation or order was made. The [single-board frame](../hardware/kicad/build/rev2-prototype-review.zip) is for review.

| Item | Five boards, USD | Basis |
|---|---:|---|
| Fabrication | 6.2000 | Five 68 × 30 mm frames, one board each |
| [Parts](rev2-bom-5.csv) | 30.6938 | 200 fitted, 469 priced including minimums and losses |
| Setup and stencil | 9.7100 | 8.18 + 1.53 |
| SMT feeder loading | 52.1900 | 17 paid Extended reels × 3.07, 9 Basic and 1 Promotional Extended free |
| Top-side SMT | 0.9360 | 585 estimated joints × 0.0016 |
| Manual TH1 allowance | 3.7440 | 3.58 + 10 joints × 0.0164 |
| X-ray | 16.4000 | U1, U2, U3 and Q1 on every board, 20 sites × 0.82 |
| **Total before shipping and tax** | **119.8738** | **23.97476 per board** |

The earlier $55.26 loading estimate counted all 18 Extended SMT lines. On 30 December 2026, [R16, C26082](https://jlcpcb.com/parts/componentSearch?searchTxt=C26082) remained in the results after applying the **Promotional Extended** filter. Its [individual listing](https://jlcpcb.com/partdetail/C26082) still says Extended. [JLCPCB’s exemption](https://jlcpcb.com/help/article/pcb-assembly-faqs) saves $3.07 per Economic order. The costed BOM records the promotional status separately from the manufacturing BOM. If the promotion lapses, restore $3.07 to each total, giving **$122.94** for the pooled inspection case. See [other fee options and the simulation comparison](rev2-feeder-options.md).

[U3, TLV62569PDRLR](https://jlcpcb.com/partdetail/C398364) showed **104 units** at $0.1615 for five. The previous TPS62825DMQR was unavailable at $0.432 each. L2 shares L1’s reel, R9 shares R3’s reel, and C8 shares the existing 22 µF reel. The new design drops C10 and R10. The [stock snapshot](rev2-bom-5.csv) prices each exact MPN at the applicable tier for the larger of the minimum and the fitted count plus loss.

The unchanged frame uses the [calculator](https://cart.jlcpcb.com/quote/) result of $4 engineering, $1 boards, $1.10 lead-free HASL and $0.10 deburring. The estimate assumes [Economic assembly](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) with two layers, 0.8 mm FR-4, 1 oz copper, green mask, tented vias and all components on the front. Joint count assumes 35 two-pad SMT parts plus 25, 6, 6 and 10 for U1, U2, U3 and Q1 including exposed lands. Prices use [JLCPCB’s published fee schedule](https://jlcpcb.com/help/article/pcb-assembly-price).

## Charges to confirm

- The budget pools 20 inspection sites. If JLCPCB bills four separate groups of five at $1.64 per site the batch becomes **$136.27**. If they exclude the new SOT-563 from required inspection, 15 pooled sites would cost **$115.77** total. Keep the four-package inspection request on the review files until confirmed.
- [TH1](th1-review.md) needs two top-side hand joints after reflow. Confirm lead forming, insulation, staking, transport support and the labor fee. These operations can require a custom quote. Confirm U1 thermal-via tenting and stencil transfer, fiducials, support tabs and fixture trimming. The calculator did not offer ±0.10 mm profile precision for this setup. Frame deburring does not include trimming the tabs flush.
- Excludes freight, taxes, duty, precision depaneling, special processing and custom labor beyond the allowance, fixtures, functional testing, contact board, cells and pack assembly. Confirm stock and the actual checkout total before ordering. See [prototype release checks](electrical-verification.md).
