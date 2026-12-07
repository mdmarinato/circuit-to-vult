# Circuit2DSP engineering plan

This is the project's roadmap and delivery record. It consolidates the original schematic-to-Vult plan, the repository history and the decisions made while integrating Circuit Studio. The implementation reviewed for this plan was `ca9d404` on `feat/circuit-studio`, with `main` at `7bb715b`. The baseline recheck passed 26 Python tests, the example checks, and the Chromium/Vult/ngspice suite. The eight phases describe the engineering sequence. Historical work may appear in a later phase when experiments preceded the supporting infrastructure.

| Phase | State | Deliverable |
| --- | --- | --- |
| [1. Foundation](#phase-1--project-foundation-and-reproducible-development) | Established | One repository, repeatable setup and a defined verification workflow |
| [2. Browser reference instrument](#phase-2--standalone-reference-instrument-and-vult-workbench) | Delivered | Playable standalone Korg reference and Vult export workbench |
| [3. Electrical ground truth](#phase-3--korg-ground-truth-and-scoped-pin-audit) | Verified for one branch | Annotated R71/C21/R73 topology, failure cases and SPICE reference |
| [4. Studio and shared graph](#phase-4--circuit-studio-shared-graph-and-source-provenance) | Delivered for supported inputs | Browser audit and simulation backed by the same graph as export |
| [5. Vector recognition](#phase-5--vector-topology-and-symbol-coverage) | In progress | More drawing conventions with explicit ambiguous and open-wire cases |
| [6. Generated linear DSP](#phase-6--graph-derived-linear-dsp-and-response-validation) | Verified for selected topologies | Vult generated from component values and validated against independent responses |
| [7. Korg fidelity and nonlinear stages](#phase-7--korg-stage-models-and-hardware-fidelity) | Planned beyond the isolated linear branch | Stage-level provenance, nonlinear models and measured fidelity |
| [8. Packaging and target integration](#phase-8--offline-packaging-native-hosts-and-release) | Planned | Offline conversion, native equivalence and integration with a real host |

## Phase 1 · Project foundation and reproducible development

**Delivered.** The project started in `a56519c`. Commit `5ceed53` added the browser upload service, PDF conversion, extraction stages and the reference schematic. Commit `7bb715b` recorded the first development handoff. The historical plan examined a ZIP and named `0f7c172` as its baseline. The current Git checkout contains the later Studio and audit work.

The product name is **Circuit2DSP**, the browser interface is **Circuit Studio**, and the first export target is **Vult**. The repository remains `mdmarinato/circuit-to-vult` and the package and pipeline retain `circuit2vult`. The earlier GitHub rename attempt returned HTTP 403. Keeping the current repository name also reflects the only verified export toolchain. Revisit a rename when there is a concrete reason, such as a second verified export target, and an authorized maintainer can update GitHub, remote URLs, links and Cloud configuration together. The agreed architecture uses this repository and its shared graph for future targets.

The [README](../README.md) owns setup and usage. Use Python 3.11 or newer, the pinned Python dependencies and `npm ci` for Vult 0.4.15. In the Cloud instance, setup, local uploads, dependency checks and the reproducible lab build were exercised. The saved Cloud configuration draft includes the install script and startup instructions. The draft still references `main` at the `circuit-to-vult` mount path. Publication of the saved environment version and restoration in a fresh task remain unverified. Development and verified product changes in this plan live on `feat/circuit-studio`.

**Working agreement.** Keep English documentation and interface copy. Make focused commits containing the fixture, assertion and implementation for each behavior change. Use a feature branch and review before integrating into `main`. Existing features remain on `feat/circuit-studio`. The original proposal's `v0.1-rc-vector` and per-phase tags were suggestions. No tags were present at the review baseline. Keep fixtures, especially committed `.cir` examples, under version control. Keep build and simulator scratch outputs outside the checkout or use narrow ignore rules for specific generated paths. Regenerate `monotron.html` when lab inputs change. Use a temporary build to verify reproducibility during unrelated work. [Licensing and credits](credits-and-licenses.md) records the current repository license status and third-party terms.

**Verification.** Run the unit, example and Studio suites using the [README commands](../README.md#verify-and-rebuild). Record the commit, input fixture, toolchain, measured result, tolerances and remaining assumptions. Handle a failed check before treating the associated milestone as delivered.

## Phase 2 · Standalone reference instrument and Vult workbench

**Delivered.** Commit `88f9243` delivered the offline **cyBORG Delay monotrem** instrument. Commit `488bf21` added the Workbench and pinned the Vult compiler. Commit `3a14ae6` linked the official Korg schematic. Commit `0f7c172` added an isolated vector RC example and improved extraction for reference capacitors, including C21 and C43.

- `/monotron` serves [the generated standalone instrument](../monotron.html). It includes a ribbon controller, volume, LFO rate, depth and waveform, filter cutoff, delay time and feedback. The Signal Lab carries the reference PDF, exact compiler input, generated JavaScript and SHA-256 fingerprints. Historical Chromium checks verified nonzero audio and changes from the controls.
- `/workbench` accepts schematic PDFs or text netlists for supported exports. It displays extraction evidence and generated source, auditions compiled models and offers **Export Vult**. `POST /analyze` supplies the evidence and compiled browser kernel for supported linear circuits. `POST /convert` returns the source download.
- `scripts/build_lab.py --compiler node_modules/.bin/vultc` builds the reference HTML from the behavioral model, lab template and Vult entry point. The last recorded reproducibility check produced byte-identical HTML with SHA-256 `dd6efd3e7f5a6c0b2bb64ba1b6a7768eb78c16c6d31e4c1da373f8e378c81648`.

**Boundary.** The bundled Korg file is recognized by its SHA-256 digest. Its full playable model uses behavioral templates. The diagram supplies audit evidence, while the templates supply the executable model. Physical hardware fidelity belongs to phase 7. The playable lab remains a useful reference as better stage models are developed.

## Phase 3 · Korg ground truth and scoped pin audit

**Delivered for a bounded region.** The bundled one-page vector [Korg schematic](../examples/monotron_DELAY_sch.pdf) is the reference. Commit `cae78bb` added the [annotated fixture](../fixtures/monotron/r71-c21.json), [source crop](../fixtures/monotron/r71-c21.png), and the scoped reader in `monotron_audit.py`. This is the implemented form of the original plan's proposed `r71_c21.truth.json`. The fixture records source, page, coordinates from the upper left, values, junctions, terminal assignments and open-wire geometry.

- **Electrical topology.** R71 (4.7 kΩ) and C21 (3300 pF) form a series branch in parallel with R73 (5.6 kΩ). The pins span three nodes. The `audio` label lies on the other side of R78. R73 and C19 supply nearby competing text. Compare the four R71/C21 terminals and the two R73 terminals individually.
- **Baseline finding.** The general extractor reported 142 candidates, 132 with value text and 63 with at least one connected pin. It missed all four R71/C21 terminal assignments and omitted the visible R51 and C19 candidates in that run. Doubling the extracted R71 or C21 value left the behavioral Vult statements unchanged. The source ZIP's count of 118 unique designators represents an earlier reported baseline. Candidate counts and validated inventories are different measurements. Suspect designators such as `C41748` and `C41749` still need manual review before a complete inventory can be claimed.
- **Scoped result.** The dedicated reader verifies the six annotated terminals on the intact drawing and reports missing, mismatched and open connections. The synthetic removal of one extracted wire segment separates R71-right from C21-left and disables branch simulation. Studio shows the crop, page, pin coordinates and status.
- **Response check.** Use an ideal input and an explicit 10 kΩ output test load. Compare gain and phase at 125, 500, 2000, 6000 and 12000 Hz for C21 at 3300 pF and 6600 pF, with ngspice frequencies prewarped for the bilinear model. The Studio comparison passed. The test fixture load is distinct from the surrounding hardware. For this parallel topology the acceptance measure is the predicted change in gain and phase as C21 varies. The first-order RC cutoff experiment is a separate fixture.

**Exit criterion.** Keep both the annotated graph and the failure cases reproducible. Extend manual ground truth stage by stage before relying on whole-page extraction. [Measured results and baseline comparison](example-evidence.md#korg-monotron-delay).

## Phase 4 · Circuit Studio, shared graph and source provenance

**Delivered for supported inputs.** The user-supplied standalone [Circuit Studio prototype](https://claude.ai/artifact/42CShHHt113KdDRZ4L6WNi) added a generic linear-circuit simulator. Its initial Node checks covered RC, RLC and Sallen-Key math. Browser behavior, audio and PDF reading still needed integrated checks at that point. Commit `2b4032b` integrated Studio with Python. Commit `0b70557` introduced the versioned shared graph in `circuit_graph.py`. Commit `fc0762c` linked component selection to terminal highlights on the source PDF.

- Hosted Studio accepts plain netlists, PDFs with a selectable `.netlist` block and supported vector RC drawings. Its parser and solver cover resistors, two-terminal variable resistors, capacitors, inductors and ideal op-amps. The simulator uses nodal equations with trapezoidal companion models and exposes model equations, component controls, live nodes and waveforms, and a selectable listening probe.
- PDF geometry, circuit connectivity, simulation and code generation have distinct stages. The shared graph carries component IDs and values, pins, nets, and source evidence as PDF coordinates or text line numbers. `POST /circuit-graph` serves the hosted Studio graph. `POST /netlist` remains available for the text interchange path. The Workbench exports compiled Vult separately. Studio's **Model equations** panel explains its solver equations.
- For the reference RC, a vector upload and equivalent text upload yield the same electrical graph. Tests compare the graph returned by Vult analysis with the graph used in Studio. Chromium checks the rendered overlay after a 270° rotation, downloads compiled source through the Workbench and rejects a later invalid upload while retaining the last valid model.

**Remaining.** Expand source-coordinate feedback to additional readers and stages, including inferred versus verified evidence and actionable unresolved connections. Use the same graph when developing another compiler target. Keep text, PDF and fixture workflows covered by the same equivalence tests.

## Phase 5 · Vector topology and symbol coverage

**In progress.** The current drawing reader handles an isolated RC low-pass or high-pass cell with an IEC rectangular resistor, parallel capacitor plates, orthogonal wires, selectable values and IN/OUT labels. Commit `8795b39` added rotation, scaling, T-junctions and crossing checks. Commit `7ef918e` added connected three-bar ground symbols alongside labeled GND. Commit `ca9d404` added open, stroked multi-segment wire paths.

- Fixtures cover 90°, 180° and 270° rotations, scales from 0.45× to 2.5×, grounded and disconnected leads, T-junctions, and marked and unmarked crossings. Unmarked four-way crosses keep the axes separate, including when the strokes are split at the crossing. A filled dot joins them. If it creates conflicting labeled nets, conversion stops.
- The three-bar ground symbol requires a lead at the center of its longest bar. A nearby detached symbol cannot ground the floating lead. Grounding an OUT net with conflicting evidence is rejected.
- Equivalent line segments and multi-vertex paths yield the same graph, terminal coordinates and Vult. A 0.25-point fixture gap stays open, and a PDF move operation does not add a physical segment. Diagonal wire paths remain outside current coverage.

**Next experiment.** Add one annotated alternative ground symbol or another capacitor orientation, including a nearby decoy or an open connection. Define the expected graph before changing the recognizer. Check rotated rendering and the existing ground, junction and crossing fixtures. Report supported cases, unresolved cases and incorrect joins separately. Review broader drawing conventions only as fixtures establish their behavior. [Vector evidence](example-evidence.md#vector-topology-fixtures) · [Multi-segment path evidence](example-evidence.md#multi-segment-vector-paths)

## Phase 6 · Graph-derived linear DSP and response validation

**Delivered for selected topologies.** The generator exports first-order RC low-pass and high-pass filters, including supported two-terminal VR control. Commit `fc0762c` added fixed [two-stage RC ladders](../examples/loaded_rc.cir) with an optional output load. Commit `d3c7e88` added [series RLC](../examples/series_rlc.cir) and [unity-gain Sallen-Key](../examples/sallen_key.cir) low-pass filters. These exports derive coefficients from the parsed graph at 48 kHz. The Sallen-Key topology uses an ideal unity-gain follower with documented pin order. Unsupported wiring is rejected.

| Experiment | Verified outcome |
| --- | --- |
| First-order RC, vector versus text and compiled Vult | Same graph and 4096-sample Studio impulse. Maximum Studio–Vult sample difference was 1.776 × 10⁻¹³. Doubling either R1 or C1 moved the measured digital cutoff from about 159.15 Hz to 79.58 Hz. |
| Loaded two-stage RC | Studio and compiled Vult agreed for 22 kΩ and 44 kΩ loads. Gain and phase agreed with ngspice within 0.01 dB and 0.1° at five frequencies. DC gain changed from 22/47 to 44/69. |
| Series RLC and Sallen-Key | Doubling the RLC inductance or the Sallen-Key feedback capacitance caused more than a 1 dB change at a checked frequency. Studio and Vult impulses agreed. Gain and phase matched ngspice within 0.01 dB and 0.1° at five frequencies. The Sallen-Key comparison used a high-gain dependent source as the reference follower. |
| Isolated Korg branch | Studio and ngspice agreed for the stated C21 values and test conditions in phase 3. A graph-derived Vult export for this particular parallel branch remains open. |

**Remaining.** Extend export beyond the fixed topologies only with validated graphs. Start with the isolated Korg parallel branch or a separately annotated multi-element linear circuit. Compare the existing MNA code in `circuit2vult/vultgen/linear.py` with the verified exporters before choosing a general integration. The full reference generator's MNA path remains unfinished. Preserve real parameter provenance and expose adjustable values where they are supported. For each extension, predeclare acceptance tolerances, compare impulse and gain/phase across Studio, compiled Vult and an analytic or SPICE reference, and verify a predicted change after varying a component. SPICE comparisons should use at least five suitable frequencies and state any prewarping.

## Phase 7 · Korg stage models and hardware fidelity

**Planned beyond the scoped linear check.** The current reference instrument has playable oscillator, modulation, filter, delay and amplifier models. The general pipeline has triage, geometry extraction, component detection, nets, repair, block classification, SPICE and validation modules alongside linear, nonlinear and behavioral Vult generators. Their presence in the repository does not establish full-circuit extraction, SPICE equivalence or hardware fidelity.

1. Annotate circuit blocks and confirm part identities against the schematic. Verify actual PT2399, amplifier and other device identities and pin roles rather than relying on template names. Confirm which parts of the VCF are linear before selecting a stage for graph-derived export.
2. Add explicit models for transistors, diodes and JFETs when required. Keep measured and inferred schematic values, explicit component models, hardware measurements and manually tuned parameters traceable to their respective sources. Validate linear and nonlinear sections separately before integrating them.
3. Rebuild the reference instrument stage by stage using verified models. Measure filter sweep, oscillator tuning, delay time and feedback decay. Compare against documented analog simulations or recordings under known conditions. Publish error bounds and remaining mismatches for each stage.
4. Compare the full instrument against physical hardware before claiming circuit or sound fidelity. Pin agreement, successful compilation and an audible result are separate checks. Preserve the existing playable reference and the current uploads throughout the transition.

**Acceptance.** Each promoted stage has annotated electrical evidence, a reproducible response test, declared uncertainty and a documented source for each meaningful parameter. Hardware fidelity requires physical measurements beyond the current software checks.

## Phase 8 · Offline packaging, native hosts and release

**Planned.** Circuit Studio HTML works offline for pasted or uploaded netlists. Standalone PDF text extraction currently loads PDF.js over the network. The hosted Python service handles supported drawn PDFs, and the downloadable Korg instrument is already self-contained for playback. The current browser audio path uses ScriptProcessorNode.

1. Package the Python/Node service and browser assets. Verify a clean install from upload through graph, evidence, Vult export and playback. Replace ScriptProcessorNode with AudioWorklet and add appropriate parameter metadata. Evaluate PDF parsing and compilation in a worker for the standalone converter. Repeat the golden RC case offline with matching coefficients and clear handling of unsupported PDFs before offering offline conversion.
2. Compile the same tested Vult circuit for JavaScript and C++. Use a small C/C++ host harness and the existing fixtures to compare impulse responses and parameter behavior. Document allocation, CPU, memory and real-time behavior. A Java exporter, if pursued, is a code target. VST3, AU or CLAP are plugin formats that can host a DSP core.
3. Integrate a single concrete destination once the native comparison passes. Firmware typically needs a C/C++ module behind the target's audio and control interfaces. Games may use a native plugin behind a Unity, Unreal, Wwise or FMOD integration. A DAW plugin may use C++ and a framework such as JUCE or iPlug2. Choose the target by its actual use case. Share the graph, compiler input and checks across outputs.
4. Prepare a versioned example and publish repeatable build and verification instructions. Review the project-wide license choice, Korg material, and third-party notices before distribution. Keep release tags tied to verified deliverables.

**Acceptance.** A clean machine repeats the offline workflow and the native equivalence test. A selected host meets its defined timing and resource constraints. Packaging, hardware claims, exports and publication each have independent evidence.

## Source crosswalk

| Source | Where its decisions and evidence are tracked |
| --- | --- |
| Original `plano-circuit2vult.md` attachment | Setup, Git proposals and ZIP baseline in phase 1. Its original phases 0–5 correspond to this plan's phases 3, 4, 5, 6 and 7, with nonlinear modeling and the full instrument grouped under phase 7. |
| Studio prototype and naming discussion | Standalone behavior and integration in phases 2, 4 and 8. Project, interface and export names in phase 1. |
| Former repository roadmap, project memory and five-phase discussion | The delivered capabilities are assigned to phases 2–6. The remaining work on vector coverage, linear export, Korg fidelity, offline packaging and native integration is assigned to phases 5–8. |
| Historical Git commits and latest validation | Delivery identifiers are referenced by phase. Measurements, commands and unresolved historical findings stay in [example evidence](example-evidence.md). Setup starts in the [README](../README.md), and attribution stays in [licensing and credits](credits-and-licenses.md). |

The proposed filenames `docs/MONOTRON_R71_C21.md`, `docs/ROADMAP.md` and `docs/CIRCUIT_STUDIO.md` belonged to an earlier plan snapshot. This repository uses the fixture, evidence document, README and this roadmap for those purposes.
