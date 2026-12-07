"""Read a labeled orthogonal RC drawing with IEC resistor and capacitor symbols."""
from collections import defaultdict
from itertools import combinations
from math import dist
import re

from circuit2vult.vector_connectivity import junction_center


def read_vector_rc(page, *, locations=None):
    def reject(reason):
        raise ValueError(f"Vector RC drawing: {reason}.")

    words = page.extract_words()
    rectangles, dots = [], []
    for rect in page.rects:
        dot = junction_center(rect)
        if dot:
            dots.append(dot)
        else:
            rectangles.append(rect)
    for curve in page.curves:
        dot = junction_center(curve)
        if dot:
            dots.append(dot)
            continue
        path = curve["path"]
        points = [op[1] for op in path if op[0] in ("m", "l")]
        corners = {(x, y) for x in (curve["x0"], curve["x1"])
                   for y in (curve["top"], curve["bottom"])}
        if (len(points) != 4 or set(points) != corners or path[-1][0] != "h"
                or any(op[0] not in ("m", "l", "h") for op in path)
                or any(a[0] != b[0] and a[1] != b[1] for a,b in zip(points, points[1:]+points[:1]))):
            reject("unsupported vector path")
        rectangles.append(curve)
    if not 1 <= len(rectangles) <= 16 or not 4 <= len(page.lines) <= 160 or page.images:
        reject("expected rectangular resistors, capacitor plates and straight wires")
    lines = []
    for line in page.lines:
        a = (round(line["x0"], 2), round(line["top"], 2))
        b = (round(line["x1"], 2), round(line["bottom"], 2))
        if a == b or (a[0] != b[0] and a[1] != b[1]):
            reject("unsupported diagonal or zero-length wire")
        lines.append((a, b))
    center = lambda pair: tuple((a+b)/2 for a,b in zip(*pair))
    ends = {p for line in lines for p in line}
    def snap(point):
        nearby = [p for p in ends if dist(p,point)<=0.6]
        if len(nearby)!=1:
            reject("missing or ambiguous component terminal")
        return nearby[0]
    resistors = []
    for rect in rectangles:
        x, y, w, h = rect["x0"], rect["top"], rect["width"], rect["height"]
        if min(w, h) <= 0 or max(w, h) < 1.5 * min(w, h):
            reject("ambiguous resistor shape")
        pins = [(x, y+h/2), (x+w, y+h/2)] if w > h else [(x+w/2, y), (x+w/2, y+h)]
        resistors.append(list(map(snap, pins)))
    plates = []
    for i,j in combinations(range(len(lines)),2):
        a,b = lines[i]; c,d = lines[j]
        horizontal = a[1]==b[1]
        axis = 0 if horizontal else 1
        if a[axis]!=c[axis] or b[axis]!=d[axis] or (c[1]==d[1])!=horizontal:
            continue
        gap=dist(a,c)
        if not 1 <= gap <= dist(a,b)*0.75:
            continue
        midpoints = [center(lines[k]) for k in (i,j)]
        if all(any(dist(m,p)<=0.6 for p in ends) for m in midpoints):
            plates.append((i,j,midpoints))
    plate_indices = [index for i, j, _ in plates for index in (i, j)]
    if not plates or len(set(plate_indices)) != len(plate_indices):
        reject("could not identify unambiguous wired pairs of capacitor plates")
    capacitors = [list(map(snap, mids)) for _, _, mids in plates]
    plate_set = set(plate_indices)
    wires = [line for index, line in enumerate(lines) if index not in plate_set]
    vertices = {p for line in wires for p in line}
    vertical = [(a, b) for a, b in wires if a[0] == b[0]]
    horizontal = [(a, b) for a, b in wires if a[1] == b[1]]
    for dot in dots:
        intersections = {
            (v0[0], h0[1])
            for v0, v1 in vertical for h0, h1 in horizontal
            if h0[0] <= v0[0] <= h1[0] and v0[1] <= h0[1] <= v1[1]
            and dist(dot, (v0[0], h0[1])) <= 0.6
        }
        if len(intersections) != 1:
            reject("junction dot does not identify one wire intersection")
        vertices.update(intersections)
    graph=defaultdict(set)
    for a,b in wires:
        chain=sorted(p for p in vertices if all(lo<=v<=hi for lo,v,hi in zip(a,p,b)))
        for first,second in zip(chain,chain[1:]):
            graph[first].add(second)
            graph[second].add(first)
    def word_center(word):
        return ((word['x0']+word['x1'])/2,(word['top']+word['bottom'])/2)
    nets={}
    labels_by_net = {}
    for node,pattern in [('in','IN'),('out','OUT'),('0','GND|0')]:
        labels=[w for w in words if re.fullmatch(pattern,w['text'],re.I)]
        if len(labels)!=1:
            reject("label the three nets IN, OUT and GND")
        labels_by_net[node] = labels[0]
    for word in words:
        match = re.fullmatch(r"NET_([A-Z][A-Z0-9_]*)", word["text"], re.I)
        if match:
            node = match[1].lower()
            if node in labels_by_net:
                reject("duplicate or reserved net label")
            labels_by_net[node] = word
    for node, label in labels_by_net.items():
        points=sorted((dist(word_center(label),p),p) for p in vertices)
        if points[0][0]>30 or (len(points)>1 and points[1][0]-points[0][0]<2):
            reject("ambiguous net label")
        stack=[points[0][1]]
        while stack:
            p=stack.pop()
            if p in nets:
                if nets[p]!=node: reject("conflicting net labels")
                continue
            nets[p]=node
            stack.extend(graph[p])
    parts = [("R", pins, r"(?:ohms?|Ω)?") for pins in resistors]
    parts.extend(("C", pins, r"F?") for pins in capacitors)
    if vertices != nets.keys() or any(p not in nets for _, pins, _ in parts for p in pins):
        reject("unresolved wire or terminal")
    if set(nets[p] for _, pins, _ in parts for p in pins) != set(labels_by_net):
        reject("net label has no component terminal")

    rows = []
    used_words = set()
    for kind, terminals, unit in parts:
        refs = [(dist(word_center(w), center(terminals)), index, w)
                for index, w in enumerate(words) if re.fullmatch(kind + r"\d+", w["text"], re.I)]
        refs.sort()
        if (not refs or refs[0][0] > 45 or refs[0][1] in used_words
                or (len(refs) > 1 and refs[1][0] - refs[0][0] < 3)):
            reject("missing or ambiguous component designator")
        _, ref_index, ref = refs[0]
        used_words.add(ref_index)
        values=[]
        for index, word in enumerate(words):
            raw=word['text'].replace('µ','u').replace('μ','u')
            match=re.fullmatch(r'(\d+(?:\.\d+)?)(meg|[kmunpM]?)'+unit,raw,re.I)
            if match and raw!='0' and dist(word_center(ref),word_center(word))<=40:
                values.append((dist(word_center(ref),word_center(word)), index, match))
        values.sort(key=lambda entry:entry[0])
        if not values or values[0][1] in used_words or (len(values)>1 and values[1][0]-values[0][0]<3):
            reject("missing or ambiguous component value")
        used_words.add(values[0][1])
        number,suffix=values[0][2].groups()
        suffix='meg' if suffix=='M' else suffix.lower()
        if locations is not None:
            value_word = words[values[0][1]]
            locations[ref["text"].upper()] = {
                "page": page.page_number,
                "terminals": [list(point) for point in sorted(terminals, key=nets.__getitem__)],
                "designator_bbox": [ref[key] for key in ("x0", "top", "x1", "bottom")],
                "value_bbox": [value_word[key] for key in ("x0", "top", "x1", "bottom")],
            }
        rows.append(' '.join([ref['text'].lower(),*(nets[p] for p in terminals),number+suffix]))
    return '\n'.join(rows)
