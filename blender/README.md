# Controller reference meshes

The [printed parts](../case/stl/) and [assembly renders](../case/render/) are ready to inspect. Rebuilding the case or running its fit checks requires two local reference meshes. The PCB and electrical simulations run independently of these scans.

## Source and preparation

Download the back shell and battery cover from [Wesk’s Xbox Series Controller scans on BitBuilt](https://bitbuilt.net/forums/threads/xbox-series-controller.6799/). Wesk provides these scans for reference and cautions that occluded features can contain artifacts. The original scans and the two processed reference meshes are omitted from this snapshot.

1. Import `Back Shell.stl` and `Battery Cover.stl` into a mesh editor in millimetres. The files have separate coordinate frames. Renaming them alone will leave the battery bay outside the case generator’s working volume.
2. Align both meshes to the pack. Put the origin halfway between the cell centres, halfway along their length. Positive X runs along the cells toward the contact board, positive Y toward the triggers and positive Z into the controller. The two cell axes run through Y = ±7.73644 mm at Z = 0. See [params.json](params.json) for the original dimensions.
3. Preserve the bay walls, latch and cover lip when cleaning or simplifying the meshes. Check for closed solids, apply the transforms and export binary STL files here as `shell.stl` and `cover.stl`. The [case generator](../case/build_case.py) applies its own small seating correction to the cover. Avoid applying that correction twice.
4. From the repository root, run `blender -b -P blender/check.py` to inspect the geometry. Then run `(cd case && python3 verify_case.py)` before regenerating the parts. The Blender script writes a local scene and preview images.

## Reference dimensions

These are the bounds of the prepared inputs in millimetres, rounded to 0.01 mm. Use them to catch unit, axis and offset mistakes. Matching bounds alone cannot establish fit.

| File | X range | Y range | Z range | Triangles |
| --- | ---: | ---: | ---: | ---: |
| `shell.stl` | −75.56 to 74.58 | −71.04 to 20.38 | −41.45 to 14.54 | 1,377,398 |
| `cover.stl` | −28.51 to 27.76 | −23.82 to 20.44 | −10.36 to 9.04 | 108,660 |

The precise registration and simplification recipe is unavailable. A fresh preparation may give different clearances and test results. Verify the [physical measurements](../SPEC.md#measure-before-ordering) on the intended controller.

<details>
<summary>SHA-256 fingerprints of the original and prepared inputs</summary>

```text
57ed51ee0ae2cf70bf4d438082601219d782f7fecaca3cc2cb6c1f1f280d06c4  Back Shell.stl
a050e50289c9b8c23daa0f1defa22538b4ff2f353200a2562962320c6d8b8340  Battery Cover.stl
0d0c11c6ae4f8a1bbcb0da66a8bd4abbd2c6a23762ce9bf54c8a331c63fd9378  shell.stl
febee1654121e1bc8fed48487dd438b858f8165386a29bf28bc6b589e9c55e2d  cover.stl
```

</details>
