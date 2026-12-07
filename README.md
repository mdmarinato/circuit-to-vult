# Circuit2DSP

Generate portable Vult DSP from supported circuit descriptions for firmware, game audio, VST plugins, DIY synths and browser instruments. The Korg schematic is the first proof of concept. **cyBORG Delay monotrem** is a 48 kHz behavioral model based on the Korg Monotron Delay schematic. Its panel exposes the ribbon, volume, LFO rate and depth, filter cutoff, delay time, and feedback.

## Play the instrument

Download the [standalone instrument](./monotron.html) using GitHub's **Download raw file** action, then open it in a browser. Press and slide on the ribbon to start audio. The **Signal lab** section includes the original reference PDF, the compiler input, SHA-256 fingerprints, and an offline copy of the entire page.

## Run Circuit Studio and the Vult converter

Use Python 3.11 or later. From the repository root:

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
npm ci
python app.py
```

Open `/studio` on port 3000 to inspect and listen to a supported linear circuit. Load a text netlist, a PDF with a selectable `.netlist` block, or the [vector RC drawing](examples/vector_rc.pdf). The hosted Studio uses Python to read PDFs and simulates the extracted netlist in the browser. The same HTML also runs standalone with text files or pasted netlists. Standalone PDF text extraction requires network access to pdf.js. Hosted uploads share the same circuit graph as RC Vult generation. Open **Component sources** to inspect PDF terminal coordinates or netlist line numbers.

Open `/workbench` to inspect PDF extraction evidence and export Vult. It generates and auditions compiled DSP for first-order RC filters. A two-terminal variable resistor named VR1 (or another VR number) generates a resistance control. The drawing reader traces orthogonal wires between an IEC resistor and two capacitor plates, using nearby selectable values and IN, OUT and GND labels.

Open `/monotron` to play the standalone reference instrument. The converter identifies the bundled Korg schematic by its SHA-256 digest and exports its behavioral model. Studio simulation of the Korg circuit requires a verified pin graph.

## Rebuild the standalone lab

With the Python dependencies installed, use Node.js and npm to run the pinned Vult compiler:

```sh
python scripts/build_lab.py --compiler node_modules/.bin/vultc
```

The build extracts the reference circuit blocks, generates the Vult model, appends the browser compilation entry point, and runs `vultc -jscode`. It embeds the compiler output, source and schematic in `monotron.html`. The browser sends the live panel settings to the compiled `Player_monotron_delay_do` function. No server or compiler is required for playback.

## Repository layout

| Path | Purpose |
| --- | --- |
| `app.py`, `converter.py`, `index.html` | Development server, PDF conversion, and upload interface |
| `examples/monotron_DELAY_sch.pdf` | Korg reference schematic |
| `circuit2vult/` | Schematic extraction, connectivity, block classification, and DSP generation |
| `web/` | Editable lab interface and Vult compiler entry point |
| `web/circuit-studio.html` | Linear netlist simulator and visual inspection interface |
| `scripts/build_lab.py` | Reproducible lab build |
| `monotron.html` | Generated offline instrument |

The reference DSP uses behavioral templates. Agreement with measurements from a physical Monotron Delay has yet to be established. The schematic and original product identification are attributed to Korg.

## Attribution and use

circuit2vult is independent of Korg. Korg and Monotron are trademarks of their respective owner. [Official Korg schematic (PDF)](https://www.korg.com/download/global/monotron_delay_schematic/monotron_DELAY_sch.pdf). Use materials for which you have the necessary rights. Conversion grants no third-party intellectual property rights.

[Project memory, activation guide and roadmap](PROJECT_MEMORY.md)
