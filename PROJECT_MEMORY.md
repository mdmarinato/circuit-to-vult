# Project memory

Use the existing checkout. Preserve changes already present in the working tree. Keep new product copy and developer documentation in English. The [qualification record and backlog](docs/ROADMAP.md) tracks the four deliveries, original phases, open work and exit criteria. The [README](README.md) covers supported workflows. The [engineering plan](CIRCUIT_FIDELITY_PLAN.md) describes the verification methods.

The [project checkpoint](docs/PROJECT_CHECKPOINT.md) records the current implementation, evidence and external references. Use the repository's `mdmarinato` Git identity.

## Resume a development session

1. Check `git status -sb`, review affected paths and read the first open item in the roadmap.
2. Activate the project virtual environment. Install requirements, test requirements and the locked npm dependencies on a fresh machine. Ensure ngspice is available.
3. Run `make verify` for the baseline. The workbench runs with `python app.py` on port 3000. Use an output path outside the checkout when comparing standalone builds.
4. Implement against an explicit fixture and independent expectation. Run the relevant focused check, then the full gate. Record the measured result and remaining assumptions in the roadmap.

## Where to work

| Area | Entry points |
| --- | --- |
| PDF upload, corrections and inspection | `app.py`, `converter.py`, `vector_rc.py`, `web/workbench.html` |
| Graph and electrical generation | `rc_netlist.py`, `circuit2vult/vultgen/rc_network.py`, `scripts/build_rc_network.py` |
| Import and export | `circuit2vult/spice_rc_import.py`, `circuit2vult/kicad_rc_import.py`, `scripts/export_rc.py` |
| Reference instrument | `circuit2vult/circuit2vult.py`, `web/lab.html.in`, `web/player-entry.vult`, `scripts/build_lab.py` |
| Qualification | `tests/corpus/`, `scripts/verify_rc_spice.py`, `scripts/smoke_test.py`, `Makefile` |

## Historical release notes

- `5ceed53` introduced the upload service, supported RC conversion and the reference pipeline.
- `88f9243` delivered the playable standalone lab, source downloads and reproducible build. Prior Chromium checks observed nonzero audio and changes from the controls. Rebuild with `python scripts/build_lab.py --compiler node_modules/.bin/vultc` after editing the lab template or reference DSP.
- `488bf21` added the separate upload workbench, per-input evidence and compiled browser audition. `3a14ae6` linked the official schematic.
- `0f7c172` added geometric RC tracing. The regression fixture uses 10 kΩ and 100 nF. Changing it to 200 nF changes the generated coefficients and nominal cutoff from 159 to 79.6 Hz. A broken capacitor connection is rejected. Reference extraction now reads C21 as 3300 pF and distinguishes C43’s 100 µF capacitance from its 6.3 V rating.
- At the historical baseline both committed regression tests passed. A fresh HTTP upload of the vector fixture returned a low-pass model, the 159 Hz report and a compiled browser kernel. Those tests cover a small fixture; a hardware comparison and a broad annotated schematic corpus remain outstanding.
