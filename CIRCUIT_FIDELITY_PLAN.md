# Circuit-to-DSP fidelity implementation plan

This document describes the engineering methods and proposed qualification budgets. Original phase numbers, implementation status, current thresholds and the ordered backlog are maintained in the [fidelity roadmap](docs/ROADMAP.md).

## Goal

Read an electronic schematic, recover its electrical connectivity with evidence, and generate executable Vult DSP whose behavior agrees with a defined analog reference. Use the bundled RC examples to validate the complete pipeline and the Korg Monotron Delay as the first hardware benchmark. Preserve the existing browser converter and standalone instrument throughout the migration.

Define “1:1” at three levels. Each level has its own evidence and release gate.

| Level | What must agree | Evidence |
| --- | --- | --- |
| Schematic | Reference designators, pin numbers, values, polarity, net membership and port names | Independently annotated schematic and exact comparison of canonical pin graphs |
| Electrical model | DC bias, small-signal gain and phase, transient behavior and nonlinear response under specified input, load and supply conditions | Analytical circuits, independent SPICE decks and calibrated hardware measurements |
| Digital port | Compiled DSP reproduces the validated model at a documented sample rate, latency and resource budget | Automated comparisons of compiled outputs and real-time benchmarks |

A schematic describes connectivity and nominal parts. Device tolerances, supply behavior, parasitics, undocumented IC internals and unit-to-unit variation require measurements or documented assumptions. Scope every fidelity claim by model, hardware revision, operating conditions, frequency range and target.

## Historical starting point

- `converter.py` parses one RC cell from selectable PDF text or consumes the geometric reader in `vector_rc.py`. It derives first-order low-pass or high-pass coefficients at 48 kHz. The vector path is specialized to the supported symbols and wiring conventions.
- The bundled reference PDF takes a SHA-256 branch. `circuit2vult/circuit2vult.py` runs extraction and block generation. `circuit2vult/vultgen/generator.py` selects behavioral models by block. A successful reference conversion demonstrates that workflow and leaves pin-level and hardware fidelity open.
- `extract.py`, `components.py`, `nets.py` and `repair.py` already cover geometry, part candidates, connectivity and diagnostics. Reuse the extraction structures where appropriate. Audit proximity-based pin assignment, endpoint-only wire matching, inferred IC pins and automatic repairs before treating their results as electrical facts.
- `spice.py` and `vultgen/linear.py` provide a starting point for SPICE export and modified nodal analysis (MNA). The general MNA-to-Vult path and parts of `validate.py` contain placeholders. Wire actual compiled execution and independent reference comparisons into CI before using either path as a fidelity gate.
- `app.py` and `web/workbench.html` provide the upload and audition flow. `scripts/build_lab.py` packages the reference DSP into `monotron.html`. Keep both entry points as regression targets.

## Engineering workstreams

### 0. Establish independently reviewed ground truth

1. Start with the Monotron region around R71/C21, as identified in `PROJECT_MEMORY.md`. Record PDF hash and revision, page coordinates, designator and value bounds, terminal positions and pin IDs, nets, junctions, off-crop connections and any unknowns. Take the pin graph from manual review of the source, independently of extractor output. Get a second review of every connection in the region.
2. Create gold fixtures for the existing vector RC PDF and equivalent text netlist, a high-pass cell, a loaded RC cell and a two-stage ladder. Capture expected ports and full pin graphs. Add negative fixtures with a gap, a nearby distractor value, a missing junction and a crossing that becomes connected when a junction dot is added.
3. Record fixture provenance, usage rights and exact reproduction commands. Add a comparison that reports missing and extra components, incorrect values, open nets and false merges separately. Compare nets by their terminal membership, allowing local names and ordering to vary unless names are externally significant.

**Exit gate.** The annotated R71/C21 region and RC fixtures are reviewable without running the extractor. The comparator detects deliberately introduced opens, shorts and value errors.

### 1. Introduce a shared circuit representation

1. Define a versioned representation with stable IDs for components, terminals, nets and ports. Store typed values in SI units with their original tokens, device model references, polarity, supply rails and explicit open or unknown pins. Keep source page and geometry, recognition method and diagnostics on inferred items. Distinguish nominal, datasheet, measured and fitted parameters.
2. Route text and vector RC inputs through this representation. Keep topology validation and coefficient derivation outside the readers. Extract the reference path into an adapter that exposes inferred data and preserves existing playback as a labeled behavioral model.
3. Expose the graph, evidence, diagnostics and model class through the workbench while preserving existing upload and download entry points. Allow corrections as a separate document tied to the source hash and schema version. Revalidate after edits and flag stale corrections.

**Exit gate.** Equivalent text and vector fixtures produce the same canonical graph and DSP. The original RC upload and reference playback continue to work. Unresolved required pins, ambiguous values and unsupported devices block topology-derived exports and show actionable diagnostics.

### 2. Expand schematic reading in order of available evidence

1. Support structured inputs first. Start with a documented SPICE netlist subset and a KiCad netlist export adapter, with fixtures for each dialect. Track pin mappings, hierarchy, aliases, engineering suffixes and device models. Keep recognized directives and unsupported constructs explicit.
2. Expand vector extraction using normalized page transforms, rotation-aware symbols with known pin anchors and separate evidence for candidate recognition and connectivity. Split segments at verified junctions, handle T connections and collinear overlaps, and preserve unjoined crossings. Scope sheet-local labels separately from global labels and explicitly link hierarchical ports. Introduce a spatial index after correctness fixtures exist.
3. Associate labels and symbols with explicit competing candidates. Retain the viewport evidence for each accepted or reviewed edge. Apply electrical checks for floating required pins, conflicting supplies, duplicate references and unknown units. Never silently short nets or supply a nominal component value to pass a check.
4. Add raster scans after the vector workflow. Deskew, detect symbols and wire candidates, use OCR for labels and preserve unknown tokens. Review raster results by default until per-domain accuracy and rejection behavior are measured.

**Exit gate.** Supported fixtures preserve pin graphs across scale, rotation and equivalent wire segmentation. Broken wires and crossings have the expected graph. Report exact graph match rate and pin/edge precision and recall on a held-out set by input type. Require zero false connections on the mandatory regression fixtures and treat uncertain inputs as review items.

### 3. Build an independently verified electrical reference

1. Compile the graph into deterministic SPICE with explicit sources, loads, rails, initial conditions and control settings. Keep independent hand-authored reference decks for representative fixtures so shared parser or exporter errors cannot pass both sides of the comparison.
2. Use ngspice in a pinned test job for DC operating point, AC sweep and transient response. Complete or replace the unused result paths in `validate.py` incrementally. Verify selected traces, signs, complex AC values, current-run metadata and runner exit status. Fail on missing or empty data.
3. Implement MNA for a bounded subset, starting with linear R/C networks and ideal voltage sources. Add linear controlled sources, inductors and model-specific behavior after the base proves correct. Use solve or cached factorization as appropriate. Check reference nodes, singular systems, conditioning and unsupported elements. Authenticate assumptions with analytic and manual SPICE results.
4. Store a reproducible reference manifest per circuit with input waveform, amplitude and source impedance, load, rails, initial state, control values, sample or time grid, simulator version and measurement tolerances.

**Exit gate.** RC low-pass, high-pass, loaded RC and the ladder agree with analytic and independent SPICE references over the test domain. Changing a component or load produces the independently predicted change. Invalid or singular circuits are reported explicitly.

### 4. Generate and validate real-time Vult DSP

1. Generate stable state updates from the validated linear circuit. Start with trapezoidal discretization and document frequency warping and any prewarping policy. Compare against a high-resolution analog oracle using defined resampling, alignment and anti-alias filtering. Keep reset behavior and state isolation explicit.
2. Pass sample rate through generation and host initialization. Verify 44.1, 48 and 96 kHz. Derive controllable parameters from circuit elements with explicit units, bounds and taper, and distinguish physical behavior from optional UI smoothing.
3. Compile and run the emitted JavaScript against deterministic impulse, step, sweep and block-boundary fixtures. Add a native Vult target after JS is consistent. Keep audio callbacks allocation-free and measure block time, output latency, memory and numerical failures. Use per-target measurements to choose oversampling and model complexity.
4. Add nonlinear models one at a time, starting with a validated diode clipper and then active devices with relevant bias, saturation and bandwidth. Compare an offline implicit reference with the real-time model. Evaluate bounded Newton solves, wave digital filters or reduced models per block based on stability and measured error. Test DC shifts, distortion, aliasing, overload recovery and failed convergence. Use an explicit, tested fallback behavior whenever a runtime solve can fail.

**Exit gate.** The compiled backend meets the circuit's declared error budget at supported rates, including sweeps and parameter changes. CI rejects non-finite output, unstable states and empty comparison runs. Native parity and performance are required for native release claims.

### 5. Calibrate the Monotron Delay one block at a time

1. Identify the exact PCB and schematic revisions and document the test setup. With safe test points and appropriately high-impedance probes, record rail and bias voltages, control positions, temperature, signal interface and calibration. Separate development captures from held-out settings. Use multiple units if claiming production-wide behavior.
2. Begin with the annotated R71/C21 region and expand the graph around it after confirming its electrical role. Benchmark accessible blocks separately. Measure filter gain/phase, cutoff versus knob position and resonance under several input amplitudes. Measure ribbon/VCO tuning, wave shape and LFO rate and depth across positions. Include transient behavior, coupling and load at boundaries.
3. Measure delay time, bandwidth, feedback decay, distortion and noise versus controls and drive. Build a measured behavioral model for opaque parts where internal behavior is unavailable. Assign each fitted parameter a measurement source, valid range and uncertainty. Add drift or noise only when measured and validate stochastic behavior with distributions or spectra.
4. Integrate blocks with supply, signal level, headroom, dry/wet mix, loading and control mapping. Check interactions with composite sequences and held-out control combinations. Report coverage per block as schematic-verified, simulation-verified or hardware-verified under declared conditions.

**Exit gate.** Each fidelity claim has a reproducible report with source, calibration data, operating envelope, tolerances and pass/fail results. Keep the digest-selected model available as the behavioral baseline while replacing only blocks whose new models meet their gates.

## Proposed acceptance budgets

These are initial engineering targets to review with the first reference runs. Freeze the test grid and thresholds before fitting hardware models. Apply magnitude and phase limits only inside the declared comparison band and above the test's noise floor. Report failing points and worst-case error along with aggregate metrics.

| Check | Initial target |
| --- | --- |
| Annotated graph | Exact terminal-to-net membership, device identity, nominal values and required port names on mandatory fixtures |
| Linear reference | At most 0.25 dB gain error and 3° phase error comparing compiled DSP with the band-limited reference across the declared band. At most 1% error for nominal RC cutoff in a range where the selected discretization can meet it |
| Nonlinear reference | Define per-block harmonic, intermodulation and aliasing limits using measured noise floors. Verify bias, clipping threshold and recovery with independent transient tests |
| Hardware | Start with at most 1 dB filter magnitude error in the declared passband and 5% delay-time and feedback-decay error on held-out settings. Record uncertainty and unit variability before making broader claims |
| Realtime | Zero non-finite samples or unexpected output discontinuities in stress fixtures. On each named target, measure p99 processing time below half the audio block duration, and record peak memory and latency |

## Delivery and maintenance

Use the [implementation queue](docs/ROADMAP.md#implementation-queue) to select the next change. Use `make verify` to reproduce the local and CI regression gates. Record the fixture, comparison conditions and results when a qualification level advances. Proposed hardware and runtime budgets become release gates after reference data and a named target are available.
