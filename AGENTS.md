# Circuit2DSP contributor guide

Use [the roadmap](docs/roadmap.md) for product priorities, [the project record](docs/project.md) for results and operations, and [the catalog guide](database/README.md) for the record contract. Circuit2DSP is a general-purpose circuit converter in development. Reference designs serve as proofs of concept for the shared workflow.

## Conversion and evidence

- Use the graph of components, pins, nodes, and values as the boundary between extraction and DSP. Preserve provenance and validate the same circuit from a reviewed netlist when possible.
- Record three independent results for each revision. **Extraction** compares topology and values with the schematic. **Model** compares compiled Vult with an independent reference. **Hardware** compares against a paired capture. Audio demos are optional for cataloging and conversion.
- Identify unreadable values, ambiguous pins, unsupported topologies, behavioral models, and estimates. Preserve recognized information and block export when essential evidence is missing.
- Compare outputs individually with documented stimulus, controls, load, initial state, and sample rate. Use analytical references when available and ngspice for electrical measurements. Verify relevant digital levels, states, transitions, and timing for digital and hybrid circuits.
- Choose small circuits that exercise a reusable capability. Verify broad claims with independently drawn designs that share that capability. Cover existing solver behavior with executable references before extending it.
- Record provenance, conditions, versions, and hashes needed for reproduction. Compare deterministic render hashes under the same conditions. Limit fidelity claims to measured branches, outputs, and conditions. Record source URLs and hashes and check item-level reuse rights.

## Verification and documentation

Run `make verify` with the dependencies in [PROJECT.md](docs/project.md#verify-and-rebuild). Use focused checks during development and retain negative controls. Regenerate `monotron.html` from its source when needed. Document contract and acceptance changes alongside the current guidance.

Follow the [integrated Studio direction](docs/roadmap.md#integrated-studio-direction) and preserve manual review, static mode, export, and the published prefix. The [engineering baseline](docs/project.md#engineering-baseline) maps the code to extraction, modeling, verification, and the catalog.

Write repository documentation, UI copy, and commit messages in English. Use `mdmarinato` as the Git author for this project.
