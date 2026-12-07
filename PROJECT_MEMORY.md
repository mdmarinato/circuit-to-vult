# Circuit2DSP handoff

The [eight-phase roadmap](docs/roadmap.md) is the record of delivered changes, open work and phase acceptance criteria. Keep measurements and regression details in [example evidence](docs/example-evidence.md), setup in the [README](README.md), and attribution and licensing in [credits and licenses](docs/credits-and-licenses.md). Use English for project documentation, interface copy and handoff notes.

## Resume development

1. Use the existing checkout. Inspect `git status -sb` and `git log -5 --oneline` and preserve work in progress.
2. Follow the [README setup and verification commands](README.md#verify-and-rebuild). Use the locked Vult compiler. Verify the upload and audit workflows in `/studio`, and verify compiled downloads through `/workbench`.
3. Continue from the [next vector recognition experiment](docs/roadmap.md#phase-5--vector-topology-and-symbol-coverage).
4. Record the tested commit, fixture, command, result and unresolved assumptions in the roadmap or evidence document where they belong.
