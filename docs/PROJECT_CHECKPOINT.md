# Project checkpoint · 2026-12-07

This checkpoint records the implementation through `99d6e8d`. The [roadmap](ROADMAP.md) is the implementation queue. The [audit reconciliation](AUDIT_RECONCILIATION.md) links the original proposals, ZIP findings and interim acceptance criteria.

| Area | Implemented and observed | Open work |
| --- | --- | --- |
| Passive conversion | Vector and text RC PDF paths, graph export, KiCad XML and fixed-RC SPICE imports, compiled Vult, fixed-position three-terminal potentiometers, per-component coverage, workbench corrections and provenance. The paired cascade agrees with fresh KiCad on five components and four nets. Doubling C1 in the PDF adds 2.17 dB of attenuation near 1 kHz. | Held-out drawings, broader symbol recognition, dynamic potentiometers and ordered pins on asymmetric devices. |
| Electrical qualification | 16 ngspice cases. Nominal cascade at 44.1/48/96 kHz. Ideal unity-gain Sallen–Key from JSON and selectable-text PDFs at 48 kHz, including doubled C2 and wrong-connection regressions. | Sallen–Key from a held-out vector drawing, inductors and active/nonlinear devices, native targets, hardware measurements. |
| Studio | Hosted RC PDF to JavaScript solver at `/studio`, plus offline text inputs and four presets. Chromium headless loaded presets and the vector cascade and produced nonzero samples. | Direct Studio-to-SPICE comparison, PDF.js fallback checks, AudioWorklet, native export and bidirectional source traceability. |
| vc-LFO | Upstream KiCad BOM supplies 80 reference designators. Combined OCR recovered 66 with 17 unexpected candidates. At 600 dpi, 51 of the 59 detected designators have the reference value among five nearest words. | Review candidates against symbol geometry, recover remaining labels and establish an independent pin graph. |
| Korg | Reference template is labeled in the player, upload and Vult export. R71/C21/R73 crop uses reviewed-by-author anchors and geometry tests for opens and crossings. | Independent crop review, whole-sheet topology, component-derived VCF and remaining stages. Instrument-wide fidelity has no hardware qualification. |

## External references evaluated

- [KiCad Schematic API](https://github.com/circuit-synth/kicad-sch-api) provides source-level connectivity for additional reference fixtures. The cascade check currently uses KiCad CLI and the versioned XML export.
- [Synth](https://github.com/absmach/synth) is a SynthSpec-to-KiCad compiler with ngspice testbenches and model-coverage reports. Consider it for generated fixtures with known connectivity.
- [Noaidi](https://github.com/Thorwegian/noaidi-fpga-synth-kicad/tree/5447b36d2cb477dd8188e8ab7c9528481470cb36) uses SKiDL as circuit source and checks board connectivity. It is a candidate for a pin-to-pad comparison.
- [EQP-WDF-1A](https://github.com/ABSounds/EQP-WDF-1A/tree/fb3d733e04fe65e73fa87843ea61fca103a0a5d7) publishes LTspice circuits and response data plus WDF implementations in Python and JUCE. A high-boost stage is a candidate RLC/control fixture. Match control positions, loading, oversampling and output scaling before comparing curves. The project was inspected, and the plugin and curves remain to be reproduced.

## Resume and verify

Run `make verify` for the standard gate. See the [Studio notes](CIRCUIT_STUDIO.md) for OCR and fresh KiCad commands. The recorded check passed 28 unit tests, HTTP smoke, 16 electrical cases and the deterministic player rebuild. The exact local electrical run is emitted to `build/verification/rc-spice.json`.

The consolidated delivery branch is `fidelity/passive-qualification`. It includes the earlier published baseline and subsequent Studio, extraction, KiCad and Sallen–Key commits. Use the repository's `mdmarinato` Git identity.
