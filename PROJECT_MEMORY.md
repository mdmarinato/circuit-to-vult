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

The [series RLC](examples/series_rlc.cir) and [unity-gain Sallen-Key](examples/sallen_key.cir) netlists also export to Vult. The browser suite compares each fixture and a changed component value with ngspice at five prewarped frequencies. The Sallen-Key reference uses a 10⁹-gain dependent source to approximate the ideal op-amp. Export supports these fixed topologies.

The vector reader now traces open, stroked orthogonal paths with several vertices. The original and rotated/rescaled versions produce the same graph and Vult source as separate line segments. The tests reject a 0.25-point gap and a pen-up move across a discontinuity, and Chromium verifies the rotated path overlay and the upload error for the gapped drawing.

## Next experiment

Broaden the fixture set with a second ground symbol style or another capacitor orientation, and verify that the existing ground and crossing rules continue to reject unintended joins. Keep the general Korg extraction separate from the validated R71/C21/R73 audit until each new stage has independent electrical evidence. See the [roadmap](docs/roadmap.md) for the subsequent Korg and native-host milestones.
