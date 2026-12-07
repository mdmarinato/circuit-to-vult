# circuit2vult

Convert supported schematics and netlists into Vult DSP. Use **Circuit2DSP** to inspect and audition circuits in your browser.

[Quick start](#quick-start) · [Supported inputs](#supported-inputs) · [Development plan and validation](PROJECT.md)

## Quick start

Install Python 3.11 or newer, Node.js and npm. From the repository root, run the local app.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
npm ci
python app.py
```

Open **http://localhost:3000/** and try the [RC schematic](examples/vector_rc.pdf). PDF import, simulation and Vult export run locally after setup.

- **Studio** `/studio` inspects, edits and auditions the circuit.
- **Workbench** `/workbench` reviews the extracted circuit and exports Vult.
- **Monotron** `/monotron` plays the behavioral model and shows its reference schematic.

## Supported inputs

| Input | Examples |
| --- | --- |
| Supported vector schematics | [RC](examples/vector_rc.pdf) · [KiCad series RLC](fixtures/kicad/series_rlc.pdf) · [KiCad Sallen-Key](fixtures/kicad/sallen_key.pdf) |
| Plain netlists and PDFs with selectable netlist blocks | [Text ladder](examples/loaded_rc.cir) · [Two-page ladder PDF](examples/loaded_rc_multipage.pdf) |
| Reviewed single-page RC scans | [Low-pass scan](fixtures/raster/low_pass_scan.pdf) · [High-pass scan](fixtures/raster/high_pass_scan.pdf) |

Uploads are limited to 10 MB and PDFs to 20 pages. Scan proposals in Studio require local OpenCV and Tesseract. Review and confirm the proposals before export. [Scan review and export](PROJECT.md#reviewed-rc-netlist)

## Attribution and use

Original circuit2vult code is available under the [MIT License](LICENSE). Vult by Leonardo Laguna Ruiz, other dependencies and Korg's reference schematic retain their own terms. [Vult](https://www.vult-dsp.com/) · [Korg reference](https://www.korg.com/download/global/monotron_delay_schematic/monotron_DELAY_sch.pdf) · [Dependency licenses](PROJECT.md#dependency-licenses)
