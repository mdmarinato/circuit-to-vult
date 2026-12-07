"""Recover one series RLC circuit from a default-color KiCad PDF export."""

from collections import defaultdict
from math import dist
import re

from vector_rc import KICAD_SYMBOL, KICAD_WIRE, filled_junction, orthogonal_segment, wire_graph


PROPERTY_PAIR = re.compile(
    rb'ShM\(\[\s*\["Reference = ([A-Za-z][A-Za-z0-9]*)"\],\s*'
    rb'\["Value = ([^"\r\n]{1,40})"\],\s*\]\);'
)
PASSIVE_VALUE = re.compile(r"\d+(?:\.\d+)?(?:meg|[kmunpM])?")


def _paper_segment(line):
    return orthogonal_segment((line["x0"], line["top"]), (line["x1"], line["bottom"]))


def _component_properties(page):
    for annotation in page.annots:
        payload = annotation["data"].get("A", {}).get("JS")
        match = PROPERTY_PAIR.fullmatch(payload) if isinstance(payload, bytes) else None
        if match:
            yield match[1].decode("ascii").lower(), match[2].decode("utf-8", errors="replace"), annotation


def _wire_groups(wires, dots):
    adjacency = wire_graph(wires, dots, 0.25)
    groups = {}
    for seed in range(len(wires)):
        pending = [seed]
        while pending:
            index = pending.pop()
            if index not in groups:
                groups[index] = seed
                pending.extend(adjacency[index])
    return groups


def trace_kicad_rlc(page):
    """Use literal KiCad component fields and derive the nets from drawn wires."""
    if page.pdf.metadata.get("Producer") != "KiCad PDF":
        return None
    parts = list(_component_properties(page))
    if not any(re.fullmatch(r"l[0-9]+", name) for name, _, _ in parts):
        return None

    def reject(reason):
        raise ValueError(f"KiCad RLC drawing: {reason}.")

    if (len(parts) != 3 or sorted(name[0] for name, _, _ in parts) != ["c", "l", "r"]
            or any(not re.fullmatch(r"[rcl][0-9]+", name) for name, _, _ in parts) or page.images):
        reject("expected exactly one resistor, inductor and capacitor")
    wires = [_paper_segment(line) for line in page.lines if line["stroking_color"] == KICAD_WIRE]
    if not 4 <= len(wires) <= 80:
        reject("expected straight wires in the default color theme")
    dots = []
    for curve in page.curves:
        if curve["stroking_color"] != KICAD_WIRE:
            continue
        width, height = curve["width"], curve["height"]
        if not (filled_junction(curve) and 1 <= min(width, height)
                and max(width, height) <= min(4, 1.2 * min(width, height))):
            reject("unsupported wire or junction mark")
        dots.append(((curve["x0"] + curve["x1"]) / 2, (curve["top"] + curve["bottom"]) / 2))

    groups = _wire_groups(wires, dots)
    ends = defaultdict(list)
    for index, segment in enumerate(wires):
        for point in segment:
            ends[point].append(index)

    def group_at(point):
        attached = {groups[index] for index in ends[point]}
        if len(attached) != 1:
            reject("ambiguous connection at an unmarked crossing")
        return attached.pop()

    nodes = {}
    anchors = set()
    words = page.extract_words()
    for label, node in (("IN", "in"), ("OUT", "out"), ("GND", "0")):
        points = {point for word in words if word["text"] == label for point in ends
                  if dist((word["x0"], word["bottom"]), point) <= 0.15}
        if len(points) != 1:
            reject(f"missing or ambiguous {label} wire label")
        point = points.pop()
        group = group_at(point)
        if group in nodes:
            reject("conflicting wire labels")
        nodes[group] = node
        anchors.add(point)

    rows = []
    origins = {}
    contacts = set()
    used_groups = set()
    for name, value, bounds in parts:
        if not PASSIVE_VALUE.fullmatch(value):
            reject(f"unsupported value for {name.upper()}")
        box = [bounds[k] for k in ("x0", "top", "x1", "bottom")]
        stems = [_paper_segment(line) for line in page.lines
                 if line["stroking_color"] == KICAD_SYMBOL
                 and (not line["width"] or not line["height"])
                 and box[0] <= line["x0"] <= line["x1"] <= box[2]
                 and box[1] <= line["top"] <= line["bottom"] <= box[3]]
        pins = sorted({point for segment in stems if sum(end in ends for end in segment) == 1
                       for point in segment if point in ends})
        if len(pins) != 2 or contacts.intersection(pins):
            reject(f"missing or ambiguous pin connection for {name.upper()}")
        pin_groups = [group_at(point) for point in pins]
        if len(set(pin_groups)) != 2:
            reject(f"{name.upper()} has both ends on one node")
        contacts.update(pins)
        used_groups.update(pin_groups)
        literal = value[:-1] + "meg" if value.endswith("M") else value.lower()
        origins[name] = {"label": box, "terminals": pins}
        rows.append((name, pin_groups, literal))

    if used_groups != set(groups.values()) or not nodes.keys() <= used_groups:
        reject("wire group has no component terminal")
    internal = used_groups - nodes.keys()
    if len(internal) != 1:
        reject("expected one internal node in the series stage")
    nodes[internal.pop()] = "a"
    for point in ends.keys() - contacts - anchors:
        if sum(all(lo <= v <= hi for lo, v, hi in zip(a, point, b)) for a, b in wires) < 2:
            reject("wire endpoint has no terminal, label or junction")

    netlist = "\n".join(" ".join((name, *(nodes[group] for group in pin_groups), value))
                        for name, pin_groups, value in rows)
    return netlist, origins
