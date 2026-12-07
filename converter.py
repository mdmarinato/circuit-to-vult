"""Convert the reference schematic or an RC cell specified in a PDF."""
from base64 import b64encode
from io import BytesIO
import json
import hashlib
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import pdfplumber

from circuit2vult.vultgen.rc_network import generate_rc_network
from circuit2vult.vultgen.sallen_key import generate_sallen_key
from circuit2vult.sallen_key_import import FOLLOWER, analyze_sallen_key
from rc_netlist import circuit_graph, parse_rc, read_components
from vector_rc import read_vector_rc

ROOT = Path(__file__).resolve().parent
REFERENCE_NOTICE = "REFERENCE TEMPLATE — DSP not derived from the PDF"
MONOTRON = "ce0d8d050366265ff3b909af76357342763815105aacfebd1146abd0c52020ae"


def convert(pdf):
    result = analyze(pdf)
    return result["filename"], result["source"]


def analyze(pdf, *, include_preview=False):
    digest = hashlib.sha256(pdf.read_bytes()).hexdigest()
    if digest == MONOTRON:
        with tempfile.TemporaryDirectory() as work:
            subprocess.run([sys.executable, ROOT / "circuit2vult/circuit2vult.py",
                            pdf.resolve(), "--out", work, "--end", "vultgen"],
                           capture_output=True, check=True, timeout=60)
            blocks = json.loads((Path(work) / "blocks.json").read_text())["blocos"]
            components = json.loads((Path(work) / "components.json").read_text())["componentes"]
            positions = {item["designador"]: item for item in components}
            evidence = [REFERENCE_NOTICE]
            for block in blocks:
                matches = [positions[k] for k in block["componentes"] if k in positions]
                if matches:
                    sample = matches[0]
                    evidence.append(f'{block["nome"]}: {len(matches)} candidates; e.g. {sample["designador"]} on page {sample["pagina"]}.')
            return dict(kind="reference", filename="monotron_delay.vult", digest=digest,
                        evidence=evidence, source=f"// {REFERENCE_NOTICE}\n" +
                        (Path(work) / "vultgen/monotron_delay.vult").read_text())
    try:
        with pdfplumber.open(pdf) as doc:
            if len(doc.pages) > 20:
                raise ValueError("Upload a PDF with at most 20 pages.")
            pages = [page.extract_text() or "" for page in doc.pages]
            drawing = None
            locations = {}
            preview = {}
            if len(pages) == 1 and ".netlist" not in pages[0].lower():
                page = doc.pages[0]
                drawing = read_vector_rc(page, locations=locations)
                preview["component_locations"] = locations
                if include_preview:
                    rendered = BytesIO()
                    width = max(1, round(1200 * page.width / max(page.width, page.height)))
                    page.to_image(width=width).save(rendered, format="PNG")
                    preview["schematic_preview"] = {
                        "bbox": list(page.bbox),
                        "png_base64": b64encode(rendered.getvalue()).decode("ascii"),
                    }
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("The PDF is invalid, encrypted, or unreadable.") from exc
    if drawing is not None and len(drawing.splitlines()) > 2:
        parts = sorted(read_components(drawing), key=lambda part: part.designator)
        graph = circuit_graph(parts)
        coverage = {}
        source = generate_rc_network(graph, coverage=coverage)
        evidence = [
            f"Page 1 · {part.designator} between {' and '.join(part.terminals)} "
            f"({part.value_si:g} {part.unit})."
            for part in parts
        ]
        return dict(kind="rc_network", filename="rc_network.vult", digest=digest,
                    evidence=evidence, control=None, source=source, circuit=graph,
                    coverage=coverage, **preview)

    sections = [(number, match) for number, page in enumerate(pages, 1)
                for match in re.findall(r"^\s*\.netlist\s*$([\s\S]*?)^\s*\.end\s*$", page.lower(), re.M)]
    if drawing is not None:
        sections = [(1, drawing)]
    if len(sections) != 1:
        raise ValueError("Unrecognized schematic. Include one RC cell as selectable text between .netlist and .end.")
    page, section = sections[0]
    if any(FOLLOWER.fullmatch(line.strip().split()[0]) for line in section.splitlines() if line.strip()):
        roles, follower = analyze_sallen_key(section)
        passive = [{"role": role, "designator": part.designator, "terminals": list(part.terminals),
                    "value_si": part.value_si} for role, part in roles.items()]
        source = generate_sallen_key(**{role: part.value_si for role, part in roles.items()})
        evidence = [f"Page {page} · {part.source_text} ({role})" for role, part in roles.items()]
        evidence.append(f"Page {page} · {follower['designator']} configured as an ideal voltage follower.")
        return dict(kind="sallen_key", filename="sallen_key.vult", digest=digest, source=source,
                    evidence=evidence, control=None, topology={"passive": passive, "follower": follower})

    circuit = parse_rc(section)
    r, c = circuit.resistor.value_si, circuit.capacitor.value_si
    kind = circuit.kind
    sign = "+" if kind == "low_pass" else "-"
    control = circuit.resistor.designator if circuit.resistor.adjustable else None
    evidence = ["Page 1 · Vector symbols and wire endpoints traced to IN, OUT and GND."] if drawing else []
    for part in (circuit.resistor, circuit.capacitor):
        a, b = part.terminals
        evidence.append(
            f"Page {page} · {part.source_text} → {part.kind.upper()} "
            f"between {a} and {b} ({part.value_si:g} {part.unit})."
        )
    time_constant = r * c
    k = 2 * 48000 * r * c
    if not math.isfinite(k) or k <= 0 or time_constant <= 0:
        raise ValueError("The RC time constant is out of range.")
    gain = (1 if sign == "+" else k) / (1 + k)
    pole = (k - 1) / (k + 1)
    evidence.append(f"{kind.replace('_', '-')}: R × C = {time_constant:.6g} s; nominal cutoff {(1 / (2 * math.pi)) / time_constant:.3g} Hz.")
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
                control=control, source=source, circuit=circuit.graph(), **preview)
