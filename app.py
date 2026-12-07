from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import base64
import hashlib
import json
import subprocess
import tempfile

from circuit_graph import parse_netlist, to_netlist
from converter import MONOTRON, ROOT, analyze, analyze_netlist, pdf_circuit_graph, pdf_preview, studio_netlist
from monotron_audit import audit_monotron


class ConverterHandler(BaseHTTPRequestHandler):
    pdf_examples = {
        "/examples/vector_rc.pdf": ROOT / "examples/vector_rc.pdf",
        "/examples/loaded_rc_multipage.pdf": ROOT / "examples/loaded_rc_multipage.pdf",
        "/examples/series_rlc.pdf": ROOT / "fixtures/kicad/series_rlc.pdf",
        "/examples/sallen_key.pdf": ROOT / "fixtures/kicad/sallen_key.pdf",
    }

    def do_GET(self):
        if self.path == "/studio":
            self.reply(200, "text/html; charset=utf-8", (ROOT / "web/circuit-studio.html").read_bytes())
            return
        if self.path in ("/studio/monotron-audit", "/studio/monotron-audit?case=open"):
            audit = audit_monotron(open_wire=self.path.endswith("?case=open"))
            self.reply(200, "application/json", json.dumps(audit).encode())
            return
        if self.path == "/studio/monotron-crop":
            crop = ROOT / "fixtures/monotron/r71-c21.png"
            self.reply(200, "image/png", crop.read_bytes())
            return
        if self.path in self.pdf_examples:
            example = self.pdf_examples[self.path]
            self.reply(200, "application/pdf", example.read_bytes(), example.name)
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

    def reply_graph(self, graph, pdf=None):
        payload = {"graph": graph, "netlist": to_netlist(graph)}
        origin = graph["components"][0]["origin"]
        if pdf is not None and origin["kind"] == "pdf_vector":
            bounds, png = pdf_preview(pdf, origin["page"])
            payload["preview"] = {"bounds": bounds, "page": origin["page"],
                                  "png": base64.b64encode(png).decode("ascii")}
        self.reply(200, "application/json", json.dumps(payload).encode())

    def do_POST(self):
        if self.path not in ("/convert", "/analyze", "/netlist", "/circuit-graph"):
            self.send_error(404)
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 10 * 1024 * 1024:
                self.reply(413, "text/plain", "Upload a file of up to 10 MB.".encode())
                return
            data = self.rfile.read(size)
            text_input = self.headers.get_content_type() == "text/plain" and not data.startswith(b"%PDF")
            if self.path == "/circuit-graph" and text_input:
                self.reply_graph(parse_netlist(data.decode("utf-8-sig")))
                return
            with tempfile.TemporaryDirectory() as work:
                pdf = Path(work) / "entrada.pdf"
                pdf.write_bytes(data)
                if self.path == "/circuit-graph":
                    if hashlib.sha256(data).hexdigest() == MONOTRON:
                        self.reply(409, "text/plain", b"Open the Monotron branch audit.")
                    else:
                        preview = pdf if self.headers.get("X-Circuit-Preview") == "1" else None
                        self.reply_graph(pdf_circuit_graph(pdf), preview)
                    return
                if self.path == "/netlist":
                    netlist = studio_netlist(pdf)
                    if netlist is None:
                        self.reply(409, "text/plain", b"The Monotron pin graph is incomplete. Open /workbench to inspect the extraction evidence.")
                        return
                    self.reply(200, "text/plain; charset=utf-8", netlist.encode())
                    return
                result = analyze_netlist(data) if text_input else analyze(pdf)
                if self.path == "/analyze":
                    if result["kind"] != "reference":
                        compiler = ROOT / "node_modules/.bin/vultc"
                        if not compiler.is_file():
                            self.reply(503, "text/plain", b"Install the locked Vult compiler with npm ci.")
                            return
                        model = Path(work) / "Circuit.vult"
                        model.write_text(result["source"])
                        kernel = subprocess.check_output([compiler, "-jscode", model], text=True, timeout=15)
                        if "this.Circuit_filter_sample = function(" not in kernel:
                            raise ValueError("The browser compiler could not build this model.")
                        result["kernel"] = kernel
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
