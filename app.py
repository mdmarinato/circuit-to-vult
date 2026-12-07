from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import json
import subprocess
import tempfile

from converter import ROOT, analyze
from circuit2vult.vultgen.rc_network import generate_rc_network
from rc_netlist import validate_fixed_graph


class ConverterHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/examples/vector_rc.pdf":
            self.reply(200, "application/pdf", (ROOT / "examples/vector_rc.pdf").read_bytes(), "vector_rc.pdf")
            return
        if self.path == "/studio":
            self.reply(200, "text/html; charset=utf-8", (ROOT / "web/circuit-studio.html").read_bytes())
            return
        if self.path == "/workbench":
            self.reply(200, "text/html; charset=utf-8", (ROOT / "web/workbench.html").read_bytes())
            return
        if self.path == "/monotron":
            self.reply(200, "text/html; charset=utf-8", (ROOT / "monotron.html").read_bytes())
            return
        if self.path != "/":
            self.send_error(404)
            return
        self.reply(200, "text/html; charset=utf-8", (ROOT / "index.html").read_bytes())

    def reply(self, status, mime, body, filename=None):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.end_headers()
        self.wfile.write(body)

    def compile_model(self, source, work):
        compiler = ROOT / "node_modules/.bin/vultc"
        model = Path(work) / "Circuit.vult"
        model.write_text(source)
        kernel = subprocess.check_output([compiler, "-jscode", model], text=True, timeout=15)
        if "this.Circuit_filter_sample = function(" not in kernel:
            raise ValueError("The browser compiler could not build this model.")
        return kernel

    def do_POST(self):
        if self.path not in ("/convert", "/analyze", "/recompile", "/studio/netlist"):
            self.send_error(404)
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            editing = self.path == "/recompile"
            limit = 64 * 1024 if editing else 10 * 1024 * 1024
            if not 0 < size <= limit:
                message = "Submit a graph of up to 64 KiB." if editing else "Upload a PDF of up to 10 MB."
                self.reply(413, "text/plain", message.encode())
                return
            body = self.rfile.read(size)
            with tempfile.TemporaryDirectory() as work:
                if editing:
                    graph = json.loads(body)
                    validate_fixed_graph(graph)
                    coverage = {}
                    source = generate_rc_network(graph, coverage=coverage)
                    result = {"kind": "rc_network", "filename": "corrected_rc.vult",
                              "circuit": graph, "source": source, "coverage": coverage}
                else:
                    pdf = Path(work) / "entrada.pdf"
                    pdf.write_bytes(body)
                    result = analyze(pdf, include_preview=self.path == "/analyze")
                if self.path == "/studio/netlist":
                    graph = result.get("circuit")
                    if graph is None:
                        raise ValueError("Studio PDF import requires an extracted RC circuit.")
                    rows = [".netlist"]
                    for part in graph["components"]:
                        first, second = part["terminals"]
                        rows.append(f'{part["designator"]} {first} {second} {part["value_si"]:.17g}')
                    rows.extend([".end", ""])
                    self.reply(200, "text/plain; charset=utf-8", "\n".join(rows).encode())
                    return
                if self.path != "/convert":
                    if result["kind"] != "reference":
                        if not (ROOT / "node_modules/.bin/vultc").is_file():
                            self.reply(503, "text/plain", b"Install the locked Vult compiler with npm ci.")
                            return
                        result["kernel"] = self.compile_model(result["source"], work)
                    self.reply(200, "application/json", json.dumps(result).encode())
                    return
                name, code = result["filename"], result["source"]
            self.reply(200, "text/plain; charset=utf-8", code.encode(), name)
        except ValueError as exc:
            self.reply(422, "text/plain; charset=utf-8", str(exc).encode())
        except subprocess.SubprocessError:
            self.reply(500, "text/plain", "Model generation failed.".encode())


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 3000), ConverterHandler).serve_forever()
