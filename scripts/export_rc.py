"""Export the supported RC circuit from a PDF to JSON, SPICE and Vult with source provenance."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from converter import analyze


def export(pdf, output):
    model = analyze(pdf)
    if "circuit" not in model:
        raise ValueError("SPICE export supports RC circuits.")
    circuit = model["circuit"]
    lines = ["circuit2vult RC at nominal resistance", "V_input in 0 DC 0 AC 1"]
    for part in circuit["components"]:
        name = part["designator"]
        if part["adjustable"]:
            lines.append(f"* {name} at full resistance")
            name = f"R_{name}"
        first, second = part["terminals"]
        lines.append(f"{name} {first} {second} {part['value_si']:.17g}")
    lines.extend([".ac dec 12 20 20000", ".end", ""])

    output.mkdir(parents=True, exist_ok=True)
    (output / "circuit.json").write_text(json.dumps(circuit, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    (output / "circuit.cir").write_text("\n".join(lines), encoding="utf-8")
    source = model["source"].encode("utf-8")
    source_path = output / "Circuit.vult"
    source_path.write_bytes(source)
    provenance = {
        "schema_version": 1,
        "pdf_sha256": model["digest"],
        "vult_sha256": sha256(source).hexdigest(),
        "component_locations": model.get("component_locations", {}),
        "solver_coverage": model.get("coverage"),
    }
    (output / "provenance.json").write_text(
        json.dumps(provenance, indent=2, allow_nan=False) + "\n", encoding="utf-8",
    )
    return model


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        export(args.pdf, args.out)
    except (ValueError, OSError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
