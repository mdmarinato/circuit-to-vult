"""Converte o esquema de referência ou uma célula RC descrita no PDF."""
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
                raise ValueError("O limite é de 20 páginas.")
            body = "\n".join(page.extract_text() or "" for page in doc.pages)
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("PDF inválido, protegido ou ilegível.") from exc
    sections = re.findall(r"^\s*\.netlist\s*$([\s\S]*?)^\s*\.end\s*$", body.lower(), re.M)
    if len(sections) != 1:
        raise ValueError("Esquema sem modelo reconhecido. Inclua uma seção .netlist até .end com a célula RC.")
    parts = {}
    for line in sections[0].strip().splitlines():
        fields = line.split()
        if not fields or fields[0].startswith("*"):
            continue
        if len(fields) != 4:
            raise ValueError("Linha de netlist inválida.")
        name, a, b, raw = fields
        value = re.fullmatch(r"(\d+(?:\.\d*)?|\.\d+)(meg|[kmunp]?)", raw)
        if name[:1] not in ("r", "c") or name[0] in parts or not value:
            raise ValueError("O modelo RC aceita um resistor e um capacitor com valores positivos.")
        parts[name[0]] = ({a, b}, float(value[1]) * SUFFIX[value[2]])
    if set(parts) != {"r", "c"}:
        raise ValueError("Falta um resistor ou capacitor.")
    (rnodes, r), (cnodes, c) = parts["r"], parts["c"]
    series, shunt = {"in", "out"}, {"out", "0"}
    if (rnodes, cnodes) == (series, shunt):
        kind, sign = "passa_baixas", "+"
    elif (cnodes, rnodes) == (series, shunt):
        kind, sign = "passa_altas", "-"
    else:
        raise ValueError("Topologia incompatível. Use os nós in, out e 0.")
    k = 2 * 48000 * r * c
    if not math.isfinite(k) or k <= 0:
        raise ValueError("Constante de tempo RC fora da faixa.")
    gain = (1 if sign == "+" else k) / (1 + k)
    pole = (k - 1) / (k + 1)
    return f"{kind}.vult", f"""// Filtro RC por transformada bilinear, 48000 Hz
fun process(x:real) : real {{
  mem prev_x;
  mem prev_y;
  val y = {gain:.16f} * (x {sign} prev_x) + ({pole:.16f}) * prev_y;
  prev_x = x;
  prev_y = y;
  return y;
}}
"""
