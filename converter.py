"""Convert the reference schematic or an RC cell specified in a PDF."""
import json
import hashlib
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import pdfplumber

from vector_rc import read_vector_rc

ROOT = Path(__file__).resolve().parent
MONOTRON = "ce0d8d050366265ff3b909af76357342763815105aacfebd1146abd0c52020ae"
SUFFIX = {"": 1, "k": 1e3, "meg": 1e6, "m": 1e-3, "u": 1e-6, "n": 1e-9, "p": 1e-12}


def convert(pdf):
    result = analyze(pdf)
    return result["filename"], result["source"]


def read_pdf_sections(pdf):
    try:
        with pdfplumber.open(pdf) as doc:
            if len(doc.pages) > 20:
                raise ValueError("Upload a PDF with at most 20 pages.")
            pages = [page.extract_text() or "" for page in doc.pages]
            drawing = None
            if len(pages) == 1 and ".netlist" not in pages[0].lower():
                drawing = read_vector_rc(doc.pages[0])
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("The PDF is invalid, encrypted, or unreadable.") from exc
    sections = [(number, match) for number, page in enumerate(pages, 1)
                for match in re.findall(r"^\s*\.netlist\s*$([\s\S]*?)^\s*\.end\s*$", page.lower(), re.M)]
    if drawing is not None:
        sections = [(1, drawing)]
    return sections, drawing


def studio_netlist(pdf):
    if hashlib.sha256(pdf.read_bytes()).hexdigest() == MONOTRON:
        return None
    sections, _ = read_pdf_sections(pdf)
    if len(sections) != 1:
        raise ValueError("Use a supported RC drawing or one selectable .netlist block.")
    return f".netlist\n{sections[0][1].strip()}\n.end"


def analyze(pdf):
    digest = hashlib.sha256(pdf.read_bytes()).hexdigest()
    if digest == MONOTRON:
        with tempfile.TemporaryDirectory() as work:
            subprocess.run([sys.executable, ROOT / "circuit2vult/circuit2vult.py",
                            pdf.resolve(), "--out", work, "--end", "vultgen"],
                           capture_output=True, check=True, timeout=60)
            blocks = json.loads((Path(work) / "blocks.json").read_text())["blocos"]
            components = json.loads((Path(work) / "components.json").read_text())["componentes"]
            positions = {item["designador"]: item for item in components}
            evidence = []
            for block in blocks:
                matches = [positions[k] for k in block["componentes"] if k in positions]
                if matches:
                    sample = matches[0]
                    evidence.append(f'{block["nome"]}: {len(matches)} candidates; e.g. {sample["designador"]} on page {sample["pagina"]}.')
            return dict(kind="reference", filename="monotron_delay.vult", digest=digest,
                        evidence=evidence, source=(Path(work) / "vultgen/monotron_delay.vult").read_text())
    sections, drawing = read_pdf_sections(pdf)
    if len(sections) != 1:
        raise ValueError("Unrecognized schematic. Include one RC cell as selectable text between .netlist and .end.")
    parts = {}
    page, section = sections[0]
    control = None
    evidence = ["Page 1 · Vector symbols and wire endpoints traced to IN, OUT and GND."] if drawing else []
    for line in section.strip().splitlines():
        fields = line.split()
        if not fields or fields[0].startswith("*"):
            continue
        if len(fields) != 4:
            raise ValueError("Invalid netlist line.")
        name, a, b, raw = fields
        value = re.fullmatch(r"(\d+(?:\.\d*)?|\.\d+)(meg|[kmunp]?)", raw)
        variable = re.fullmatch(r"vr[0-9]+", name) is not None
        key = "r" if variable else name[0]
        if not re.fullmatch(r"(?:vr|r|c)[0-9]+", name) or key in parts or not value:
            raise ValueError("Use one resistor and one capacitor with positive values.")
        magnitude = float(value[1]) * SUFFIX[value[2]]
        if not math.isfinite(magnitude) or magnitude <= 0:
            raise ValueError("Component values must be finite and positive.")
        parts[key] = ({a, b}, magnitude)
        evidence.append(f"Page {page} · {line.strip().upper()} → {key.upper()} between {a} and {b} ({magnitude:g} {'ohms' if key == 'r' else 'F'}).")
        if variable:
            control = name.upper()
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
    evidence.append(f"{kind.replace('_', '-')}: R × C = {r*c:.6g} s; nominal cutoff {1/(2*math.pi*r*c):.3g} Hz.")
    if control:
        coefficients = f"""val k = {k:.16e} * setting;
  val gain = {'1.0' if sign == '+' else 'k'} / (1.0 + k);
  val pole = (k - 1.0) / (k + 1.0);"""
    else:
        coefficients = f"val gain = {gain:.16e};\n  val pole = {pole:.16e};"
    source = f"""// Bilinear RC filter, 48000 Hz. setting is the resistance fraction (0.01–1).
fun filter_sample(x:real, setting:real) : real {{
  mem prev_x;
  mem prev_y;
  {coefficients}
  val y = gain * (x {sign} prev_x) + pole * prev_y;
  prev_x = x;
  prev_y = y;
  return y;
}}
fun process(x:real) : real {{ return filter_sample(x, 1.0); }}
fun noteOn(note:int, velocity:int, channel:int) {{}}
fun noteOff(note:int, channel:int) {{}}
fun controlChange(control:int, value:int, channel:int) {{}}
"""
    return dict(kind=kind, filename=f"{kind}.vult", digest=digest, evidence=evidence,
                control=control, source=source)
