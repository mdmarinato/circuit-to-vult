# circuit2vult

circuit2vult reads supported electronic schematics and netlists, builds an inspectable circuit graph, and generates Vult DSP for verified topologies. **Circuit2DSP** is the browser simulator.

## Quick start

Install Python 3.11 or newer, Node.js and npm. From the repository root, run:

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
npm ci
python app.py
```

Open `http://localhost:3000` in your browser. Once dependencies are installed, PDF import, simulation and Vult export run locally without internet access.

| Page | Use |
| --- | --- |
| `/studio` | Upload a PDF or netlist. Inspect node connections and component sources, change values and audition the circuit. |
| `/workbench` | Upload a supported circuit, review the extraction, audition the compiled model and select **Export Vult**. |
| `/monotron` | Play the original proof of concept and inspect its Vult and reference schematic. |

## Supported inputs

- Single-page vector RC schematics with the supported symbol and wiring conventions. [Vector RC example](examples/vector_rc.pdf)
- Single-page series RLC and ideal Sallen-Key drawings exported by KiCad in the default colors with property popups. [RLC example](fixtures/kicad/series_rlc.pdf) · [Sallen-Key example](fixtures/kicad/sallen_key.pdf)
- Plain netlists or PDFs with one selectable `.netlist` block, including blocks that span pages. Studio simulates supported linear components. Exports cover first-order RC, loaded RC ladders, series RLC, and unity-gain Sallen-Key low-pass circuits. [Two-page RC example](examples/loaded_rc_multipage.pdf) · [Text netlist](examples/loaded_rc.cir)

Uploads are limited to 10 MB and PDFs to 20 pages. The local server reports the content type of each PDF page. For an image-based drawing that needs review, Circuit2DSP previews the first image page and lets you check a straight span for gaps. The local CLI validates annotated first-order RC scans and can export a netlist or Vult. [Reviewed scan and commands](PROJECT.md#reviewed-rc-netlist)

Monotron playback uses behavioral models, with a separate pin-level audit of one filter branch.

## References and credits

- Vult is developed by Leonardo Laguna Ruiz. The local service uses pdfplumber. Verification uses ngspice, Chromium and Playwright. [Vult](https://www.vult-dsp.com/) · [pdfplumber](https://github.com/jsvine/pdfplumber) · [Dependency licenses](PROJECT.md#dependency-licenses)
- Korg published the Monotron Delay schematic used in the first proof of concept. circuit2vult is independent of Korg. The schematic and its reproductions retain their original rights and terms. [Official schematic](https://www.korg.com/download/global/monotron_delay_schematic/monotron_DELAY_sch.pdf)
- Project source currently has no project-wide license. Existing third-party terms apply to their respective materials. [Contributors](https://github.com/mdmarinato/circuit-to-vult/graphs/contributors)

[Development plan, validation results and research attributions](PROJECT.md)
