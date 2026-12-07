# circuit2vult · Project memory and roadmap

Implementation baseline: `0f7c172`. Start here when resuming work. The goal is to turn electronic schematics into inspectable, portable Vult DSP for web instruments, firmware, game audio, plugins and DIY synthesizers. The first reference is the Korg Monotron Delay. The project is independent of Korg. Keep product copy and new developer documentation in English.

## Activate a development session

1. Work in the existing checkout. Read this file and the README, then check `git status -sb` and `git log -5 --oneline`. Preserve work in progress.
2. For a fresh machine, create a Python virtual environment, install `requirements.txt`, and run `npm ci` at the repository root. The browser build uses the locked vult 0.4.15 compiler.
3. Run `python -m unittest discover -s tests`. Start `python app.py` if the development server is not already listening on port 3000.
4. Open `http://localhost:3000/workbench` on the machine running the server. Upload [the vector RC fixture](examples/vector_rc.pdf), select **Generate model**, inspect the evidence, download the Vult and play the test signal. In Cloud, use the shared browser or a configured HTTP preview. A local address on Cloud belongs to that machine.
5. Pick the first unfinished milestone below. Before handing off, record the commit, fixture, command, observed result, unresolved assumptions and next experiment here. Distinguish newly measured results from historical observations.

## Working paths

| Input or feature | Current behavior | Code to inspect |
| --- | --- | --- |
| Web upload | The HTML workbench posts PDF bytes to `/analyze`. Python extracts the model and runs vultc for supported RC inputs. The browser shows evidence, provides the source download and runs the compiled filter. `/convert` returns the source directly. | `web/workbench.html`, `app.py`, `converter.py` |
| Explicit RC netlist | Reads one resistor and one capacitor with labeled nodes in selectable PDF text. Computes a bilinear low-pass or high-pass model at 48 kHz. A supported two-terminal VR exposes a resistance control. | `converter.py` |
| Vector RC drawing | Reads an isolated IEC rectangular resistor, parallel capacitor plates, orthogonal wires and nearby selectable IN, OUT, GND, designator and value labels. Traces connectivity and rejects unresolved terminals. | `vector_rc.py`, `tests/test_vector_rc.py` |
| Korg reference | A digest identifies the bundled PDF. Extraction collects candidate components, values, nets and block assignments. The reference generator assembles behavioral Vult models for oscillator, modulation, filter, delay and amplifier. Pin-level equivalence and hardware sound fidelity remain unverified. | `circuit2vult/`, especially `components.py`, `nets.py`, `blocks.py` and `vultgen/` |
| Playable lab | cyBORG Delay monotrem offers a ribbon, volume, LFO rate/depth/waveform, cutoff, delay time and feedback. Signal lab exposes the schematic, exact compiler input, fingerprints and complete HTML. The downloaded instrument can run independently; uploading a new PDF currently requires the service. | `web/lab.html.in`, `web/player-entry.vult`, `scripts/build_lab.py`, generated `monotron.html` |

The lab links to the [official schematic](https://www.korg.com/download/global/monotron_delay_schematic/monotron_DELAY_sch.pdf) and credits Korg. Conversion grants no third-party rights. Additional reference fixtures should carry source and usage information.

## Delivery history and evidence

- `5ceed53` introduced the upload service, supported RC conversion and the reference pipeline.
- `88f9243` delivered the playable standalone lab, source downloads and reproducible build. Prior Chromium checks observed nonzero audio and changes from the controls. Rebuild with `python scripts/build_lab.py --compiler node_modules/.bin/vultc` after editing the lab template or reference DSP.
- `488bf21` added the separate upload workbench, per-input evidence and compiled browser audition. `3a14ae6` linked the official schematic.
- `0f7c172` added geometric RC tracing. The regression fixture uses 10 kΩ and 100 nF. Changing it to 200 nF changes the generated coefficients and nominal cutoff from 159 to 79.6 Hz. A broken capacitor connection is rejected. Reference extraction now reads C21 as 3300 pF and distinguishes C43’s 100 µF capacitance from its 6.3 V rating.
- At this baseline both committed regression tests passed. A fresh HTTP upload of the vector fixture returned a low-pass model, the 159 Hz report and a compiled browser kernel. Those tests cover a small fixture; a hardware comparison and a broad annotated schematic corpus remain outstanding.

## Prioritized engineering plan

| Order | Deliverable | Acceptance experiment |
| --- | --- | --- |
| 1 | Establish electrical ground truth. Manually annotate a small Korg region around R71/C21 with page coordinates, units, pins, junctions and named nets. Record unknowns explicitly. | Compare extracted R71 and C21 values and **each terminal connection** against the annotation. Include a nearby competing label and a broken connection. Report mismatches individually. |
| 2 | Create one structured circuit representation for both readers. Separate PDF geometry, inferred topology and DSP generation. Carry source locations and confidence into the workbench. | Equivalent text and drawn RC fixtures yield the same pin graph and coefficients. Selecting an inferred part highlights its original location. Ambiguous connectivity blocks automatic export or requires explicit review. |
| 3 | Extend topology recognition with symbol orientation, segmented wires, junction dots, unconnected crossings and ground symbols. Add fixtures before extending matching rules. | Rotated and scaled copies preserve the graph. Adding a dot or opening a wire changes the graph in the expected way. Report recognition coverage and incorrect joins separately. |
| 4 | Generate DSP for small multi-element linear networks from the graph. Derive component-dependent coefficients and expose actual adjustable parameters. | Compare gain and phase against an analytic or independently simulated response at several frequencies. Alter one component and verify the predicted response change. |
| 5 | Improve the reference instrument one stage at a time. Track which parameters come from measured values, component models or manual tuning. | Benchmark the filter sweep, oscillator tuning, delay time and feedback decay against documented simulations or hardware recordings. Publish conditions, error and limitations per stage. |
| 6 | Make the web converter portable. First package the existing frontend and Python/Node service together. For a static-only version, prototype PDF parsing and compilation in a Web Worker, beginning with the RC fixture. | A clean install completes upload → evidence → Vult → playback. A static-only prototype must repeat the golden fixture offline, with matching coefficients and explicit errors for unsupported PDFs. |
| 7 | Prepare target integrations and releases. Add a modern audio worklet, parameter metadata and a small C/C++ host harness before building firmware, game or plugin examples. | Compare impulse responses across JS and native builds. Measure CPU and memory on the intended target, then release a versioned example with repeatable build commands. |

## Next session

The [bundled-example audit](docs/example-evidence.md) records the manual R71/C21 pin graph, the competing labels and the open-wire experiment for baseline `7bb715b`. Run `.venv/bin/python scripts/check_examples.py` to reproduce the RC value perturbations and reference generator comparison. Both RC components were recorded and independently changing either value changed the compiled response. The reference reports R71 and C21 values but lacks all four terminal connections. The next experiment is to recognize the resistor path, capacitor plates, bent wire paths and filled junctions in the annotated crop, then repeat the four terminal comparisons on the intact and open cases. Keep the existing RC upload and reference instrument working while adding coverage.

## Studio audit follow-up

The scoped R71/C21 audit now checks all four annotated terminals and both R73 terminals from PDF vector geometry. In the open-wire test the series terminals separate and the Studio offers no simulation for that case. The Studio and compiled Vult agree for the RC fixture and both value variants at 48 kHz. The Studio's isolated Korg branch with a 10 kΩ test load agrees with ngspice at five prewarped frequencies for both C21 values. The [verification details](docs/example-evidence.md#studio-verification-at-48-khz) record the measured errors and commands. The first shared topology model now covers supported linear PDF and text uploads, RC Vult generation, and the verified Korg branch. It preserves PDF points or text line numbers. The full Monotron extraction still needs broader symbol and wiring coverage. The instrument demonstration continues to use behavioral templates.
