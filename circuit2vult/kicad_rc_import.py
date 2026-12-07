"""Read two-terminal fixed RC components from KiCad XML netlists."""

import math
import re
from xml.etree import ElementTree


def component_value(text, kind):
    unit = r"(?:Ω|ohms?)?" if kind in ("r", "pot") else r"F?"
    match = re.fullmatch(r"(\d+(?:\.\d*)?|\.\d+)\s*([RkKMmunpµμ]?)(\d*)" + unit, text.strip())
    if not match:
        raise ValueError(f"Unsupported KiCad {kind.upper()} value: {text}")
    number, prefix, fraction = match.groups()
    if fraction:
        if "." in number or not prefix:
            raise ValueError(f"Ambiguous KiCad component value: {text}")
        number += "." + fraction
    scale = {"": 1, "R": 1, "k": 1e3, "K": 1e3, "M": 1e6, "m": 1e-3,
             "u": 1e-6, "µ": 1e-6, "μ": 1e-6, "n": 1e-9, "p": 1e-12}
    value = float(number) * scale[prefix]
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"Expected a finite positive KiCad value: {text}")
    return value


def import_kicad_rc(contents, input_node="IN", output_node="OUT", ground_node="GND", positions=None):
    try:
        root = ElementTree.fromstring(contents)
    except ElementTree.ParseError as error:
        raise ValueError(f"Invalid KiCad XML: {error}") from error
    if root.tag != "export" or root.find("nets") is None:
        raise ValueError("Expected a KiCad XML netlist export")

    positions = dict(positions or {})
    parts = {}
    pins = {}
    for comp in root.findall("components/comp"):
        ref = comp.get("ref", "")
        if not re.fullmatch(r"(?:R|C|RV|VR)[0-9]+", ref) or ref in parts:
            raise ValueError(f"Unsupported or duplicate KiCad component: {ref}")
        kind = "pot" if ref.startswith(("RV", "VR")) else ref[0].lower()
        symbol = comp.find("libsource")
        supported = {"r": {"R", "R_US", "R_Small"}, "c": {"C", "C_Small", "C_Polarized"},
                     "pot": {"R_Potentiometer", "R_Potentiometer_US"}}
        if symbol is None or symbol.get("lib") != "Device" or symbol.get("part") not in supported[kind]:
            raise ValueError(f"Unsupported library symbol for {ref}")
        part = {"designator": ref, "kind": kind, "adjustable": False,
                "unit": "F" if kind == "c" else "ohms",
                "value_si": component_value(comp.findtext("value", ""), kind)}
        if kind == "pot":
            position = positions.pop(ref, None)
            if type(position) not in (int, float) or not 0 <= position <= 1:
                raise ValueError(f"Supply a position from 0 to 1 for {ref}")
            part["position"] = position
        parts[ref] = part
        pins[ref] = {}

    if positions:
        raise ValueError(f"Position supplied for unknown potentiometer: {next(iter(positions))}")

    net_names = {}
    used = set()
    for net in root.findall("nets/net"):
        name = net.get("name", "")
        canonical = "0" if name == ground_node else name.lower()
        if not name or canonical in used or (canonical in ("0", "gnd") and name != ground_node):
            raise ValueError(f"Ambiguous net name: {name}")
        used.add(canonical)
        net_names[name] = canonical
        for node in net.findall("node"):
            ref, pin = node.get("ref"), node.get("pin")
            if ref not in pins or pin not in ("1", "2", "3") or pin in pins[ref]:
                raise ValueError(f"Unknown or multiply assigned KiCad pin: {ref}.{pin}")
            pins[ref][pin] = canonical
    if len({input_node, output_node, ground_node}) != 3 or not {input_node, output_node, ground_node} <= net_names.keys():
        raise ValueError("Expected three distinct named input, output and ground nets")
    for ref, part in parts.items():
        expected = ["1", "2", "3"] if part["kind"] == "pot" else ["1", "2"]
        if set(pins[ref]) != set(expected):
            raise ValueError(f"Missing terminal assignment for {ref}")
        terminals = [pins[ref][pin] for pin in expected]
        part["terminals"] = terminals if part["kind"] == "pot" else sorted(terminals)
    return {"schema_version": 1, "ports": {"input": net_names[input_node], "output": net_names[output_node],
                                          "ground": "0"}, "components": list(parts.values())}
