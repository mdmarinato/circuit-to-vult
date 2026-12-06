# circuit2vult

Generate portable Vult DSP from supported circuit descriptions for firmware, game audio, VST plugins, DIY synths and browser instruments. The Korg schematic is the first proof of concept. **cyBORG Delay monotrem** is a 48 kHz behavioral model based on the Korg Monotron Delay schematic. Its panel exposes the ribbon, volume, LFO rate and depth, filter cutoff, delay time, and feedback.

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

Open `http://localhost:3000/` to convert a PDF or `http://localhost:3000/monotron` to play the instrument. The converter accepts the bundled reference schematic by its SHA-256 digest. For other PDFs, it reads first-order RC low-pass and high-pass filters from a text netlist or a [single-cell vector drawing](examples/vector_rc.pdf). The drawing reader traces orthogonal wires between an IEC resistor and two capacitor plates, using nearby selectable values and IN, OUT and GND labels. Open `/workbench` to inspect the extracted page, components, nodes and Vult, then audition the compiled filter. A two-terminal variable resistor named VR1 (or another VR number) generates a resistance control. Fixed components produce a fixed filter. The workbench includes the supported netlist format.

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
| `scripts/build_lab.py` | Reproducible lab build |
| `monotron.html` | Generated offline instrument |

The reference DSP uses behavioral templates. Agreement with measurements from a physical Monotron Delay has yet to be established. The schematic and original product identification are attributed to Korg.

## Attribution and use

circuit2vult is independent of Korg. Korg and Monotron are trademarks of their respective owner. [Official Korg schematic (PDF)](https://www.korg.com/download/global/monotron_delay_schematic/monotron_DELAY_sch.pdf). Use materials for which you have the necessary rights. Conversion grants no third-party intellectual property rights.

[Project memory, activation guide and roadmap](PROJECT_MEMORY.md)
