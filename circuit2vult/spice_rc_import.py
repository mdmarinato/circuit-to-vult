"""Import the fixed RC subset of a SPICE deck for the graph compiler."""

import math
import re

SCALE = {"": 1, "p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3, "k": 1e3, "meg": 1e6, "g": 1e9}


def import_spice_rc(deck, output="out"):
    """Read R/C stamps and one ground-referenced unit AC voltage source."""
    lines = deck.splitlines()
    components = []
    input_node = None
    ended = False
    for number, line in enumerate(lines[1:], 2):  # SPICE reserves the first line for the title.
        fields = line.lower().split()
        if not fields or fields[0].startswith("*"):
            continue
        name, *args = fields
        if not ended and name == ".end" and not args:
            ended = True
        elif not ended and name == ".ac" and len(args) == 4 and args[0] in ("dec", "lin", "oct"):
            continue  # The graph represents the circuit, independent of the sweep.
        elif (not ended and re.fullmatch(r"v[a-z0-9_]+", name)
              and len(args) == 6 and args[1:] == ["0", "dc", "0", "ac", "1"] and input_node is None):
            input_node = args[0]
        elif not ended and re.fullmatch(r"[rc][a-z0-9_]+", name) and len(args) == 3:
            a, b, raw = args
            match = re.fullmatch(r"([+]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?)(p|n|u|m|k|meg|g)?", raw)
            if not match:
                raise ValueError(f"Line {number}: unsupported component value {raw}")
            value = float(match[1]) * SCALE[match[2] or ""]
            if not math.isfinite(value) or value <= 0:
                raise ValueError(f"Line {number}: expected a finite positive component value")
            if any(part["designator"] == name.upper() for part in components):
                raise ValueError(f"Line {number}: duplicate component {name}")
            components.append({
                "designator": name.upper(), "kind": name[0], "terminals": [a, b], "value_si": value,
                "unit": "ohms" if name[0] == "r" else "F", "adjustable": False,
            })
        else:
            raise ValueError(f"Line {number}: unsupported SPICE statement {name}")
    if input_node is None or not ended or not components:
        raise ValueError("Expected R/C components, one unit AC voltage source and .end")
    return {"schema_version": 1, "ports": {"input": input_node, "output": output.lower(), "ground": "0"},
            "components": components}
