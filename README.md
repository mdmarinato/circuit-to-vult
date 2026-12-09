# circuit2vult

Inspect schematics, audition circuits and export Vult DSP with **Circuit2DSP**.

[Open Circuit2DSP](https://circuit2dsp.mdmarinato.dpdns.org/) · [Download the latest release](https://github.com/mdmarinato/circuit-to-vult/releases/latest) · [Project status](PROJECT.md)

## Quick start

1. Open Circuit2DSP and pick an example or choose **Convert PDF / image / netlist**. A successful conversion opens **Vult source**. The Barton catalog opens playable examples. The BMC011 manual or a compatible color scan opens a circuit record, SPICE and Vult downloads, and an audio preview.
2. Change a component value and click **Listen**. Click a node to move the listening probe.
3. Open **Vult source** to generate code for the circuit output. If automatic conversion needs help with a scan, open **Manual review**, mark the region and anchors, review the values and paths, then choose **Load circuit and export Vult**. [Scan review guide](PROJECT.md#reviewed-rc-netlist)

| Supported input | Try it |
| --- | --- |
| Vector schematics | [RC](examples/vector_rc.pdf) · [Series RLC](fixtures/kicad/series_rlc.pdf) · [Sallen-Key](fixtures/kicad/sallen_key.pdf) |
| Netlists and PDFs with selectable netlist text | [Text netlist](examples/loaded_rc.cir) · [PDF netlist](examples/loaded_rc_multipage.pdf) |
| Reviewed single-page RC scans | [Low-pass](fixtures/raster/low_pass_scan.pdf) · [High-pass](fixtures/raster/high_pass_scan.pdf) |
| Audited BMC011 PDF and compatible color scans | [Wave Animator manual](https://www.bartonmusicalcircuits.com/saw/documentation.pdf) · [Module README and validation](database/circuits/bmc011/README.md) |

PDFs can be up to 10 MB and 20 pages. Low-resolution scans may need manual correction or a clearer source. [Tested scan conditions](PROJECT.md#degraded-scan-benchmark) · [Optional local OCR fallback](PROJECT.md#low-resolution-ocr-fallback)

## Run locally

Use Python 3.12 and Node.js 22 or newer. The reference setup is Debian 13 x86-64.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
npm ci --omit=dev
python app.py
```

Open **http://127.0.0.1:3000/**. For scan proposals, also install Tesseract and `requirements-review.txt`. [Local checks and dependencies](PROJECT.md#verify-and-rebuild)

## Releases and reference tests

The release includes the source archive, `poc-00.html` and `SHA256SUMS.txt`. Verify downloads with `sha256sum -c SHA256SUMS.txt`. POC 00 is a standalone behavioral player and one of the Studio reference tests. [Releases](https://github.com/mdmarinato/circuit-to-vult/releases) · [POC 00 audit scope](PROJECT.md#korg-monotron-delay)

**Reference tests** also includes the Falstad relaxation oscillator with both simulated output traces and a downloadable Vult model. [Oscillator comparison](PROJECT.md#falstad-relaxation-oscillator)

**Compare audio · synthetic reference** demonstrates synchronized A/B playback with an intentional sample delay and gain change. The readout gives the measured delay, level correction and RMS residual.

## Verify and contribute

[Current deployment and benchmark](PROJECT.md) · [Rebuild and test](PROJECT.md#verify-and-rebuild) · [Schematic source catalog](database/README.md) · [Conversion and validation roadmap](plano.md)

## Attribution and use

The online Studio runs on the Oracle VPS used by **freeforge**. The freeforge Cloudflare Worker forwards Studio requests through a Cloudflare Tunnel to that VPS. [freeforge](https://github.com/mdmarinato/freeforge) · [VPS setup and troubleshooting](https://github.com/mdmarinato/freeforge/blob/main/guides/stack.md) · [Studio deployment record](PROJECT.md#current-deployment)

The original code uses the MIT license. Vult, dependencies and reference schematics retain their own terms. [License](LICENSE) · [Vult by Leonardo Laguna Ruiz](https://www.vult-dsp.com/) · [Dependency licenses](PROJECT.md#dependency-licenses)
