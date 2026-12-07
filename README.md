# Circuit2DSP

Circuit2DSP turns supported circuit descriptions into inspectable digital signal processing. **Circuit Studio** is the browser interface for inspecting and simulating a circuit. **Vult** is the first code export target. The repository and Python package retain the `circuit-to-vult` and `circuit2vult` names.

## Quick start

Install Python 3.11 or newer, Node.js and npm, then run these commands from the repository root.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
npm ci
python app.py
```

| Route | What it does |
| --- | --- |
| `/studio` | Load the [vector RC example](examples/vector_rc.pdf), a text netlist, or a PDF containing a selectable `.netlist` block. Explore node voltages, change component values and listen to the output. Select a component in the graph or **Component sources** to highlight its terminals on the uploaded vector PDF. Text netlists retain line numbers. |
| `/workbench` | Upload a PDF or text netlist, inspect the extraction evidence, listen to the compiled RC model, and use **Export Vult** to download the source. |
| `/monotron` | Play the **cyBORG Delay monotrem** reference instrument. Its Signal Lab provides the compiler input, fingerprints and the reference schematic. |

The server listens on port 3000. For local development, open `http://localhost:3000/studio` on the machine running the server. In a managed Cloud environment, use its shared browser or configured preview.

## Supported workflows

- **Vector PDFs.** The reader handles an isolated first-order low-pass or high-pass RC cell with one IEC rectangular resistor, two parallel capacitor plates, orthogonal wires drawn as lines or multi-segment paths, selectable component values, and IN and OUT labels. Ground can be specified by a GND label or by a connected three-bar symbol. Fixtures verify quarter-turn rotations, uniform resizing, T-junctions, crossings with and without dots, and ground symbols with connected and disconnected leads. Unknown symbols, ambiguous terminals and conflicting labels stop conversion. See [verification notes](docs/example-evidence.md).
- **Linear netlists.** Studio accepts resistors, two-terminal variable resistors, capacitors, inductors and ideal op-amps. Hosted PDF and netlist uploads use a shared graph with component and terminal provenance. Studio simulates the graph in JavaScript. The Vult generator derives coefficients from the graph for first-order RC filters and fixed two-stage ladders with an optional output load at 48 kHz. It also exports fixed [series RLC](examples/series_rlc.cir) and [unity-gain Sallen-Key](examples/sallen_key.cir) low-pass circuits. Try [the loaded ladder netlist](examples/loaded_rc.cir) for a circuit with an output load. Use a `VR` designator for a variable resistance in a first-order RC model.
- **Korg schematic audit.** Upload the bundled [Monotron Delay schematic](examples/monotron_DELAY_sch.pdf) or select **Audit Korg schematic** in Studio. The audit checks the annotated R71/C21/R73 branch and shows the pins on the source crop. The intact branch can be simulated with an ideal input and an explicit 10 kΩ test load. The synthetic open-wire case identifies the two disconnected terminals and disables branch simulation.
- **Offline playback.** Download [`monotron.html`](monotron.html) and open it in a browser. Press and slide on the ribbon to start audio. The complete instrument uses behavioral models for oscillator, modulation, filter, delay and amplifier. Its fidelity to physical hardware has yet to be measured. [Circuit Studio's HTML](web/circuit-studio.html) also runs independently with pasted netlists and text files. Its standalone PDF text reader loads PDF.js over the network.

## Verify and rebuild

```sh
python -m unittest discover -s tests -v
python scripts/check_examples.py
python scripts/check_studio.py
python scripts/build_lab.py --compiler node_modules/.bin/vultc
```

The Studio check requires Playwright for Node, Chromium and the ngspice shared library. It compares 48 kHz impulse responses from the browser solver and compiled Vult, and checks gain and phase against ngspice for the loaded RC ladder, the two second-order examples, and the isolated Korg branch. See [test requirements, test conditions and results](docs/example-evidence.md#studio-verification-at-48-khz).

The lab build regenerates the tracked `monotron.html` using the locked Vult compiler. It embeds the reference PDF, exact compiler input, and generated JavaScript. Playback requires only the HTML and a browser.

## Project map

| Path | Purpose |
| --- | --- |
| `app.py`, `converter.py`, `circuit_graph.py` | HTTP routes, PDF ingestion, shared netlist graph and RC code export |
| `vector_rc.py`, `rc_ladder.py`, `second_order.py` | Vector RC recognition, wire tracing, and fixed two-stage RC, RLC, and Sallen-Key export |
| `web/circuit-studio.html`, `web/workbench.html` | Browser simulation and Vult export interfaces |
| `monotron_audit.py`, `fixtures/monotron/` | Scoped Korg pin audit, reference annotation and schematic crop |
| `circuit2vult/` | General reference extraction, block classification and Vult generation |
| `scripts/`, `tests/` | Reproducible lab build, regression tests and browser verification |

[Eight-phase roadmap and delivery record](docs/roadmap.md) · [Developer handoff](PROJECT_MEMORY.md) · [Licensing and credits](docs/credits-and-licenses.md)
