# circuit2vult

Convert supported schematics and netlists into Vult DSP. Use **Circuit2DSP** to inspect and audition circuits in your browser.

[Releases](https://github.com/mdmarinato/circuit-to-vult/releases) · [Quick start](#quick-start) · [Supported inputs](#supported-inputs) · [Development plan and validation](PROJECT.md)

## Quick start

The reference setup is Debian 13 x86-64 with Python 3.12 and Node.js 22 or newer. Extract the source archive or clone this repository, then run these commands from its root.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
npm ci --omit=dev
python app.py
```

Open **http://127.0.0.1:3000/**. In Workbench, upload the [RC schematic](examples/vector_rc.pdf), select **Generate model**, then use **Play test signal** or **Export Vult**. After installation, the local import, audition and export workflow works offline.

- **Studio** `/studio` inspects, edits and auditions the circuit.
- **Workbench** `/workbench` reviews the extracted circuit and exports Vult.
- **Monotron** `/monotron` plays a standalone behavioral model and links to the official reference.

## Supported inputs

| Input | Examples |
| --- | --- |
| Supported vector schematics | [RC](examples/vector_rc.pdf) · [KiCad series RLC](fixtures/kicad/series_rlc.pdf) · [KiCad Sallen-Key](fixtures/kicad/sallen_key.pdf) |
| Plain netlists and PDFs with selectable netlist blocks | [Text ladder](examples/loaded_rc.cir) · [Two-page ladder PDF](examples/loaded_rc_multipage.pdf) |
| Reviewed single-page RC scans | [Low-pass scan](fixtures/raster/low_pass_scan.pdf) · [High-pass scan](fixtures/raster/high_pass_scan.pdf) |

Uploads are limited to 10 MB and PDFs to 20 pages. Studio scan proposals require Tesseract and `python -m pip install -r requirements-review.txt`. Review and confirm the proposed components and wire paths before export. [Scan review and export](PROJECT.md#reviewed-rc-netlist)

See the [project record](PROJECT.md) for tested scan conditions, known limits and planned work.

## Releases

Download the source archive, standalone Monotron player and checksum file from the [latest release](https://github.com/mdmarinato/circuit-to-vult/releases/latest). Run `sha256sum -c SHA256SUMS.txt` in the download directory. Open `monotron.html` directly for the player or use Quick start for Studio.

## Monotron reference audit

For the scoped Studio audit, run `python scripts/prepare_reference.py` once. It downloads the official schematic, verifies its SHA-256 and prepares the local crop. To use a copy you already downloaded, pass `--pdf /path/to/monotron_DELAY_sch.pdf`. The behavioral player is available from the release. The audit verifies one RC branch. [Monotron evidence](PROJECT.md#korg-monotron-delay)

## Verify and contribute

Run the Python suite, fixture checks and Chromium verification from a clean checkout. The full suite uses the locally prepared Korg reference, Tesseract, OpenCV and ngspice's shared library. [Commands and test environment](PROJECT.md#verify-and-rebuild)

## Attribution and use

Original circuit2vult code is available under the [MIT License](LICENSE). Vult by Leonardo Laguna Ruiz, other dependencies and Korg's reference schematic retain their own terms. [Vult](https://www.vult-dsp.com/) · [Korg reference](https://www.korg.com/download/global/monotron_delay_schematic/monotron_DELAY_sch.pdf) · [Dependency licenses](PROJECT.md#dependency-licenses)
