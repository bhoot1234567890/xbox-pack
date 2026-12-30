# Rev 2B routed assembly frames

**For CAM review only.** Five copies of the [single-board frame](../hardware/kicad/build/rev2-prototype-review.zip) give the [five-prototype estimate](rev2-cost-5.md). Five copies of the [20-up panel](../hardware/kicad/build/rev2-panel-review.zip) give 100 positions before rejects. Do not use the previous through-hole sensor artwork.

Both variants use one assembly side and 0.80 mm two-layer green FR-4 with 1 oz copper and lead-free HASL. Confirm [Economic assembly](https://jlcpcb.com/capabilities/pcb-assembly-capabilities), tab locations, frame stiffness, stencil process, lead work and the cost of fixture-supported flush depaneling. Ask the vendor to approve the [TH1 instructions](th1-review.md) and the [mask and thermal pad details](electrical-verification.md#artwork-and-assembly-evidence). Specify X-ray on U1, U2, U3 and Q1 for every board.

## Single-board prototype frame

Viewed from the top left, the 68 × 30 mm frame has one board at (34, 15) with the contact end on the left and 8.40 mm minimum rail width. The 1.60 mm route and support details match the array below. The fiducials are at (3.85, 3.85), (64.15, 3.85) and (3.85, 26.15). The tooling holes are at (3.85, 8), (64.15, 8) and (64.15, 22). Use the 42 original designators and the frame-specific placement file inside the ZIP.

## 20-up array

![Dimensioned panel and support details](rev2-panel-plan.svg)

### Array and registration

All dimensions are in mm. View the component face with the origin at the upper left. X increases rightward and Y downward. Keep every circuit at 0° with the contact end to the left.

| Feature | Nominal geometry |
|---|---|
| Circuit | 48 × 10 with R0.50 corners |
| Board centres | X = 33.40 and 86.60, Y = 11.60 + 15.20 × row for rows 0–9 |
| Routing | 1.60 clear lane around each circuit interrupted by two tabs, R0.80 slot ends |
| Frame | 7.80 side rails, 5.00 end rails, 2.00 central spine and nine 2.00 cross webs |
| Three front fiducials | Ø1 bare copper, Ø3 mask opening, no paste. Centres (3.85, 3.85), (116.15, 3.85), (3.85, 156.15) |
| Three tooling holes | Ø1.152 unplated at (3.85, 8), (116.15, 8) and (116.15, 152). Ø1.448 mask openings on both faces, no paste |

The [Economic PCBA tooling rules](https://jlcpcb.com/help/article/how-to-add-tooling-holes-for-pcb-assembly-order) specify 0.148 mm radial mask expansion. Keep the rail markers clear of other copper and legend. The array and marker positions were checked against the [rail guidance](https://jlcpcb.com/help/article/specifications-for-adding-process-edges-and-positioning-holes) and [routing limits](https://jlcpcb.com/capabilities/pcb-capabilities). Board labels and chevrons in the drawing are annotations only.

## Tab locations and finishing

Use **board-centred** coordinates below. The lower support is on the [specified edge](../SPEC.md#mechanical-from-the-3d-scan) between TH1 and Q1. The second support is a proposed exception on the opposite edge to limit twisting of the 48 mm board. Confirm both locations with the assembler. A single support would leave a long unsupported end.

| Support | Tab centre x | Hole-row y | Copper exclusion on both layers inside finished board |
|---|---:|---:|---|
| Lower | +15.30 | +5.80 | x from +12.65 to +17.95 and y &gt; +4.40 |
| Upper | −13.55 | −5.80 | x from −16.20 to −10.90 and y &lt; −4.40 |

Each 5.20-wide neck has five Ø0.60 unplated holes at x offsets of −1.90, −0.95, 0, +0.95 and +1.90. The 0.35 hole gaps follow the [mouse-bite guide](https://jlcpcb.com/blog/mouse-bite-panelization-guide). The 40 tabs in the array contain 200 holes. The two tabs in the prototype frame contain 10 holes. Place each row halfway across its sacrificial tab, leaving 0.50 from the nearest hole wall to the finished edge. Confirm CAM preserves that offset and the staggered supports. Moving holes onto the outline would leave scallops.

Fixture each board for flush routing after assembly and before attaching cells. Avoid flexing or snapping near ceramic capacitors. A proposed Ø1.20 cutter centred 0.60 outside the finished edge leaves 0.40 to the support web. Verify tool access, including the shank and fixture, and cut through both rounded shoulders. Require at most 0.10 inward trim error to retain 0.22 from 0.32 artwork clearance. Check burrs, final size, terminal clearance and case fit on a sample panel.

## CAM review set

[The panel generator](../hardware/kicad/build_panel.py) makes both review ZIPs from new plots. Run `uv run hardware/kicad/build_panel.py` after the root build and refilled DRC. The single-board [BOM](rev2-jlc-bom.csv) and [CPL](rev2-cpl.csv) use KiCad's absolute plot origin. Use the files inside the corresponding frame ZIP together. Each CPL uses the lower left of its frame as the origin, with Y up. Subtract drawing Y from the frame height. The array includes all 840 references already. TH1 stays in the parts list for manual assembly after reflow and has no paste. Keep TH1 out of automatic placement.

The generator checks all seven repeated layers by reading the flattened Gerbers back and comparing object bounds at each site. It checks the profile slots, tabs, drill coordinates and BOM reference sets. The assembly preview still needs independent pin-1, polarity, feeder rotation and stencil approval. The [JLCPCB KiCad guide](https://jlcpcb.com/help/article/how-to-generate-the-bom-and-centroid-file-from-kicad) describes the order preview.

| Readback per frame | Single board | 20-up array |
|---|---:|---:|
| Closed routes / support tabs | 2 / 2 | 40 / 40 |
| Plated holes, all vias | 77 | 1,540 |
| Unplated holes, including 3 tooling holes | 13 | 203 |
| Front / rear mask features | 143 / 3 | 2,746 / 3 |
| Stencil apertures | 120 | 2,400 |
| SMT placements / manual sensors | 39 / 1 | 780 / 20 |
| X-ray sites at four per circuit | 4 | 80 |

Only the three tooling holes have mask openings on the back of each frame. The finished board has no rear openings. The archive CRCs and the single-board SHA-256 recorded in both review notes matched the final KiCad board.

Gerbonara reported an extra argument in KiCad's RoundRect macro during rendering. All round-rectangle definitions used a trailing zero. The readback retained the shapes and dimensions. Confirm the supplier's rendering and check the first panel before repeating the run.

![Top copper, mask, routing and rails from the panel Gerbers](rev2-panel-preview.png)
