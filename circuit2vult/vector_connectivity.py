"""Trace local, orthogonal PDF wiring between independently located terminals."""

from itertools import combinations, pairwise

from .nets import Point, UnionFind, ponto_para_segmento_dist

# PDF points. Small enough to keep the two plates of C21 electrically separate.
WIRE_TOLERANCE = 0.25


def junction_center(shape):
    """Locate a compact, nearly square filled vector mark."""
    width = shape["x1"] - shape["x0"]
    height = shape["bottom"] - shape["top"]
    if shape["fill"] and 1.5 <= width <= 4 and 1.5 <= height <= 4 and abs(width - height) < 0.5:
        return shape["x0"] + width / 2, shape["top"] + height / 2
    return None


def crop_wiring(page, bbox):
    """Read straight strokes, orthogonal polylines and compact filled dots."""
    left, top, right, bottom = bbox
    crop = page.crop(bbox)
    wires, junctions = [], []
    for shape in (*crop.curves, *crop.rects):
        center = junction_center(shape)
        if center:
            junctions.append(Point(*center))

    for stroke in (*crop.lines, *crop.curves):
        if stroke["fill"] or any(step[0] not in ("m", "l") for step in stroke["path"]):
            continue
        segments = list(pairwise(stroke["pts"]))
        if any(x1 != x2 and y1 != y2 for ((x1, y1), (x2, y2)) in segments):
            continue
        for ((x1, y1), (x2, y2)) in segments:
            if max(x1, x2) < left or min(x1, x2) > right or max(y1, y2) < top or min(y1, y2) > bottom:
                continue
            a = Point(min(right, max(left, x1)), min(bottom, max(top, y1)))
            b = Point(min(right, max(left, x2)), min(bottom, max(top, y2)))
            if a != b:
                wires.append((a, b))
    return wires, junctions


def trace_terminals(wires, junctions, terminals):
    """Return terminal groups and unresolved terminals without guessing a net."""
    def touches(point, wire):
        return ponto_para_segmento_dist(point, *wire) <= WIRE_TOLERANCE

    groups = UnionFind()
    for (i, first), (j, second) in combinations(enumerate(wires), 2):
        if any(touches(p, second) for p in first) or any(touches(p, first) for p in second):
            groups.union(i, j)
    for dot in junctions:
        dot_id = ("dot", dot)
        for index, wire in enumerate(wires):
            if touches(dot, wire):
                groups.union(dot_id, index)

    nets, unresolved = {}, []
    for name, point in terminals.items():
        candidates = {groups.find(i) for i, wire in enumerate(wires) if touches(point, wire)}
        if len(candidates) != 1:
            unresolved.append(name)
            continue
        nets.setdefault(candidates.pop(), []).append(name)
    return sorted(sorted(names) for names in nets.values()), sorted(unresolved)
