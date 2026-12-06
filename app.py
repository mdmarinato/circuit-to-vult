from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import subprocess
import tempfile

from converter import ROOT, convert


class ConverterHandler(BaseHTTPRequestHandler):
    def do_GET(self):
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

    def do_POST(self):
        if self.path != "/convert":
            self.send_error(404)
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 10 * 1024 * 1024:
                self.reply(413, "text/plain", "Upload a PDF of up to 10 MB.".encode())
                return
            with tempfile.TemporaryDirectory() as work:
                pdf = Path(work) / "entrada.pdf"
                pdf.write_bytes(self.rfile.read(size))
                name, code = convert(pdf)
            self.reply(200, "text/plain; charset=utf-8", code.encode(), name)
        except ValueError as exc:
            self.reply(422, "text/plain; charset=utf-8", str(exc).encode())
        except subprocess.SubprocessError:
            self.reply(500, "text/plain", "Model generation failed.".encode())


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 3000), ConverterHandler).serve_forever()
