# circuit2vult

Generate portable Vult DSP from supported circuit descriptions for firmware, game audio, VST plugins, DIY synths and browser instruments. The Korg schematic is the first proof of concept. **cyBORG Delay monotrem** is a 48 kHz behavioral model based on the Korg Monotron Delay schematic. Its panel exposes the ribbon, volume, LFO rate and depth, filter cutoff, delay time, and feedback.

For completed milestones, open work, fidelity levels and acceptance criteria, see the [project roadmap](docs/ROADMAP.md). The [documentation index](docs/README.md) maps code, fixtures, test reports and references.

## Play the instrument

Download the [standalone instrument](./monotron.html) using GitHub's **Download raw file** action, then open it in a browser. Press and slide on the ribbon to start audio. The **Signal lab** section includes the original reference PDF, the compiler input, SHA-256 fingerprints, and an offline copy of the entire page.

## Run the converter

Use Python 3.11 or later. From the repository root:

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
npm ci
python app.py
```

Open `http://localhost:3000/` to convert a PDF or `http://localhost:3000/monotron` to play the instrument. The converter accepts the bundled reference schematic by its SHA-256 digest. For other PDFs, it reads first-order RC filters from selectable netlist text and fixed passive RC circuits from supported vector drawings, including the [single-cell example](examples/vector_rc.pdf) and the [loaded cascade](tests/corpus/rc/loaded_cascade.pdf). The drawing reader traces orthogonal wires between an IEC resistor and two capacitor plates, using nearby selectable values and IN, OUT and GND labels. Open `/workbench` to inspect the extracted page, components, nodes and Vult, then audition the compiled filter. A two-terminal variable resistor named VR1 (or another VR number) generates a resistance control. Fixed components produce a fixed filter. The workbench includes the supported netlist format.

## Rebuild the standalone lab

With the Python dependencies installed, use Node.js and npm to run the pinned Vult compiler:

```sh
python scripts/build_lab.py --compiler node_modules/.bin/vultc
```

The build extracts the reference circuit blocks, generates the Vult model, appends the browser compilation entry point, and runs `vultc -jscode`. It embeds the compiler output, source and schematic in `monotron.html`. The browser sends the live panel settings to the compiled `Player_monotron_delay_do` function. No server or compiler is required for playback.

## Verify changes

With the virtual environment active, the locked npm dependencies installed and ngspice on PATH, run the same checks as CI:

```sh
python -m pip install -r requirements-test.txt
make verify
```

The smoke check starts its own loopback HTTP server, uploads the bundled PDFs and executes the compiled RC filter and the standalone Monotron kernel in Node.js. The repository checks also rebuild the standalone instrument to a temporary output path and compare it with the committed HTML.

For RC inputs, `POST /analyze` includes a versioned `circuit` object with input, output and ground nets, component designators, terminals and SI values. The workbench continues to report extraction evidence alongside the generated Vult. See the [fidelity implementation plan](CIRCUIT_FIDELITY_PLAN.md) for the path from the supported RC subset to hardware-verified models.

## Export RC and verify against SPICE

```sh
python scripts/export_rc.py examples/vector_rc.pdf --out build/vector-rc
python -m pip install -r requirements-test.txt
python scripts/verify_rc_spice.py --report rc-spice.json
```

The export writes `circuit.json` and `circuit.cir`. The [RC JSON Schema](docs/schema/rc-circuit-v1.json) validates single-cell API graphs. Multi-element exports use the extended component list. The deck drives the input with an ideal 1 V AC source, includes explicit load components and uses full nominal resistance for variable resistors.

The verification command requires ngspice on PATH or `--ngspice /path/to/ngspice`, Node.js and the locked Vult compiler. For the vector low-pass and a synthetic text-PDF high-pass, it checks the graph against independent fixtures, compares the exported SPICE deck with a hand-authored deck, and measures the compiled Vult impulse response. The comparison uses 37 analog frequencies from 20 Hz to 20 kHz, mapped to the 48 kHz digital response via the bilinear transform. Gates are 0.01 dB and 0.1° maximum error. The full gate also covers loaded networks, SPICE and KiCad imports and fixed-position potentiometers. CI is configured to publish the comparison report.

## Compile a fixed RC network

```sh
python scripts/build_rc_network.py tests/corpus/rc/loaded_cascade.json --out Circuit.vult --coverage coverage.json
node_modules/.bin/vultc -jscode Circuit.vult
```

The optional `--coverage` report attributes each passive stamp, end-stop net merge and bypassed branch to its component. Its SHA-256 binds it to the generated Vult file.

The network compiler uses the RC graph field layout with additional components and internal nets. It supports fixed positive resistors and capacitors, linear potentiometers at a fixed position, an ideal voltage at the input port and a unique grounded DC solution. Source impedance and load are represented by explicit resistors. The compiler solves the trapezoidal update before emitting Vult coefficients so the generated audio function only evaluates the recurrence. The first-order JSON Schema describes the single-cell output. Multi-element vector uploads use the same field layout with additional components and internal nets.

The [three-terminal potentiometer fixture](tests/corpus/rc/potentiometer.json) uses `kind: "pot"`, an ordered `terminals` list of low end, wiper and high end, and a normalized `position` between 0 and 1, inclusive. The compiler stamps two resistances that sum to the nominal value. The position is selected when generating the Vult. The SPICE gate covers 0%, 25%, 75% and 100% under load. At either end stop the compiler merges the wiper net with the corresponding terminal. A short across the ideal input source is rejected.

The same SPICE verification command tests the loaded two-stage fixture, increased source impedance and a lower load resistance. It checks all three variants against ngspice for AC gain and phase, and checks the first 4 ms of a 1 V step with a 5 mV peak error limit. The nominal cascade is also compiled and compared at 44.1 and 96 kHz. Upload the [cascade PDF](tests/corpus/rc/loaded_cascade.pdf) in the workbench to extract its graph and audition the generated DSP. The same PDF can be passed to `scripts/export_rc.py` for graph JSON, a SPICE deck, generated Vult and provenance. The provenance file records the PDF and Vult SHA-256 hashes, available PDF component coordinates and passive solver coverage when available. It uses one page, selectable designators and values, IEC rectangular resistors, parallel capacitor plates and orthogonal wires. Label the ports `IN`, `OUT` and `GND`, and internal nodes with labels such as `NET_MID`. A segment ending on another segment forms a junction. At a crossing between segment interiors, a compact filled mark centered on the intersection connects the wires. Select a component in the workbench to highlight its designator, value and terminals on the uploaded page and read its connected nets. The coordinates in `component_locations` are PDF points measured from the top-left.

For fixed RC drawings, the component inspector also accepts a corrected SI value or a different net for either numbered terminal. On supported vector RC networks, select a designator and open **Solver contribution** to inspect its operations alongside the marked PDF terminals. **Download model coverage** exports all components and the SHA-256 of the current Vult source. **Apply correction** regenerates the Vult and browser audition kernel. The inspector retains the original PDF evidence beside the correction. **Download corrections** saves a JSON file keyed to the original PDF SHA-256. Upload that PDF again before loading its corrections. The server checks the edited graph and rejects invalid or singular circuits. This editor works with successfully extracted fixed RC graphs.

The extractor targets this drawing convention. General symbol recognition and sheet hierarchy remain separate work. The Monotron reference continues through its existing behavioral path.

## Import a fixed RC SPICE deck

```sh
python scripts/build_rc_network.py tests/corpus/rc/loaded_cascade.cir --spice --out Circuit.vult
```

The importer accepts a SPICE title line, fixed R/C elements with supported engineering suffixes, one ground-referenced `DC 0 AC 1` source, an optional AC sweep and `.end`. Use `--output-node` for a net other than `out`. Unsupported devices, includes and parameter expressions are rejected with line numbers. The SPICE gate also verifies the Vult built directly from the imported cascade deck.

## Import a KiCad XML netlist

```sh
kicad-cli sch export netlist --format kicadxml -o circuit.xml circuit.kicad_sch
python scripts/build_rc_network.py circuit.xml --kicad-xml --out Circuit.vult
```

The importer reads library symbols, component values and numbered pin assignments from the XML export. Use global net labels IN, OUT and GND, or pass the exact exported names with `--input-node`, `--output-node` and `--ground-node`. Local net names can include a sheet path. The supported Device symbols are R, R_US, R_Small, C, C_Small, C_Polarized, R_Potentiometer and R_Potentiometer_US. Capacitors use the ideal linear model.

For each three-terminal potentiometer, supply a position such as `--pot-position RV1=0.75`. Pin 2 is the wiper. Positions 0 and 1 connect it to pins 1 and 3 respectively. The compiler uses the position supplied at build time. Values such as 4k7, 100nF and 4n7 are accepted. An incomplete pin map or unsupported library symbol stops the import. The checked-in [cascade XML export](tests/corpus/rc/loaded_cascade.xml) was generated by KiCad 9.0.2 and is exercised by the SPICE comparison job.

## Repository layout

| Path | Purpose |
| --- | --- |
| `app.py`, `converter.py`, `index.html` | Development server, PDF conversion, and upload interface |
| `rc_netlist.py`, `vector_rc.py` | RC circuit representation and vector extraction |
| `examples/monotron_DELAY_sch.pdf` | Korg reference schematic |
| `circuit2vult/` | Schematic extraction, connectivity, block classification, and DSP generation |
| `web/` | Editable lab interface and Vult compiler entry point |
| `scripts/build_lab.py` | Reproducible lab build |
| `monotron.html` | Generated offline instrument |

The reference DSP uses behavioral templates. Agreement with measurements from a physical Monotron Delay has yet to be established. The schematic and original product identification are attributed to Korg.

## Attribution and use

circuit2vult is independent of Korg. Korg and Monotron are trademarks of their respective owner. [Official Korg schematic (PDF)](https://www.korg.com/download/global/monotron_delay_schematic/monotron_DELAY_sch.pdf). Use materials for which you have the necessary rights. Conversion grants no third-party intellectual property rights.

[Project memory, activation guide and roadmap](PROJECT_MEMORY.md) · [Phase 0 audit](docs/AUDIT.md)

### Ideal Sallen–Key prototype

Generate a unity-gain Sallen–Key low-pass from the four component values in ohms and farads.

```sh
python scripts/build_rc_network.py tests/corpus/rc/sallen_key.json --sallen-key --out Circuit.vult
```

R1 and R2 form the input chain. C1 connects their junction to the follower output and C2 connects the follower input to ground. The model assumes an ideal follower, ideal input drive and an unloaded output. The verification target compares nominal and doubled C2 against an independent ngspice deck at 48 kHz. PDF extraction for this topology is pending.

### Circuit Studio

Open `/studio` on the development server to inspect a live netlist, move the output probe and listen. Try the bundled [RC cascade PDF](tests/corpus/rc/loaded_cascade.pdf) for a drawing-to-netlist example. Open [the standalone HTML](web/circuit-studio.html) directly for text netlists and the four presets. [Integration and qualification notes](docs/CIRCUIT_STUDIO.md)

The PDF converter also accepts a selectable Sallen–Key netlist between `.netlist` and `.end`. Use `O1 out out sense` for the ideal follower, with terminals ordered as output, negative input and positive input. The converter recognizes the two resistor roles and two capacitor roles from connectivity and includes them in `/analyze` topology evidence. The follower symbol in a vector drawing still requires a separate extractor.
