# Fidelity roadmap and qualification record

Updated 2026-12-07 through implementation commit `99d6e8d`. This is the current implementation backlog. See the [project checkpoint](PROJECT_CHECKPOINT.md) for the implementation snapshot and external references. The original proposal defines phases 0–8. The engineering plan describes experiments and proposed tolerances. [Original proposal](history/CIRCUIT2VULT_UPGRADE_PLAN.md) · [Engineering plan](../CIRCUIT_FIDELITY_PLAN.md)

**Current result.** A supported vector drawing of a loaded RC cascade yields the expected five components and nets. Its compiled 48 kHz Vult response agrees with the independent SPICE deck under the conditions below. The complete Monotron plays through a digest-selected behavioral model. Its component coverage, electrical equivalence and hardware fidelity remain open.

The submitted audit adds proof-of-concept gates for parameter provenance, visual navigation, calibrated audio comparison and distribution. Its findings are mapped to the current implementation and delivery order in the [audit reconciliation](AUDIT_RECONCILIATION.md).

## The 1:1 target

| Level | Evidence required for a named circuit and operating range | Current evidence |
| --- | --- | --- |
| L0 · Topology | Compare every required device, value, ordered or interchangeable terminals, port and net against an independently annotated reference. Detect deliberate opens and shorts. | Golden RC graphs and a local R71/C21/R73 crop. The crop uses manually located terminals and needs independent review. |
| L1 · Component mapping | Trace each reference designator to its source location, pins and generated stamp or block. List omissions, approximations and reasons. Reject duplicate ownership and unaccounted parts. | The passive CLI emits per-refdes stamp, bypass and net-merge operations tied to the generated source hash. For supported vector RC networks, the workbench pairs PDF terminal markers with the selected component’s solver operations and exports coverage for the current compilation. Full PDF-to-code coverage and a Monotron parts map are pending. |
| L2 · Electrical behavior | Execute compiled Vult and an independent reference under the same input, load, rail and control conditions. Record error, frequency mapping and tolerances. | Passive RC cases at 48 kHz. Active blocks, control trajectories and the full instrument still need qualification. |
| L3 · Hardware | Compare held-out calibrated measurements from an identified hardware revision. Record uncertainty and parameter provenance per block. | Pending access to physical measurements, calibration metadata and rights to distribute captures. |

## Four deliveries

| Delivery and original phases | Implemented and exercised | Outstanding work and exit condition |
| --- | --- | --- |
| **1. Verifiable schematic reading** · 0, 1, 2, part of 6 | Phase 0 audit and regression baseline. Phase 1 single-cell RC schema, SPICE export and executable comparison. Single-page orthogonal RC drawings, explicit internal nets, filled junctions, upload and local crop tests. | Extend the schema to multiple components, numbered pins, nets, provenance and unresolved candidates. Implement a declarative symbol library, rotations, mirrored and unfamiliar drawings, rails, off-page links and hierarchy. Publish per-item ERC diagnostics. Pass exact pin-graph comparison on held-out fixtures with deliberate opens, shorts and distractor labels. |
| **2. Qualified component models** · 3, 4 | Passive RC network solver with source and load impedance. Fixed-position three-terminal potentiometer including exact end stops. Two-terminal variable resistance on the first-order text route. | Extend passive coverage to the remaining backends, implement dynamic three-terminal controls, inductors, controlled sources, active filters, diode/LED/Zener, BJT, FET, op-amp/OTA and switch models. Add bounded nonlinear solves, overload recovery, stability and aliasing tests. Qualify each model with independent graphs, SPICE decks and tolerances before composing larger stages. |
| **3. Generic Monotron and inspectable workbench** · 5, remainder of 6 | Local Monotron pin-tracing experiment. Reference upload, offline behavioral player, original page overlay, RC component selection, editable values and nets, digest-bound correction files, recompilation and downloadable passive solver coverage. The CLI exports Vult and provenance alongside the graph and SPICE deck. | Recover unresolved symbols through review, extend pin and model coverage to active stages, expose SPICE plots, and generate the full Monotron parts map. Identify the actual delay IC and operating circuit from the schematic and datasheet. Qualify VCO, LFO, VCF, delay, mix and output stages. Retire digest-based routing after the generic upload meets its graph and electrical gates. |
| **4. Inputs, targets and physical qualification** · 7, 8 | CLI imports fixed-RC SPICE and KiCad XML. KiCad supplies numbered pin-to-net assignments and explicit potentiometer positions. Compiled JavaScript runs in Node and the browser. The loaded cascade passed AC and step comparisons at 44.1, 48 and 96 kHz in Node. | Expand supported import dialects, raster/OCR and human review. Measure native C++ parity, broader sample-rate and target coverage, latency, memory, p99 block time and failure behavior on named targets. Add calibrated WAV capture comparison and held-out hardware trials. Firmware, game and plugin integration remain release targets. |

The passive coverage milestone passed an end-to-end browser check on the loaded cascade. Selecting R3 showed its 10 kΩ contribution. Correcting it to 2.2 kΩ updated the solver operation and the downloaded manifest matched the corrected Vult source digest.

## Interim proof of concept

The loaded-cascade gate compares PDF topology directly with a reproducible KiCad export, then checks compiled Vult against independent SPICE. The report links the numbered KiCad pins, PDF and schematic hashes, and per-component solver operations. Circuit Studio now accepts supported vector RC PDFs through the Python backend and visualizes the resulting netlist in a live JavaScript solver. The external vc-LFO schematic and KiCad BOM provide a held-out extraction target with an 80-designator baseline. The legacy detector recovered zero designators. A separate OCR experiment found 58 matching plain-text tokens. The spatial audit recovered 56 exact OCR words with bounding boxes for vc-LFO and all three labels in the annotated Korg crop. Combining 150, 300 and 600 dpi passes increased the vc-LFO total to 66 of 80 designators, with 17 unexpected strings. Proximity review finds the expected value among five nearby words for 51 of 59 OCR designators at 600 dpi and all three native labels in the Korg crop. Full-sheet value, terminal and net coverage remains unverified for both circuits. [Studio evidence and gaps](CIRCUIT_STUDIO.md)

The Sallen–Key electrical prototype is available through the CLI with four explicit values. The unity-gain ideal follower cases with C2 at 22 nF and 44 nF passed the 48 kHz AC and step gates against an independent SPICE deck. Peak step error was 2.78 mV. Selectable-text PDFs now pass through topology recognition with ordered follower terminals and passive role evidence. The nominal case and a doubled shunt capacitance are compiled from generated PDFs and compared against independent SPICE decks. The vector drawing path still needs follower symbol and pin recognition, plus schematic-to-code traceability. [CLI](../scripts/build_rc_network.py) · [SPICE fixture](../tests/corpus/rc/sallen_key.cir)


The reference upload evidence, Vult export, standalone player and build command now label the behavioral DSP as a reference template. The CI verification gate doubles C1 in the cascade PDF from 100 nF to 200 nF and checks the extracted graph, executable Vult and compiled response against an independently edited ngspice deck. The mutation added 2.17 dB of attenuation near 1 kHz at 48 kHz. Extend the sensitivity gate to each additional block claimed as circuit-derived. Change an electrically relevant value in a fixture, assert a change in executable Vult and confirm the expected change in compiled response against an independent reference. Exclude metadata-only changes from that evidence.

Qualify a held-out RC cascade PDF and a held-out Sallen–Key low-pass PDF with exact pin topology, the sensitivity gate, a schematic-to-code view and an independent SPICE comparison. Apply the existing stricter RC limits to the cascade. Use the proposed 1 dB gain limit for Sallen–Key as a starting criterion and specify the comparison band, operating conditions and phase/transient limits before qualifying it. Then apply the same evidence sequence to the Monotron VCF before claiming full-instrument fidelity. Advance the potentiometer and active-device work in parallel where their fixtures permit. [ZIP source audit](history/ZIP_SOURCE_AUDIT.md)

## Remaining implementation queue

| Order | Deliverable | First acceptance test |
| --- | --- | --- |
| 2 | Three-terminal potentiometer from vector PDF to live control | Recover all three physical pins over orientation variants. Compare a compiled sweep and both endpoints under load with a time-varying independent reference. Preserve the existing fixed-position goldens. |
| 3 | Generalized IR, pending-item review and corpus expansion | Round-trip an uncertain value and ambiguous junction through review. Record source hash, page, geometry, candidates and resolved graph. Add scale/rotation and generated round-trip cases. |
| 4 | Active-device reference suite | Start with an independently described diode clipper, then a loaded active filter, BJT stage and relaxation oscillator. Compare DC, transient, harmonic and operating-range results before advancing each device. |
| 5 | Generic reference instrument | Independently review the R71/C21 annotation. Extend block by block, including rails and loading. Require complete parts accounting, explicit behavioral approximations and documented L2 results before switching the upload path. |
| 6 | Broader inputs, runtime targets and hardware | Establish raster fixtures and native baselines. Acquire revision-specific hardware captures and document calibration and uncertainty before making L3 claims. |

The legacy generator and validator contain unfinished MNA emission and placeholder AC results. Use the compiled comparison runner for current electrical qualification. [Audit](AUDIT.md) · [Executable comparator](../scripts/verify_rc_spice.py) · [Monotron crop](MONOTRON_R71_C21.md)

## Reproduce the development baseline

Install Python and npm dependencies as described in the README, install the test dependencies and provide ngspice. Run `make verify` from the repository root. The Makefile also exposes `test`, `smoke`, `spice` and `standalone` individually. Override `PYTHON`, `NGSPICE` or `REPORT_DIR` when needed. CI invokes the same target and uploads the electrical report. [Setup](../README.md) · [Makefile](../Makefile) · [CI](../.github/workflows/checks.yml)

| Local check on 2026-12-07 | Observed outcome |
| --- | --- |
| Unit suite | 28 passed. Covers RC parsing, topology, corrections at the graph level where applicable, vector/crop regressions, potentiometer positions, passive component coverage and import constraints. |
| HTTP smoke and compiled playback | Bundled pages, uploads and correction requests passed. The harness checked solver operations and source hashes on upload and correction, executed the RC and behavioral Monotron kernels and checked invalid inputs. The electrical runner also checks that the PDF and Vult hashes match the exported provenance, with geometry and solver coverage for all five cascade components. |
| ngspice 44.2 and compiled Vult | 16 report entries covering RC LP/HP, the ladder, its C1 PDF mutation and two loading variants, two import paths, four pot positions and two ideal Sallen–Key cases. Each AC comparison uses 37 analog points from 20 Hz to 20 kHz, bilinear-mapped to the case’s digital response. The default is 48 kHz, with additional cascade cases at 44.1 and 96 kHz. Gain/phase limits are 0.01 dB and 0.1°. Pot endpoint comparisons use absolute complex gain error. |
| Transient | Peak error across the three ladders was 1.78 mV over the first 4 ms of a 1 V step, within the 5 mV limit. The nominal ladder reached 2.05 mV at 44.1 kHz and 0.52 mV at 96 kHz. |
| Offline artifact | The rebuilt standalone instrument matched the versioned HTML byte for byte. |

The current run writes detailed results to `build/verification/rc-spice.json`. The local run and hosted CI are separate observations. Benchmarks for nonlinear devices, physical hardware and native performance still require their own reports.

## Handoff and optimization

For each change, record the supported input, circuit fixture, independent expectation, command, tool versions and measured outcome. Update this roadmap when the corresponding gate passes. Keep user-facing instructions in the README, engineering rationale in the fidelity plan, and session conventions in project memory. For optimization, save the baseline response and cost on the same target, rerun correctness gates after the change and report both numerical drift and performance.
