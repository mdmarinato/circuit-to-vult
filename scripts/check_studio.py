"""Run the Studio, Vult and ngspice checks with a local Chromium instance."""

import base64
import ctypes
from http.server import HTTPServer
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from app import ConverterHandler
from monotron_audit import audit_monotron
from test_vector_topology import vector_fixture

FREQUENCIES = (125, 500, 2000, 6000, 12000)


def spice_responses(variants):
    spice = ctypes.CDLL("libngspice.so.0")
    spice.ngSpice_Init(*([None] * 7))

    def command(text):
        if spice.ngSpice_Command(text.encode()):
            raise RuntimeError(f"ngspice command failed: {text}")

    responses = {}
    with tempfile.TemporaryDirectory() as tmp:
        circuit = Path(tmp) / "branch.cir"
        result = Path(tmp) / "response.txt"
        for name, netlist in variants.items():
            body = "\n".join(netlist.splitlines()[1:-1])
            circuit.write_text(f"Passive test circuit\nVIN in 0 AC 1\n{body}\n.end\n")
            command(f"source {circuit}")
            readings = []
            for frequency in FREQUENCIES:
                # The trapezoidal companion models use the bilinear transform.
                warped = 48_000 / math.pi * math.tan(math.pi * frequency / 48_000)
                command(f"ac lin 1 {warped:.12g} {warped:.12g}")
                result.unlink(missing_ok=True)
                command(f"wrdata {result} v(out)")
                actual, real, imag = map(float, result.read_text().split())
                if not math.isclose(actual, warped, rel_tol=1e-8):
                    raise ValueError("ngspice returned an unexpected frequency")
                gain = 20 * math.log10(math.hypot(real, imag))
                phase = math.degrees(math.atan2(imag, real))
                readings.append([frequency, gain, phase])
            responses[name] = readings
    return responses


if __name__ == "__main__":
    audit = audit_monotron()
    if not audit["netlist"] or audit_monotron(open_wire=True)["netlist"] is not None:
        raise SystemExit("The intact and open Korg fixtures disagree with the audit gate.")
    with HTTPServer(("127.0.0.1", 0), ConverterHandler) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            ladder = (ROOT / "examples/loaded_rc.cir").read_text()
            request = {
                "url": f"http://127.0.0.1:{server.server_port}",
                "spice": spice_responses({
                    "3300p": audit["netlist"],
                    "6600p": audit["netlist"].replace("3300p", "6600p"),
                    "22k": ladder,
                    "44k": ladder.replace("22k", "44k"),
                }),
                "rotated_pdf": base64.b64encode(vector_fixture(rotation=270)).decode("ascii"),
            }
            subprocess.run(["node", ROOT / "scripts/check_studio.cjs"], cwd=ROOT,
                           input=json.dumps(request), text=True, check=True)
        finally:
            server.shutdown()
            worker.join()
