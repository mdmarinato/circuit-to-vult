# Phase 0 audit

Baseline commit `7bb715b`, including the working-tree RC graph, smoke test, CI and standalone output option already present when this audit began. The phase establishes regression coverage for the current converter and behavioral instrument. Schematic, component and simulator equivalence are qualification milestones for later phases.

This audit records Phase 0 observations. Subsequent implementations and the current regression baseline are tracked in the [qualification record](ROADMAP.md).

The [audit reconciliation](AUDIT_RECONCILIATION.md) maps the later submitted gap analysis to the implemented baseline and open qualification work.

## Public entry points and data flow

| Entry point | Actual path | Observable output |
| --- | --- | --- |
| `GET /`, `GET /workbench` | `app.ConverterHandler` serves upload HTML. The workbench sends the PDF as the raw POST body. | Upload, evidence, Vult download and RC audition |
| `POST /convert`, `converter.convert(pdf)` | `converter.analyze(pdf)` selects the reference or RC path. | Named Vult source |
| `POST /analyze` | The handler calls `converter.analyze(pdf)`. For RC, it writes `Circuit.vult`, invokes the npm-locked `vultc -jscode` and checks the generated entry point. | RC source, JavaScript kernel, graph and string evidence. Reference source and block evidence |
| `read_vector_rc(page)`, `parse_rc(section)` | pdfplumber extracts selectable text. The converter accepts one `.netlist` section or renders a supported single-cell vector drawing into equivalent netlist rows. Both paths parse the same topology and derive bilinear RC code. | Versioned RC graph of ports, unordered component terminals and nominal SI values |
| Reference upload | The bundled PDF digest selects `circuit2vult/circuit2vult.py --end vultgen`. Stages triage, extract, detect components, group nets, report repairs, emit SPICE, classify blocks and generate Vult. Stage inputs show that SPICE and block classification consume the extracted component/net files directly. | `monotron_delay.vult` and evidence derived from candidate components by block |
| `GET /monotron`, `scripts/build_lab.py` | The server delivers checked-in HTML. The build reuses the reference analyzer, strips comment metadata, appends `web/player-entry.vult`, compiles JavaScript and injects the schematic, Vult, kernel and hashes into `web/lab.html.in`. | Self-contained HTML with compiled `Player_monotron_delay_do` and a Web Audio host |
| Pipeline CLI | `circuit2vult/circuit2vult.py` accepts explicit stages. The final `validate` stage exists separately from the upload/build workflow. | Intermediate JSON, experimental SPICE export, Vult and validation output |

## Fixed assumptions and general building blocks

| Area | Fixed behavior and assumptions | Reusable implementation |
| --- | --- | --- |
| HTTP and ingestion | Port 3000, raw PDF requests up to 10 MiB, ordinary PDFs up to 20 pages, selected route names, fixed subprocess timeouts and exact Korg reference digest beginning `ce0d8d05`. | Existing HTTP upload, PDF opening, temporary outputs and error handling |
| RC vector extraction | One page, one IEC resistor, one two-plate capacitor, orthogonal geometry, selectable labels and proximity thresholds in PDF coordinates. | pdfplumber geometry/text access and explicit rejection of ambiguous candidates, conflicting labels and unresolved terminals |
| RC parser and DSP | One R or two-terminal VR and one C, `in/out/0`, fixed suffix grammar, two supported topologies, 48 kHz bilinear coefficients, a normalized resistance parameter. | `rc_netlist.RCCircuit` shared by both readers, deterministic RC topology and compiled recurrence |
| Reference extraction | Designator/type heuristics, nearest-value matching, inferred IC pin positions, fixed snap/junction/label/pin tolerances in `nets.py`, endpoint proximity and block rules tied to known labels or devices. Some reference net lists vary in comment order across Python processes. | Page geometry, candidate bboxes, wire segments, union-find, pin references and repair diagnostics |
| Reference generation | Block templates for oscillator, LFO, VCF, PT2399-style delay, amplifier and bias. Parameters, delay storage/time calculations and top-level signal routing live in `vultgen/templates.py`. The generator selects by inferred block type and assembles a fixed Monotron entry point. The browser supplies fixed scales and 48 kHz presets. | Template compiler path and browser bootstrap provide behavioral regression baselines |
| Experimental SPICE and MNA | `spice.py` contains guessed fallback values, selected device pin maps, a model-library path and a reference-specific title. `generator.py` leaves generic block MNA generation unimplemented. `linear.py` has matrix-building code and unfinished general Vult emission. | Netlist writer, SPICE invocation and early linear matrix machinery are candidates for reuse after independent verification |
| Validation | `validate.py` contains placeholder binary AC values and placeholder block results. The upload path stops at Vult generation. | Existing response metrics and raw-file parser code can be assessed against known ngspice output |

## Coverage and confirmed gaps

- The six unit tests cover graph agreement between equivalent RC rows and a vector PDF, high-pass topology with VR metadata, duplicate and nonpositive parts, unsupported terminals, a capacitance change and a disconnected wire. The high-pass check exercises the parser. The compiled integration case exercises the vector low-pass.
- The HTTP smoke test checks all three pages, PDF rejection, the vector RC cutoff and two analytical impulse samples from the compiled JavaScript. It also checks the known Korg upload via both endpoints and executes the embedded standalone Monotron kernel. The latter must produce finite, nonzero samples and respond to a pitch change.
- CI rebuilds the standalone lab into temporary storage and compares the artifact byte for byte. The source distributed through the reference endpoints contains order-unstable net comments. The endpoint regression compares executable source with comment text excluded.
- The attached plan's broad diagnosis holds for generic conversion. This checkout already has a partial RC graph and existing SPICE, MNA and validation code. The RC graph lacks numbered pins, source bboxes, an explicit net table, uncertainty records and JSON Schema. The experimental electrical paths have no verified circuit-to-compiled-DSP comparison.
- Reference block recognition and template audio establish a behavioral baseline. They leave exact connectivity, one-to-one component consumption, loading effects and agreement with ngspice unverified. Raster, hierarchical and multi-sheet ingestion, three-terminal controls and interactive provenance are open.

## Roadmap adjustments

1. **Establish the contract and independent fixtures.** Evolve the existing RC graph deliberately and preserve its published response shape during migration. Specify terminal identity, net membership, file/page provenance and unresolved data. Use hand-authored RC LP/HP graphs and SPICE decks. Add the R71/C21 crop with independently reviewed terminals, junctions and off-crop links as the first Monotron topology fixture.
2. **Qualify numerical comparison before expanding recognition.** Round-trip the supported RC export through pinned ngspice in CI. Drive it and freshly compiled Vult with documented source/load conditions. Use the bilinear frequency mapping or a bounded comparison band, with explicit sample rates and tolerances. Fail on missing traces and incomplete runs. Keep the legacy SPICE fallback values outside the validated route.
3. **Track coverage through generation.** Count every refdes consumed by a stamp or block, with explicit reasons for omissions and approximations. Require reviewed device pin maps and evidence before promoting larger circuits. Keep the current digest branch and standalone checks as a baseline until the generic route meets its topology and SPICE gates.
4. **Separate qualification levels.** L0 checks topology, L1 checks per-component generation, L2 compares compiled DSP with SPICE, and L3 uses measured hardware. Qualify opaque devices over a declared operating range and report their model assumptions.

## Reproduce the Phase 0 gate

```sh
python -m unittest discover -s tests -v
python scripts/smoke_test.py
build_dir=$(mktemp -d)
python scripts/build_lab.py --compiler node_modules/.bin/vultc --output "$build_dir/monotron.html"
cmp monotron.html "$build_dir/monotron.html"
```
