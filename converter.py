"""Convert the reference schematic or an RC cell specified in a PDF."""
import hashlib
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import pdfplumber

ROOT = Path(__file__).resolve().parent
MONOTRON = "ce0d8d050366265ff3b909af76357342763815105aacfebd1146abd0c52020ae"
SUFFIX = {"": 1, "k": 1e3, "meg": 1e6, "m": 1e-3, "u": 1e-6, "n": 1e-9, "p": 1e-12}


def convert(pdf):
    if hashlib.sha256(pdf.read_bytes()).hexdigest() == MONOTRON:
        with tempfile.TemporaryDirectory() as work:
            subprocess.run([sys.executable, ROOT / "circuit2vult/circuit2vult.py",
                            pdf.resolve(), "--out", work, "--end", "vultgen"],
                           capture_output=True, check=True, timeout=60)
            return "monotron_delay.vult", (Path(work) / "vultgen/monotron_delay.vult").read_text()
    try:
        with pdfplumber.open(pdf) as doc:
            if len(doc.pages) > 20:
                raise ValueError("Upload a PDF with at most 20 pages.")
            body = "\n".join(page.extract_text() or "" for page in doc.pages)
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("The PDF is invalid, encrypted, or unreadable.") from exc
    sections = re.findall(r"^\s*\.netlist\s*$([\s\S]*?)^\s*\.end\s*$", body.lower(), re.M)
    if len(sections) != 1:
        raise ValueError("Unrecognized schematic. Include one RC cell as selectable text between .netlist and .end.")
    parts = {}
    for line in sections[0].strip().splitlines():
        fields = line.split()
        if not fields or fields[0].startswith("*"):
            continue
        if len(fields) != 4:
            raise ValueError("Invalid netlist line.")
        name, a, b, raw = fields
        value = re.fullmatch(r"(\d+(?:\.\d*)?|\.\d+)(meg|[kmunp]?)", raw)
        if name[:1] not in ("r", "c") or name[0] in parts or not value:
            raise ValueError("Use one resistor and one capacitor with positive values.")
        parts[name[0]] = ({a, b}, float(value[1]) * SUFFIX[value[2]])
    if set(parts) != {"r", "c"}:
        raise ValueError("The netlist requires both a resistor and a capacitor.")
    (rnodes, r), (cnodes, c) = parts["r"], parts["c"]
    series, shunt = {"in", "out"}, {"out", "0"}
    if (rnodes, cnodes) == (series, shunt):
        kind, sign = "low_pass", "+"
    elif (cnodes, rnodes) == (series, shunt):
        kind, sign = "high_pass", "-"
    else:
        raise ValueError("Unsupported topology. Use nodes in, out and 0.")
    k = 2 * 48000 * r * c
    if not math.isfinite(k) or k <= 0:
        raise ValueError("The RC time constant is out of range.")
    gain = (1 if sign == "+" else k) / (1 + k)
    pole = (k - 1) / (k + 1)
    return f"{kind}.vult", f"""// Bilinear RC filter at 48 kHz
fun process(x:real) : real {{
  mem prev_x;
  mem prev_y;
  val y = {gain:.16f} * (x {sign} prev_x) + ({pole:.16f}) * prev_y;
  prev_x = x;
  prev_y = y;
  return y;
}}
"""
