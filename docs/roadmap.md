# Engineering roadmap

Circuit2DSP keeps the circuit graph independent of the simulation and export targets. Circuit Studio is the main inspection interface. Vult is the first export target. Future native, firmware, game and plugin integrations can reuse the graph and the same response tests.

## Delivered and verified

| Milestone | Evidence |
| --- | --- |
| Browser instrument | The standalone Monotron-inspired lab runs a compiled Vult kernel and includes the exact compiler input, the source schematic and build fingerprints. |
| RC conversion | The Python service converts supported RC drawings and selectable netlists into Vult. Changing the resistance or capacitance changes the generated DSP and the measured response. |
| Circuit Studio and graph | Hosted PDF and netlist uploads share a versioned graph. The vector reader supplies terminal coordinates. Text inputs retain line numbers. The Studio solver and the RC Vult generator consume the graph. |
| Korg pin audit | The scoped R71/C21/R73 graph matches all six annotated terminals. In the open-wire case the two series terminals disconnect and simulation is disabled. The passive branch with a 10 kΩ test load agrees with ngspice at five frequencies for each of two C21 values. |
| Vector wiring coverage | Quarter-turn rotations and fixture scales from 0.45× to 2.5× preserve connectivity and Vult coefficients. T-junctions conduct. Crossings without dots remain separate, including crossings split into four segments. A filled dot joins the wires and causes an export error when it shorts conflicting labeled nets. A connected three-bar symbol establishes ground without requiring a label. A nearby disconnected symbol is rejected. Orthogonal multi-segment paths match equivalent lines, while open gaps and pen-up moves remain disconnected. |
| Linked PDF view | Selecting a traced component shows its terminals on the rendered PDF. A browser test checks alignment on a rotated page. |
| Second-order Vult export | The Workbench exports loaded RC ladders, series RLC low-pass filters and unity-gain Sallen-Key filters. Studio, Vult and ngspice agree for the tested component variants. |

[Reproduce the checks and inspect the measurements](example-evidence.md).

## Next milestones

1. **Broaden drawing coverage.** Add annotated examples for other ground symbol styles and component orientations. Record recognized diagrams and rejected diagrams separately, and check for false joins. Maintain the rotated PDF overlay regression check.
2. **Extend linear-network export.** Generalize beyond the tested fixed RC, RLC and unity-gain Sallen-Key topologies. Add one graph and response fixture for each supported topology, compare gain and phase against an analytical or SPICE reference, and verify sensitivity to a component change.
3. **Improve the Korg reference model by stage.** Map each stage to the source schematic. Track whether each parameter comes from the drawing, a component model, measurements, or a manual adjustment. Validate the filter sweep, oscillator tuning, delay time and feedback decay separately. Full schematic conversion and hardware sound fidelity require measurements beyond the current passive-branch audit.
4. **Make the Studio easier to package and run offline.** Package the Python/Node service and the browser interface together. Move audio processing to an AudioWorklet. Evaluate PDF parsing and compilation in a worker and repeat the vector RC upload-to-playback check offline before offering a standalone converter.
5. **Validate portable DSP on a native host.** Compile the same model for JavaScript and C++, drive both with the same signals, and compare responses. Once equivalent, test a single firmware, game engine, or plugin host and document its timing, CPU and memory constraints. Additional export targets should share the compiler inputs, fixtures and verification rather than introduce separate readers or repositories.

Before expanding circuit coverage, add a source-annotated fixture and define the expected graph and response. Record which code and fixtures were tested, the input conditions and the measured error. Use [project memory](../PROJECT_MEMORY.md) to track the next reproducible experiment.
