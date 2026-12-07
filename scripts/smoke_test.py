"""Exercise PDF upload and the compiled browser DSP without opening a browser."""

from base64 import b64decode
from functools import partial
from http.server import HTTPServer
from hashlib import sha256
import json
from math import isclose
import re
from pathlib import Path
import subprocess
import sys
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import ConverterHandler
from converter import REFERENCE_NOTICE


def verify(base):
    fetch = partial(urlopen, timeout=60)
    for route in ("/", "/workbench", "/monotron", "/studio"):
        with fetch(base + route) as response:
            if response.status != 200 or response.headers.get_content_type() != "text/html":
                raise RuntimeError(f"Unexpected response for {route}")

    fixture = (ROOT / "examples/vector_rc.pdf").read_bytes()
    cascade = (ROOT / "tests/corpus/rc/loaded_cascade.pdf").read_bytes()
    with fetch(Request(base + "/studio/netlist", data=cascade)) as response:
        rows = response.read().decode().splitlines()
    expected = {"R1": 1000, "R2": 4700, "R3": 10000, "C1": 1e-7, "C2": 4.7e-8}
    actual = {fields[0]: float(fields[3]) for fields in (row.split() for row in rows[1:-1])}
    if rows[0] != ".netlist" or rows[-1] != ".end" or actual.keys() != expected.keys() or any(
        not isclose(actual[name], value) for name, value in expected.items()
    ):
        raise RuntimeError("Unexpected Studio PDF netlist")
    with fetch(Request(base + "/analyze", data=fixture)) as response:
        model = json.load(response)
    if model["kind"] != "low_pass" or not any("159 Hz" in line for line in model["evidence"]):
        raise RuntimeError("Unexpected RC response")

    subprocess.run(
        ["node", "-e", """
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const kernel = {};
vm.runInNewContext(fs.readFileSync(0, 'utf8'), kernel);
const state = kernel.Circuit_filter_sample_init();
const first = kernel.Circuit_filter_sample(state, 1, 1);
const second = kernel.Circuit_filter_sample(state, 0, 1);
assert.ok(Math.abs(first - 1 / 97) < 1e-8, 'first impulse sample');
assert.ok(Math.abs(second - (1 + 95 / 97) / 97) < 1e-8, 'second impulse sample');
"""],
        input=model["kernel"],
        text=True,
        check=True,
        timeout=15,
    )

    cascade = (ROOT / "tests/corpus/rc/loaded_cascade.pdf").read_bytes()
    with fetch(Request(base + "/analyze", data=cascade)) as response:
        network = json.load(response)
    if network["kind"] != "rc_network" or "Circuit_filter_sample" not in network["kernel"]:
        raise RuntimeError("Cascade upload did not compile to a browser kernel")

    preview = network["schematic_preview"]
    if (len(preview["bbox"]) != 4 or not b64decode(preview["png_base64"], validate=True).startswith(b"\x89PNG\r\n\x1a\n")
            or len(network["component_locations"]) != 5):
        raise RuntimeError("Cascade upload returned incomplete schematic evidence")

    verify_passive_coverage(network)
    verify_correction(base, fetch, network)
    verify_reference(base, fetch)

    try:
        with fetch(Request(base + "/analyze", data=b"not a PDF")):
            raise RuntimeError("Invalid PDF was accepted")
    except HTTPError as error:
        with error:
            if error.code != 422:
                raise


def verify_passive_coverage(model):
    coverage = model["coverage"]
    if coverage["source_sha256"] != sha256(model["source"].encode()).hexdigest():
        raise RuntimeError("Coverage belongs to a different Vult source")
    for part in model["circuit"]["components"]:
        operations = coverage["components"][part["designator"]]
        if len(operations) != 1 or operations[0] != {
            "operation": "stamp", "name": part["designator"], "kind": part["kind"],
            "terminals": part["terminals"], "value_si": part["value_si"],
        }:
            raise RuntimeError(f"Incorrect solver contribution for {part['designator']}")


def verify_correction(base, fetch, network):
    graph = network["circuit"]
    capacitor = next(part for part in graph["components"] if part["designator"] == "C1")
    capacitor["value_si"] = 200e-9
    resistor = next(part for part in graph["components"] if part["designator"] == "R3")
    resistor["terminals"] = ["0", "mid"]

    def request():
        return Request(base + "/recompile", data=json.dumps(graph).encode(), headers={"Content-Type": "application/json"})

    with fetch(request()) as response:
        corrected = json.load(response)
    verify_passive_coverage(corrected)
    if corrected["circuit"] != graph:
        raise RuntimeError("Corrected response does not contain the submitted graph")
    subprocess.run(
        ["node", "-e", """
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
function sample(source) {
    const kernel = {};
    vm.runInNewContext(source, kernel);
    return kernel.Circuit_filter_sample(kernel.Circuit_filter_sample_init(), 1, 1);
}
const [original, corrected] = JSON.parse(fs.readFileSync(0, 'utf8')).map(sample);
assert.ok(Number.isFinite(original) && Number.isFinite(corrected));
assert.ok(Math.abs(original - corrected) > 1e-5, 'corrections change the compiled impulse');
"""],
        input=json.dumps([network["kernel"], corrected["kernel"]]), text=True, check=True, timeout=15,
    )

    resistor["terminals"] = ["mid", "mid"]
    try:
        with fetch(request()):
            raise RuntimeError("A correction shorting a component was accepted")
    except HTTPError as error:
        with error:
            if error.code != 422 or b"distinct" not in error.read():
                raise


def verify_reference(base, fetch):
    reference = (ROOT / "examples/monotron_DELAY_sch.pdf").read_bytes()
    with fetch(Request(base + "/analyze", data=reference)) as response:
        model = json.load(response)
    if model["kind"] != "reference" or REFERENCE_NOTICE not in model["evidence"]:
        raise RuntimeError("Unexpected Monotron analysis")
    if "fun monotron_delay_do(" not in model["source"]:
        raise RuntimeError("Monotron source is missing its entry point")
    with fetch(Request(base + "/convert", data=reference)) as response:
        if response.headers.get_filename() != "monotron_delay.vult":
            raise RuntimeError("Unexpected Monotron export filename")
        exported = response.read().decode("utf-8")
    if not exported.startswith(f"// {REFERENCE_NOTICE}\n"):
        raise RuntimeError("Reference source is missing its template notice")
    # Heuristic metadata can list nets in a different order across processes.
    analyzed_code = [line.partition("//")[0].rstrip() for line in model["source"].splitlines()]
    exported_code = [line.partition("//")[0].rstrip() for line in exported.splitlines()]
    if exported_code != analyzed_code:
        raise RuntimeError("Monotron export differs from the analyzed executable source")

    with fetch(base + "/monotron") as response:
        page = response.read().decode("utf-8")
    if f"<strong>{REFERENCE_NOTICE}</strong>" not in page:
        raise RuntimeError("Standalone player is missing its template notice")
    scripts = re.findall(r"<script>(.*?)</script>", page, flags=re.DOTALL)
    kernels = [script for script in scripts if "this.Player_monotron_delay_do = function(" in script]
    if len(kernels) != 1:
        raise RuntimeError("Expected one compiled Monotron kernel in the standalone page")

    subprocess.run(
        ["node", "-e", """
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const script = fs.readFileSync(0, 'utf8');
const engine = vm.runInNewContext(script + '\\nengine');
function render(pitch) {
    const state = engine.Player_monotron_delay_do_init();
    return Array.from({length: 4096}, () =>
        engine.Player_monotron_delay_do(state, pitch, 2.5, 0,
            1, 0, 3, 1, 2, 2, 2.5, 2.5, 1, 0, 0));
}
const samples = render(2);
const higher = render(3);
assert.ok(samples.every(Number.isFinite) && higher.every(Number.isFinite), 'finite audio');
assert.ok(samples.some(sample => Math.abs(sample) > 1e-6), 'nonzero audio');
assert.ok(samples.some((sample, index) => Math.abs(sample - higher[index]) > 1e-6),
    'pitch control changes the rendered audio');
"""],
        input=kernels[0],
        text=True,
        check=True,
        timeout=15,
    )


def main():
    with HTTPServer(("127.0.0.1", 0), ConverterHandler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            verify(f"http://127.0.0.1:{server.server_port}")
        finally:
            server.shutdown()
            thread.join()


if __name__ == "__main__":
    main()
