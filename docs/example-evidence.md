# Component-to-Vult evidence from the bundled PDFs

Run from the repository root after the setup in the README.

```sh
.venv/bin/python scripts/check_examples.py
```

The script uses temporary copies of the RC PDF, the locked Vult compiler, and Node to execute the generated filter. For the Korg reference, it runs the extraction and generation pipeline and then varies one extracted value at a time while holding the inferred nets and block assignments fixed.

## Vector RC

The drawing contains two components. The workbench reports both, with R1 between IN and OUT and C1 between OUT and ground. Each run matched the first three samples of the analytical 48 kHz bilinear response to an impulse.

| R1 | C1 | Nominal cutoff | First compiled impulse sample | Vult SHA-256 prefix |
| --- | --- | --- | --- | --- |
| 10 kΩ | 100 nF | 159.1549 Hz | 0.0103092784 | `87af9a59d8ad` |
| 20 kΩ | 100 nF | 79.5775 Hz | 0.0051813472 | `475ca22bb736` |
| 10 kΩ | 200 nF | 79.5775 Hz | 0.0051813472 | `475ca22bb736` |

The fixture variants update only one selectable value. Doubling either component doubles the RC time constant, so both edits produce the same new Vult source. The existing gap test verifies that an open capacitor connection is rejected.

## Korg Monotron Delay

The following baseline observations describe the general extractor at commit `7bb715b`. The dedicated audit results appear in [Studio verification at 48 kHz](#studio-verification-at-48-khz). [Bundled schematic](../examples/monotron_DELAY_sch.pdf), page 1. [Official source](https://www.korg.com/download/global/monotron_delay_schematic/monotron_DELAY_sch.pdf).

![Korg schematic crop showing R71 and C21 below R73, with the C18 and R65 junction at left and the R78 path to audio at right](../fixtures/monotron/r71-c21.png)

The crop spans `(550, 42, 790, 210)` in PDF points, with the origin at the top left. Approximate terminal positions below use the points where the illustrated device meets its lead. Left and right are local pin names assigned for this annotation.

| Terminal | Page point (x, y) | Expected connection traced on the drawing | Extracted connection |
| --- | --- | --- | --- |
| R71 left | (630.75, 188.82) | Left junction with R73 left and the C18/R65 junction | Missing |
| R71 right | (640.14, 188.82) | The short series wire to C21 left | Missing |
| C21 left | (654.19, 188.82) | The short series wire to R71 right | Missing |
| C21 right | (658.36, 188.82) | Right junction with R73 right and the lower end of R78 | Missing |

The filled junctions at approximately `(624.98, 174.93)` and `(666.70, 174.93)` connect both branches. The four terminals span three electrical nodes, with R71 right and C21 left sharing the middle node. The PDF gives those nodes no net labels. The printed `audio` label is on the other side of R78. The nearby R73 label and its 5.6 kΩ value belong to the parallel branch. The nearby C19 also reads 3300 pF and belongs to a separate branch.

The extractor returned 142 candidates, with value text for 132 and at least one connected pin for 63. A manual spot check confirmed R71 at 4.7 kΩ, C21 at 3300 pF and R73 at 5.6 kΩ. R51 (10 kΩ) and C19 (3300 pF) appear in the drawing and are missing from the candidate inventory. The counts describe that baseline run of the general extractor. A complete page annotation and pin-level accuracy measurement remain open.

For the open-wire experiment, removing only the horizontal segment from x=642.36 to x=649.32 at y=188.82 in the extraction JSON should split the R71-right/C21-left connection into two dangling leads. Rerunning `nets.py` changed the intermediate wire grouping, but all four target terminals were missing in both runs, so the two terminal graphs could not be compared.

Both R71 and C21 appear in the generated source's component comments. Doubling each value independently left the executable Vult statements unchanged. This reference follows behavioral block templates. The later scoped audit recovered the four target terminals and measured the value-dependent response of the isolated branch. The full behavioral generator still follows its templates.

## Studio verification at 48 kHz

Run `.venv/bin/python scripts/check_studio.py` from the repository root. This check needs Node with Playwright available, Chromium (set `CHROMIUM_PATH` to override `/usr/bin/chromium`), the locked Vult compiler, and the ngspice shared library (`libngspice.so.0` on Debian). It starts a temporary HTTP server and uses the browser's actual Studio solver.

- Each vector RC PDF and its equivalent text netlist produced the same component graph and the same 4096-sample impulse. The maximum sample difference against compiled Vult was 1.776 × 10⁻¹³. The digital cutoffs were 159.1492 Hz at 10 kΩ / 100 nF and 79.5768 Hz when either value was doubled. Gain was −3.0103 dB at each corresponding cutoff.
- The [annotated fixture](../fixtures/monotron/r71-c21.json) supplies terminal coordinates and expected connectivity. The scoped audit follows vector lines and path edges in the crop from those coordinates. It verified the four R71/C21 terminals and both R73 terminals on the intact PDF. The synthetic open-wire case removes exactly one extracted segment, separates the series terminals, and disables branch simulation. Regression tests also cover a missing terminal and an unintended join.
- With an ideal input source and an explicit 10 kΩ test load at OUT, the Studio matched ngspice to within 5.937 × 10⁻⁹ dB and 6.389 × 10⁻⁹° in the observed run. Both C21 values (3300 pF and 6600 pF) were compared at 125, 500, 2000, 6000 and 12000 Hz. The ngspice analog frequencies were prewarped to account for the Studio's bilinear transform. This comparison covers the isolated passive branch under the stated test conditions. The package does not model the surrounding VCF or the full hardware circuit through this audit.


The hosted Studio and RC Vult generator now share a versioned circuit graph. The Chromium check compares PDF and text topology through their actual upload paths, checks terminal coordinates and text line numbers, and confirms that the PDF graph used by the Studio is the one returned by Vult analysis. The Korg audit only passes a graph to the solver when all inspected terminals match.

## Vector topology fixtures

`tests/test_vector_topology.py` builds small vector PDFs with known wiring. The 90°, 180° and 270° page rotations and the 0.45× and 2.5× scale variants retain the original RC graph and byte-identical Vult source. An unmarked crossing keeps OUT and ground separate whether the two wires are continuous or split at the intersection. A filled dot at the same crossing joins the wires, so the converter reports conflicting labels. A T-junction connects when a wire ends in the middle of another segment. These fixtures cover the isolated RC reader. Additional symbol families and broader drawing conventions are listed in the [roadmap](roadmap.md).


A three-bar ground symbol can replace the GND label in the same vector fixtures. Its lead must physically end on the center of the longest bar. The symbol preserves the graph and Vult source under quarter-turn rotation and uniform resizing. A 0.25-point gap leaves the capacitor lead ungrounded and blocks conversion. Grounding the labeled output also blocks conversion because the net assignments disagree.


## PDF overlay and loaded RC ladder

The Chromium check uploads a 270° vector PDF, selects C1, and checks that both overlay markers coincide with the schematic ink at the extracted terminal coordinates. The Studio renders the uploaded page through the Python service and displays points in the same rotated page coordinate system.

The [loaded ladder](../examples/loaded_rc.cir) uses two series resistors and a capacitor to ground at each stage. The Vult export includes the effect of the optional output load. At 48 kHz, maximum Studio–Vult impulse differences were 2.051 × 10⁻¹⁴ with a 22 kΩ load and 5.175 × 10⁻¹⁴ with 44 kΩ. Both loads agreed with ngspice within 0.01 dB and 0.1° at the five prewarped frequencies used by the audit. The measured DC gain changed from 22/47 to 44/69, matching the resistive divider. Chromium also verified the Workbench Vult download.


## Series RLC and unity-gain Sallen-Key

Both fixed low-pass topologies now export through the Workbench. The exporter derives the analog denominator from the graph, applies the bilinear transform at 48 kHz, and emits a two-state Vult filter. The Sallen-Key op-amp uses the Studio netlist order `O1 output inverting_input noninverting_input`. It must be wired as an ideal unity-gain follower.

The Chromium check doubles L1 from 100 mH to 200 mH in the [series RLC](../examples/series_rlc.cir) and doubles the feedback capacitor from 20 nF to 40 nF in the [Sallen-Key](../examples/sallen_key.cir). Each circuit retains unity DC gain and changes by more than 1 dB at one or more checked frequencies. The comparison uses the first 4096 impulse samples and ngspice at five prewarped frequencies. The ngspice Sallen-Key uses a dependent voltage source with gain 10⁹ to approximate the ideal follower.

| Circuit | Largest Studio–Vult sample difference | Largest Vult–ngspice gain difference | Largest phase difference |
| --- | ---: | ---: | ---: |
| Series RLC | 2.186 × 10⁻¹¹ | 3.290 × 10⁻⁸ dB | 6.968 × 10⁻⁸° |
| Unity-gain Sallen-Key | 8.444 × 10⁻¹² | 3.940 × 10⁻⁸ dB | 1.560 × 10⁻⁷° |

The browser check also downloads both Vult files through the Workbench. These results cover the stated topologies and component variants.


## Multi-segment vector paths

The synthetic RC fixture routes the lead to C1 through an orthogonal detour. Encoding the same route as separate line segments or as one stroked PDF path produces identical source coordinates, graph connectivity and Vult code. The comparison covers the original, rotated and rescaled fixtures. A 0.25-point gap leaves the wire unresolved, and a PDF move operation within a painted path does not bridge separate subpaths. Diagonal paths remain outside the supported drawing conventions. The Chromium check also tests the rotated terminal overlay and confirms that the gapped upload returns an error while the last valid schematic remains visible.
