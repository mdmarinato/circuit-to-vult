# Circuit2DSP project memory

Circuit2DSP turns circuit descriptions into inspectable DSP. Circuit Studio is the primary audit and simulation interface. Vult remains the first code export target. Use English for interface copy, developer documentation and handoff notes.

## Resume development

1. Work in the existing checkout and preserve work in progress. Start with `git status -sb`, `git log -5 --oneline`, the [README](README.md), and the [roadmap](docs/roadmap.md).
2. Activate the Python virtual environment. Install `requirements.txt` and run `npm ci` if setup needs refreshing. The browser build uses the locked Vult compiler, version 0.4.15.
3. Run `python -m unittest discover -s tests -v` and `python scripts/check_studio.py`. The latter requires Chromium, Playwright and ngspice. Run `python scripts/check_examples.py` when changing reference extraction or generation.
4. Start `python app.py` and open `/studio`. Load `examples/vector_rc.pdf`, check the component sources and audition the filter. Use **Audit Korg schematic** to compare the intact branch with the open-wire case. Verify compiled downloads separately through `/workbench`.
5. Record the tested commit, fixture, command, observed result, unresolved assumptions and next experiment before handing off.

## Delivered work

| Commit or milestone | Result |
| --- | --- |
| `5ceed53` | Introduced PDF upload, RC conversion and the reference pipeline. |
| `88f9243` | Delivered the playable standalone lab, compiler input and reproducible build. Historical Chromium checks verified nonzero audio and panel control effects. |
| `488bf21`, `3a14ae6` | Added the Vult workbench and linked the official Korg schematic. |
| `0f7c172` | Added geometric RC tracing and improved the reference capacitor value extraction. |
| `2b4032b` | Integrated Circuit Studio with the Python PDF reader. |
| `cae78bb` | Added the R71/C21/R73 fixture, pin audit, synthetic open-wire test and Studio/Vult/ngspice verification. |
| `0b70557` | Shared the circuit graph between Studio and RC Vult generation and carried PDF coordinates or text line numbers through the upload workflow. |
| Vector topology extension | Added regression fixtures for quarter-turn rotation, scale, T-junctions and crossings with and without dots. The known RC values and coefficients are preserved. Conflicting labeled nets stop export. |

The [example audit](docs/example-evidence.md) records the actual test results. The general reference extraction still has incomplete pin coverage. The dedicated Korg audit verifies only the annotated passive branch. The standalone instrument continues to use behavioral templates.

## Latest verification

Studio now renders the source vector PDF beside the circuit graph. Selecting a component highlights its terminals. The browser check verifies that both capacitor markers align with the rendered wiring after a 270° page rotation.

The [loaded RC netlist](examples/loaded_rc.cir) exports to Vult through the Workbench. For 22 kΩ and 44 kΩ output loads, studio and compiled impulses agree, and both gain and phase match ngspice at five prewarped frequencies. See the [example audit](docs/example-evidence.md).

## Next experiment

Extend graph-based generation to an RLC resonator and compare its impulse, gain, and phase with the Studio and ngspice. Use a separate fixture to test additional ground symbols rather than broadening the three-bar heuristic without evidence. Keep the reference hardware fidelity milestones in the [roadmap](docs/roadmap.md).
