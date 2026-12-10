# Circuit2DSP

Convert supported schematics and netlists to Vult DSP. Inspect the circuit, change component values, and listen before exporting.

The long-term goal is to accept any circuit design through a common workflow, including analog, digital, and mixed-signal circuits. The built-in examples demonstrate individual capabilities. [Current coverage](docs/project.md#verified-coverage) · [Architecture direction](docs/roadmap.md#general-purpose-conversion)

[Open Studio](https://circuit2dsp.mdmarinato.dpdns.org/) · [Download a release](https://github.com/mdmarinato/circuit-to-vult/releases/latest)

## Get started

1. Choose a built-in example or upload a [vector schematic](examples/vector_rc.pdf), [text netlist](examples/loaded_rc.cir), or [RC scan](fixtures/raster/low_pass_scan.pdf).
2. Select **Listen** to audition the circuit. Select a node to move the listening probe.
3. Open **Vult source** to inspect and download the code. For a scan that needs review, follow the [manual review guide](docs/project.md#reviewed-rc-netlist).

PDF uploads support up to 10 MB and 20 pages. Studio also supports the audited [Barton BMC011 Wave Animator](database/circuits/bmc011/README.md). [Verified input coverage](docs/project.md#verified-coverage)

## Run locally

Use Python 3.12 and Node.js 22 or newer.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
npm ci --omit=dev
python app.py
```

Open [Studio on localhost](http://127.0.0.1:3000/). For scan review, see the [OpenCV and Tesseract setup](docs/project.md#verify-and-rebuild).

## Project links

[Roadmap](docs/roadmap.md) · [Test results](docs/project.md#independent-layout-recognition-baseline) · [Deployment](docs/project.md#deploy-under-the-freeforge-domain) · [Contributing](AGENTS.md) · [License and credits](docs/project.md#dependency-licenses)
