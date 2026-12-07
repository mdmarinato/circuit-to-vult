# Documentation index

| Start here | Contents |
| --- | --- |
| [Project checkpoint](PROJECT_CHECKPOINT.md) | Current implementation, verified results and external references |
| [Fidelity roadmap](ROADMAP.md) | Remaining work, priorities and acceptance criteria |
| [Circuit Studio](CIRCUIT_STUDIO.md) | Browser flows, KiCad/PDF pairs, OCR measurements and reproduction commands |
| [Monotron topology fixture](MONOTRON_R71_C21.md) | Annotated crop, terminal anchors and local connectivity regressions |
| [Audit reconciliation](AUDIT_RECONCILIATION.md) | Findings reconciled against the implementation and historical baselines |
| [Phase 0 audit](AUDIT.md) | Original engineering audit |
| [Engineering plan](../CIRCUIT_FIDELITY_PLAN.md) | Model and qualification design |
| [Project memory](../PROJECT_MEMORY.md) | Development commands, entry points and contribution conventions |

## Repository layout

| Location | Role |
| --- | --- |
| Root entry points | `app.py` serves the UI and API, `converter.py` handles PDF routing, and `vector_rc.py` and `rc_netlist.py` handle the supported RC subset. |
| [circuit2vult/](../circuit2vult/) | Circuit import, connectivity, legacy extraction and Vult generation. |
| [web/](../web/) | Editable workbench, Circuit Studio and the Monotron player template. `monotron.html` at the root is the deterministic standalone artifact. |
| [scripts/](../scripts/) | Export, compilation, extraction audits and electrical verification. |
| [tests/corpus/](../tests/corpus/) | RC, KiCad, Monotron and vc-LFO evidence fixtures. |
| [examples/](../examples/) | Sample PDFs for the development server and user workflows. |
| [schema/](schema/) | The supported RC graph interchange contract. |
| [history/](history/) | Submitted plans and audits with their original claims and instructions preserved as historical records. |
| `build/verification/` | Generated local verification reports. CI publishes the electrical JSON as an artifact. |

## Historical inputs

- [Original upgrade proposal](history/CIRCUIT2VULT_UPGRADE_PLAN.md)
- [Audit and gap analysis](history/AUDIT_AND_GAP_ANALYSIS.md)
- [ZIP source audit](history/ZIP_SOURCE_AUDIT.md)
- [Schematic fidelity ZIP plan](history/SCHEMATIC_FIDELITY_ZIP_PLAN.md). This plan describes an earlier ZIP snapshot. The current branch already includes the R71/C21/R73 annotation, recovery tests, Circuit Studio and the validation runner. Use the roadmap for the current sequence. The SPICE decks under `tests/corpus/` are versioned references.
