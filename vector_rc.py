"""Read an isolated orthogonal RC drawing with IEC resistor and capacitor symbols."""
from collections import defaultdict
from itertools import combinations
from math import dist
import re


def read_vector_rc(page):
    return trace_vector_rc(page)[0]


def trace_vector_rc(page):
    def reject(reason):
        raise ValueError(f"Vector RC drawing: {reason}.")

    words = page.extract_words()
    rectangles = list(page.rects)
    for curve in page.curves:
        path = curve["path"]
        points = [op[1] for op in path if op[0] in ("m", "l")]
        corners = {(x, y) for x in (curve["x0"], curve["x1"])
                   for y in (curve["top"], curve["bottom"])}
        if (len(points) != 4 or set(points) != corners or path[-1][0] != "h"
                or any(op[0] not in ("m", "l", "h") for op in path)
                or any(a[0] != b[0] and a[1] != b[1] for a,b in zip(points, points[1:]+points[:1]))):
            reject("unsupported vector path")
        rectangles.append(curve)
    if len(rectangles) != 1 or not 4 <= len(page.lines) <= 80 or page.images:
        reject("expected one rectangular resistor, two capacitor plates and straight wires")
    lines = []
    for line in page.lines:
        a = (round(line["x0"], 2), round(line["top"], 2))
        b = (round(line["x1"], 2), round(line["bottom"], 2))
        if a == b or (a[0] != b[0] and a[1] != b[1]):
            reject("unsupported diagonal or zero-length wire")
        lines.append((a, b))
    rect = rectangles[0]
    x, y, w, h = rect["x0"], rect["top"], rect["width"], rect["height"]
    if min(w,h) <= 0 or max(w,h) < 1.5 * min(w,h):
        reject("ambiguous resistor shape")
    pins = ([(x,y+h/2),(x+w,y+h/2)] if w>h else [(x+w/2,y),(x+w/2,y+h)])
    center = lambda pair: tuple((a+b)/2 for a,b in zip(*pair))
    ends = {p for line in lines for p in line}
    def snap(point):
        nearby = [p for p in ends if dist(p,point)<=0.6]
        if len(nearby)!=1:
            reject("missing or ambiguous component terminal")
        return nearby[0]
    rp = list(map(snap,pins))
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
    if len(plates)!=1:
        reject("could not identify one wired pair of capacitor plates")
    i,j,mids=plates[0]
    cp=list(map(snap,mids))
    wires=[line for k,line in enumerate(lines) if k not in (i,j)]
    vertices={p for line in wires for p in line}
    graph=defaultdict(set)
    for a,b in wires:
        chain=sorted(p for p in vertices if all(lo<=v<=hi for lo,v,hi in zip(a,p,b)))
        for first,second in zip(chain,chain[1:]):
            graph[first].add(second)
            graph[second].add(first)
    def word_center(word):
        return ((word['x0']+word['x1'])/2,(word['top']+word['bottom'])/2)
    nets={}
    for node,pattern in [('in','IN'),('out','OUT'),('0','GND|0')]:
        labels=[w for w in words if re.fullmatch(pattern,w['text'],re.I)]
        if len(labels)!=1:
            reject("label the three nets IN, OUT and GND")
        points=sorted((dist(word_center(labels[0]),p),p) for p in vertices)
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
    if vertices!=nets.keys() or any(p not in nets for p in rp+cp):
        reject("unresolved wire or terminal")
    rows=[]
    origins = {}
    for kind,terminals,unit in [('R',rp,r'(?:ohms?|Ω)?'),('C',cp,r'F?')]:
        refs=[w for w in words if re.fullmatch(kind+r'\d+',w['text'],re.I)]
        if len(refs)!=1 or dist(word_center(refs[0]),center(terminals))>45:
            reject("missing or ambiguous component designator")
        values=[]
        for word in words:
            raw=word['text'].replace('µ','u').replace('μ','u')
            match=re.fullmatch(r'(\d+(?:\.\d+)?)(meg|[kmunpM]?)'+unit,raw,re.I)
            if match and raw!='0' and dist(word_center(refs[0]),word_center(word))<=40:
                values.append((dist(word_center(refs[0]),word_center(word)),match))
        values.sort(key=lambda entry:entry[0])
        if not values or (len(values)>1 and values[1][0]-values[0][0]<3):
            reject("missing or ambiguous component value")
        number,suffix=values[0][1].groups()
        suffix='meg' if suffix=='M' else suffix.lower()
        name = refs[0]["text"].lower()
        origins[name] = {"label": [refs[0][k] for k in ("x0", "top", "x1", "bottom")],
                         "terminals": terminals}
        rows.append(" ".join([name, *(nets[p] for p in terminals), number + suffix]))
    return "\n".join(rows), origins
