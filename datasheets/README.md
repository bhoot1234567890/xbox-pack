# Component references

[Pin and protection notes](extracted-notes.md) · [Capacitor bias checks](capacitor-bias.md) · [Rev 2B parts list](../fab/rev2-jlc-bom.csv)

This snapshot links to the original publishers or the exact parts in the JLCPCB catalog. Use the datasheet on each part page. The filenames below match the design notes. Check the document revision before relying on a page number. If you need PDFs for local review, save them under these names in this directory and keep them out of Git.

## Rev 2B hardware

| Circuit | Local reference filename | Source |
| --- | --- | --- |
| U1 · charger | `BQ24250.pdf` | [TI BQ24250, SLUSBA1H](https://www.ti.com/lit/ds/symlink/bq24250.pdf) |
| U2 · cell protection | `BQ29700.pdf` | [TI BQ297xx, SLUSBU9I](https://www.ti.com/lit/ds/symlink/bq2970.pdf) |
| U3 · buck converter | `TLV62569.pdf` | [TI TLV62569P, SLVSDG1C](https://www.ti.com/lit/ds/symlink/tlv62569.pdf) |
| Q1 · dual MOSFET | `CSD87313DMS.pdf` | [TI CSD87313DMS](https://www.ti.com/lit/ds/symlink/csd87313dms.pdf) |
| R11 · sense resistor | `WSL.pdf` | [Vishay WSL2512, document 30100](https://www.vishay.com/docs/30100/wsl.pdf) |
| D1, D2 · TVS | `PTVS5V5D1BL.pdf` | [Nexperia PTVS5V5D1BL](https://assets.nexperia.com/documents/data-sheet/PTVS5V5D1BL.pdf) |
| D3 · Schottky diode | `B5817WS.pdf` | [MDD B5817WS](https://jlcpcb.com/partdetail/C114023) |
| F1, F2 · fuses | `JFC0402.pdf` | [JDT JFC0402-1100FS](https://jlcpcb.com/partdetail/C136321) |
| TH1 · thermistor | `MF52A103F3950.pdf` | [SURGING MF52A103F3950](https://jlcpcb.com/partdetail/C5439706) |
| L1, L2 · inductors | `STC201610.pdf` | [LanTu Micro STC201610-1R0MT](https://jlcpcb.com/partdetail/C22468829) |
| R1 · charge setting | `UNI-ROYAL-0402.pdf` | [UNI-ROYAL 0402WGF5100TCE](https://jlcpcb.com/partdetail/C25123) |
| R2, R3, R9 · dividers | `Viking-ARG.pdf` | [Viking ARG02BTC1652](https://jlcpcb.com/partdetail/C2441158) and [ARG02BTC7321](https://jlcpcb.com/partdetail/C2684542) |
| R8 · feedback | `RT0402BRD0766K5L.pdf` | [Yageo RT0402BRD0766K5L](https://jlcpcb.com/partdetail/C852884) |
| C1 | `CL10A106MA8NRNC.pdf` | [Samsung 10 µF](https://jlcpcb.com/partdetail/C96446) |
| C2, C4, C11, C12, C14 | `CL05A105KA5NQNC.pdf` | [Samsung 1 µF](https://jlcpcb.com/partdetail/C52923) |
| C5 | `GRM31CR61A107MEA8L.pdf` | [Murata 100 µF](https://jlcpcb.com/partdetail/C883598) |
| C6 | `CL10A475KO8NNNC.pdf` | [Samsung 4.7 µF](https://jlcpcb.com/partdetail/C19666) |
| C7, C8, C9, C13 | `CL21A226MAQNNNE.pdf` | [Samsung 22 µF](https://jlcpcb.com/partdetail/C45783) |
| Package assembly | `SLUA271B.pdf` | [TI QFN and SON PCB Attachment, rev. C](https://www.ti.com/lit/an/slua271c/slua271c.pdf) |

The `SLUA271B.pdf` filename predates the revision C document used for the stencil review. See the [simulation setup](../sim/models/TLV62569P.md) for the separate TI transient model.

## Controller references

RDC's drawings are independent reconstructions. The [contact geometry](../hardware/contact/geometry.py) remains provisional. Measure a real controller before assigning the pads.

| Local reference filename | Source |
| --- | --- |
| `controller-1914-power-board.pdf` | [RDC · model 1914 top board](https://www.acidmods.com/RDC/XB1/Schematics/XB1%201914%20TOP%20BOARD.pdf) |
| `OEM-PnC-1556-schematic.pdf` | [RDC · model 1556 Play & Charge pack draft](https://www.acidmods.com/RDC/XB1/Schematics/XB1%201556%20PnC%20Pack%20DRAFT.pdf) |
| `controller-TPS61322.pdf` | [TI TPS61322 boost converter](https://www.ti.com/lit/ds/symlink/tps61322.pdf) |

## Earlier revisions

The earlier design studies also referenced [`TPS62825.pdf`](https://www.ti.com/lit/ds/symlink/tps62825.pdf), [`TPD1E10B06.pdf`](https://www.ti.com/product/TPD1E10B06), [`TFM201610GHM.pdf`](https://product.tdk.com/en/system/files/dam/doc/product/inductor/inductor/smd/catalog/inductor_commercial_power_tfm201610ghm_en.pdf) and [`C3216X5R1A107M160AC.pdf`](https://product.tdk.com/en/system/files/dam/doc/product/capacitor/ceramic/mlcc/charasheet/c3216x5r1a107m160ac.pdf). The comparison file `FS8205A.pdf` has no confirmed manufacturer link. Rev 2B uses the TI CSD87313DMS for Q1.
