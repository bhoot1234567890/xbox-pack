# Xbox Series controller battery pack

![Exploded CAD render of the Rev 2B battery pack, showing the keeper, two cells, power board, cover and contact board](docs/images/cover.png)

<p align="center">
  <a href="SPEC.md"><b>Specification</b></a> &nbsp; · &nbsp;
  <a href="docs/schematic.pdf"><b>Schematic PDF</b></a> &nbsp; · &nbsp;
  <a href="hardware/kicad/xbox-pack.kicad_pcb"><b>PCB</b></a> &nbsp; · &nbsp;
  <a href="case/stl/"><b>Case files</b></a> &nbsp; · &nbsp;
  <a href="fab/electrical-verification.md"><b>Test results</b></a> &nbsp; · &nbsp;
  <a href="#why-i-paused-the-build"><b>Cost</b></a> &nbsp; · &nbsp;
  <a href="#licensing"><b>Licensing</b></a>
</p>

I wanted to charge an Xbox Series controller through its own USB-C port and keep the back of the controller flush. That left a narrow space between two cylindrical cells for the electronics. The result is a **48 × 10 mm power board**, a separate contact board and a printed case that doubles as the battery cover. The design runs without firmware.

> [!WARNING]
> **Rev 2B is paused before physical validation.** The images are renders. The bay pinout and contact positions still need measurements, and the protection circuit still needs bench testing. Treat the fabrication archives as review files. Start with the [unpowered fit model](case/stl/fit_test.stl) and [measurement guide](SPEC.md#measure-before-ordering).

## Inside the pack

![Component side of the 48 × 10 mm two-layer power board, rendered from KiCad](docs/images/top.png)

The board sits between two parallel 14500 Li-ion cells. All 40 parts mount on one side. The tightest modeled clearance between a component and a cell is **0.26 mm**. The two [thermistor pads](docs/images/sensor.png) take hand-soldered leads after reflow. The renders show the bare lands and omit the remote bead, wiring, tabs and insulation.

| Function | Design choice |
| --- | --- |
| Charge while playing | The BQ24250 manages the controller’s 5 V input and shares power between the load and the battery. The design limits total input to 500 mA and targets 4.20 V charging. |
| Replace two AAs | The TLV62569P buck converter supplies 3.018 V nominal to the AA contacts. The assumed peak controller load is 0.8 A. |
| Protect the cells | A BQ29700 monitors the pack and drives two MOSFETs. A 50 mΩ shunt sets the current-sensing range. Each cell has its own 1 A fuse. |
| Monitor temperature | A cell-mounted thermistor and precision divider target charge cutoffs near 0 °C and 48 °C. Sensor faults and actual trip temperatures need testing. |

<table>
  <tr>
    <td width="50%"><a href="case/render/assembled.png"><img src="case/render/assembled.png" alt="Assembled pack viewed from inside the battery bay"></a></td>
    <td width="50%"><a href="case/render/installed.png"><img src="case/render/installed.png" alt="Back of the controller with the pack in place"></a></td>
  </tr>
  <tr>
    <td><b>Inside</b> · The carrier holds the contact board at the end of the cells.</td>
    <td><b>Outside</b> · The curved base replaces the original battery door.</td>
  </tr>
</table>

The [contact board](hardware/contact/contact.kicad_pcb) has no components. Its pads are named by position because the published pin orders disagree. The [board and case share one geometry file](hardware/contact/geometry.py) so a measurement correction can update both. The [printed jig](case/jig/print_plate.stl) is designed to capture those dimensions.

## Why I paused the build

At a batch of 100, the main board alone came to **about $6.17 each**. That still left the contact board, two cells, printed parts, welding, testing and packaging to pay for. I couldn’t make a small production run competitive at that cost, so I’m sharing the design and the numbers in case they help someone tackling a similar problem.

| Main power board | Estimated batch cost | Per board |
| --- | ---: | ---: |
| [5 prototypes](fab/rev2-cost-5.md) | $119.87 | $23.97 |
| [100 boards](fab/rev2b-cost-100.csv) | $617.27 | $6.17 |

The 100-board estimate includes $382.99 in components, $132 in X-ray inspection and $52.19 in feeder loading. Even eliminating the entire loading charge would save only **$0.52 per board**. The [component comparisons](fab/rev2-feeder-options.md) show why a cheaper part can change the protection behavior.

<details>
<summary>Pricing assumptions</summary>

The December 2026 estimates use JLCPCB Economic assembly, two copper layers and components on one side. They assume pooled X-ray billing for four packages on every board, the R16 feeder exemption and full yield. The [100-board estimate](fab/rev2b-cost-100.csv) uses five [20-up panels](fab/rev2-panel-plan.md). Freight, taxes, special handling, the contact PCB and final pack assembly are extra.

</details>

## What passed, and what remains

| Check | Rev 2B result |
| --- | --- |
| KiCad | [Schematic ERC](fab/erc.json), [main PCB DRC](fab/drc.json) and [contact PCB DRC](fab/contact-drc.json) reported zero violations. |
| Electrical models | [39 component checks and 431 simulation checks](fab/rev2-electrical-checks.txt) passed, including six converter load cases. |
| Enclosure | [23 mechanical checks](case/verify_case.py) passed with the original reference meshes. Actual fit and wire clearance are open. |
| Manufacturing | [Six strict warnings remain](fab/rev2-dfm.csv). The assembly frame supplies the fiducials. Five thermal vias under the charger need fabricator approval. |
| Assembly review | A [separate placement check](fab/rev2-secondary-checks.csv) reports ten errors on the individual board, covering nine edge clearances and the missing on-board fiducials. Confirm the panel and pad clearances with the assembler. |

Three things matter most before a powered prototype.

1. **Measure the bay.** Verify contact polarity, spring travel and 5 V availability under load. Check the full insertion path for unintended connections and backfeed.
2. **Test the protection circuit with a current-limited cell simulator.** Some modeled fault margins are below 1 mV. Check cutoff, recovery, sensor faults and thermal behavior before attaching cells.
3. **Check operation near empty.** At a 3.0 V cell voltage and 0.8 A load, one simulation gave **2.70 V** at the output. Confirm the controller stays on as the converter enters dropout.

The [verification report](fab/electrical-verification.md) describes model assumptions, the remaining assembly questions and the proposed bench tests.

## Explore or reproduce the design

With Python 3 and ngspice installed, run these checks from the repository root. The quick run skips the six converter simulations that require a separate TI model.

```sh
python3 sim/check_values.py
python3 sim/run_spice.py quick
```

| To change or inspect | Start here |
| --- | --- |
| Circuit and parts | [atopile entry point](hardware/ato/main.ato) · [modules](hardware/ato/modules/) · [BOM](fab/rev2-jlc-bom.csv) |
| Schematic and copper | [KiCad schematic](hardware/kicad/xbox-pack.kicad_sch) · [schematic generator](hardware/kicad/generate_schematic.py) · [layout generator](hardware/kicad/build_board.py) · [back of board](docs/images/back.png) |
| Mechanical design | [Case generator](case/build_case.py) · [assembly meshes](case/assembly/) · [reference scan setup](blender/README.md) |
| Simulations | [Protection model](sim/protection.py) · [full converter model setup](sim/models/TLV62569P.md) · [component references](datasheets/README.md) |

The schematic and board are generated. Edit the sources above before rebuilding. The [build sequence](AGENTS.md#this-project) uses the classic atopile 0.15 CLI, KiCad 10 and KiCad’s Python environment. The paths assume macOS. Rebuilding the case requires locally prepared scan meshes. The [printable STLs](case/stl/) can be inspected independently.

## Licensing

| What you want to reuse | License |
| --- | --- |
| Boards, schematics, original mechanical designs and the scripts that generate them | [CERN-OHL-S-2.0](LICENSES/CERN-OHL-S-2.0.txt) |
| Standalone simulation, verification and rendering tools | [MIT](LICENSES/MIT.txt) |
| Original documentation, illustrations and renders | [CC BY-SA 4.0](LICENSES/CC-BY-SA-4.0.txt) |

If you distribute a pack or board, give each recipient the complete source for the version you built or tell them where to get it. If you share a modified design, keep the notices, describe and date your changes, and share the covered design under the same hardware license.

The [file guide and attribution notes](LICENSE.md) explain which license applies to each path. Third-party rights, including rights in the controller scans and any geometry derived from them, remain with their owners. Check those permissions before reusing the case files.

---

Independent hardware project. Xbox is a trademark of Microsoft. Library symbols and footprints come from the [KiCad libraries](https://www.kicad.org/libraries/license/) and the custom parts in this project. Thanks to [Wesk](https://bitbuilt.net/forums/threads/xbox-series-controller.6799/) for the controller scans and [RDC](datasheets/README.md) for the reference schematics.
