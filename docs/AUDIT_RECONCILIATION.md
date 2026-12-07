# Audit reconciliation

Reconciled against `d4bfb6c`. The [submitted audit](history/AUDIT_AND_GAP_ANALYSIS.md) is a historical proposal. The [roadmap](ROADMAP.md) remains the implementation queue, and the [Phase 0 audit](AUDIT.md) records its own baseline. Task numbers in the submission refer to its companion plan.

| Submitted evidence gate | Current evidence and remaining work |
| --- | --- |
| P1 · Unknown PDF | Supported RC drawings already follow the generic path. Add held-out PDFs and report precision and recall by component class plus exact pin-to-net agreement. |
| P2/P5 · Generic Monotron and topology recognition | RC topology and a local Monotron crop are covered. Review a full pin graph independently, identify stages by topology, and qualify the complete generic path. Keep the existing reference playback as a labeled regression mode, then make template selection explicit once the generic path qualifies. |
| P3 · Provenance | Passive operations, PDF coordinates and generated source hashes are available for the cascade. Extend L1 to controls, parameters, formulas and source ranges. Track circuit-derived values, panel values, template constants and overrides with source references and confidence. Define the parameter denominator and justify constants before adopting a budget. The proposed 80% target is provisional. |
| P4 · Ground truth | Hand-authored RC graphs exist and the Monotron crop has a local annotation. Add reviewed full-instrument fixtures with revision, page, ports, pins and nets. Electrical comparison supplements independent topology checks. |
| P6 · Signal fidelity | Compiled Vult already has 13 ngspice comparisons, including the cascade at three sample rates. Extend this harness per stage, then use deterministic WAV renders and level-matched A/B with spectra, harmonic and THD measurements, pitch error, cutoff and resonance, and delay decay and tilt. The submitted hardware thresholds are candidate targets pending calibration and review. |
| P7 · CI and regression | The workflow and reproducible standalone rebuild exist. The local gate passed 25 unit tests and compiled playback on the recorded baseline. Add deterministic stage and hardware-informed audio regressions as qualified references become available. |
| P8 · Visual traceability | The workbench shows the PDF overlay, terminals and solver operations and offers source downloads. Extend it with bidirectional schematic/block/source navigation, Vult and compiled JS views, graph and netlist views, source maps, and C++ when the native backend qualifies. Evaluate an offline circuit-and-code drawer with the same traceability. |
| P9 · Distribution | The standalone reference HTML runs offline. The converter uses Python and Node. Record the compiler packaging decision before adding a distributable converter or executable. |

## Source audit of the uploaded ZIP

The [ZIP source audit](history/ZIP_SOURCE_AUDIT.md) supersedes Part A of the submitted gap analysis. Its task proposals and proof-of-concept criteria remain applicable through this reconciliation. The ZIP run reported 142 component candidates, 213 nets, 13 components with two connected terminals, 59 with neither and 141 with empty pin lists. Treat those as observations tied to that snapshot and its counting method. The zero counts from conflicting validator keys cannot qualify topology. Rerun the inventory against independently reviewed numbered pins and record missing, extra and miswired terminals.

The reported mutation of C21, R71, VR1, C1 and R3 left the generated Monotron modules identical. In the current checkout, the digest route still invokes the legacy generator and presents extracted candidate evidence alongside template DSP. RC sensitivity, CI, compiled playback and ngspice checks have separate evidence in the current roadmap. The ZIP audit did not execute those compiler and simulator checks. Its legacy language and audio findings belong to the legacy pipeline and player review. Migrate JSON keys with a versioned contract and fixture coverage.

## Apply the audit in the existing delivery order

- **Delivery 1.** Expand the current audit incrementally with a tracked-file inventory and module map, reusing the existing CI and qualification commands. Review language consistency, upload resource limits, response headers and dependencies. Preserve the project's English convention. Evaluate linting and layout changes against demonstrable maintenance needs.
- **Delivery 2.** Qualify controls and active devices against fixtures. Use the proposed oscillator band-limiting, filter integration, delay interpolation and oversampling as candidates. Verify the actual circuit, component laws and delay IC before selecting models. Record each approximation and compare its audible effect against a reproducible baseline.
- **Delivery 3.** Inventory reference template constants and file-identity routing. Qualify the VCO and ribbon, VCF, LFO, delay and output stage with reviewed topology, operating ranges and measured or simulated references. Link release evidence from the roadmap before promoting the generic path.
- **Delivery 4.** Record hardware revision, supply voltage, interface settings, levels, sample format, knob positions and capture rights. Define calibration and hold out recordings for validation. Maintain supported-circuit evidence with fixture provenance, extraction metrics, fidelity and known gaps as the corpus expands. The existing queue starts active-device qualification with a diode clipper, followed by a loaded active filter.

## Maintainer decisions to record when needed

Hardware and recording access, repository licensing and third-party notices, Korg schematic redistribution, product naming, packaging priority, cloud-assisted versus offline raster recognition, and the follow-on instrument after the Monotron. Resolve these when the corresponding delivery depends on them.
