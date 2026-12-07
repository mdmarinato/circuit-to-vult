"""Typed circuit data and topology checks for the supported RC subset."""

from dataclasses import dataclass
import math
import re

SUFFIX = {"": 1, "k": 1e3, "meg": 1e6, "m": 1e-3, "u": 1e-6, "n": 1e-9, "p": 1e-12}


@dataclass(frozen=True)
class Component:
    designator: str
    kind: str
    terminals: tuple[str, str]
    value_si: float
    unit: str
    adjustable: bool
    source_text: str


@dataclass(frozen=True)
class RCCircuit:
    resistor: Component
    capacitor: Component
    kind: str

    def graph(self):
        """Return canonical connectivity independent of input format and row order."""
        return circuit_graph((self.resistor, self.capacitor))


def circuit_graph(parts):
    return {
        "schema_version": 1,
        "ports": {"input": "in", "output": "out", "ground": "0"},
        "components": [
            {
                "designator": part.designator,
                "kind": part.kind,
                "terminals": list(part.terminals),
                "value_si": part.value_si,
                "unit": part.unit,
                "adjustable": part.adjustable,
            }
            for part in parts
        ],
    }


def read_components(section):
    for line in section.strip().splitlines():
        fields = line.lower().split()
        if not fields or fields[0].startswith("*"):
            continue
        if len(fields) != 4:
            raise ValueError("Invalid netlist line.")
        name, a, b, raw = fields
        value = re.fullmatch(r"(\d+(?:\.\d*)?|\.\d+)(meg|[kmunp]?)", raw)
        adjustable = name.startswith("vr")
        kind = "r" if adjustable else name[0]
        if not re.fullmatch(r"(?:vr|r|c)[0-9]+", name) or not value:
            raise ValueError("Use one resistor and one capacitor with positive values.")
        magnitude = float(value[1]) * SUFFIX[value[2]]
        if not math.isfinite(magnitude) or magnitude <= 0:
            raise ValueError("Component values must be finite and positive.")
        terminals = tuple(sorted((a, b)))
        yield Component(
            name.upper(), kind, terminals, magnitude, "ohms" if kind == "r" else "F",
            adjustable, line.strip().upper(),
        )


def parse_rc(section):
    parts = {}
    for part in read_components(section):
        if part.kind in parts:
            raise ValueError("Use one resistor and one capacitor with positive values.")
        parts[part.kind] = part
    if set(parts) != {"r", "c"}:
        raise ValueError("The netlist requires both a resistor and a capacitor.")

    resistor, capacitor = parts["r"], parts["c"]
    series, shunt = ("in", "out"), ("0", "out")
    terminals = resistor.terminals, capacitor.terminals
    if terminals == (series, shunt):
        kind = "low_pass"
    elif terminals == (shunt, series):
        kind = "high_pass"
    else:
        raise ValueError("Unsupported topology. Use nodes in, out and 0.")
    return RCCircuit(resistor, capacitor, kind)


def validate_fixed_graph(graph):
    """Validate the bounded graph accepted by the interactive compiler."""
    ports = {"input": "in", "output": "out", "ground": "0"}
    if (not isinstance(graph, dict) or type(graph.get("schema_version")) is not int
            or graph["schema_version"] != 1 or graph.get("ports") != ports):
        raise ValueError("Expected a version 1 RC graph with IN, OUT and ground ports.")
    parts = graph.get("components")
    if not isinstance(parts, list) or not 2 <= len(parts) <= 32:
        raise ValueError("Expected between 2 and 32 fixed RC components.")
    for part in parts:
        if not isinstance(part, dict):
            raise ValueError("Expected an RC component object.")
        kind = part.get("kind")
        ref = part.get("designator")
        nodes = part.get("terminals")
        value = part.get("value_si")
        if (kind not in ("r", "c") or not isinstance(ref, str)
                or not re.fullmatch(r"[RC][0-9]{1,12}", ref)
                or ref[0].lower() != kind or part.get("adjustable") is not False
                or part.get("unit") != ("ohms" if kind == "r" else "F")):
            raise ValueError("Only fixed resistors and capacitors can be recompiled.")
        if (not isinstance(nodes, list) or len(nodes) != 2
                or any(not isinstance(node, str) or not re.fullmatch(r"0|[a-z][a-z0-9_]{0,63}", node) for node in nodes)
                or nodes[0] == nodes[1]):
            raise ValueError(f"{ref} requires two distinct, valid terminal nets.")
        if type(value) not in (int, float) or not 1e-30 <= value <= 1e30:
            raise ValueError(f"{ref} value must be between 1e-30 and 1e30 in SI units.")
