"""Generate fixed-coefficient Vult from a passive RC network."""

from collections import defaultdict
from hashlib import sha256
import math
import re

import numpy as np

from ..nets import UnionFind
from .linear import LinearCircuitToVult


def generate_rc_network(graph, sample_rate=48_000, *, coverage=None):
    """Compile an R/C graph driven by an ideal voltage at the input port."""
    if not math.isfinite(sample_rate) or sample_rate <= 0:
        raise ValueError("Sample rate must be finite and positive")
    if graph["schema_version"] != 1 or graph["ports"]["ground"] != "0":
        raise ValueError("Expected an RC graph v1 with ground node 0")

    network = LinearCircuitToVult(sample_rate)
    builders = {"r": network.add_resistor, "c": network.add_capacitor}
    references = set()
    operations = defaultdict(list)
    stamps, aliases, original_nodes = [], UnionFind(), set()
    for part in graph["components"]:
        ref, kind, value = part["designator"], part["kind"], part["value_si"]
        if kind == "pot":
            position = part["position"]
            terminals = part["terminals"]
            if (not re.fullmatch(r"(?:VR|RV)[0-9]+", ref) or ref in references
                    or not math.isfinite(value) or value <= 0
                    or not math.isfinite(position) or not 0 <= position <= 1
                    or len(terminals) != 3 or len(set(terminals)) != 3):
                raise ValueError(f"Invalid three-terminal potentiometer: {ref}")
            low, wiper, high = terminals
            lower, upper = value * position, value * (1 - position)
            original_nodes.update(terminals)
            for suffix, a, b, resistance in (
                ("_low", low, wiper, lower), ("_high", wiper, high, upper),
            ):
                if resistance == 0 and position in (0, 1):
                    aliases.union(a, b)
                    operations[ref].append({"operation": "merge_nets", "terminals": [a, b]})
                elif resistance <= 0 or not math.isfinite(1 / resistance):
                    raise ValueError(f"Potentiometer resistance is outside the numeric range: {ref}")
                else:
                    stamps.append((ref, "r", ref + suffix, a, b, resistance))
            references.add(ref)
            continue
        a, b = part["terminals"]
        if kind not in builders or part["adjustable"]:
            raise ValueError("RC network generation requires fixed resistors and capacitors")
        if not re.fullmatch(r"[RC][A-Z0-9_]+", ref) or ref[0].lower() != kind or ref in references:
            raise ValueError(f"Invalid or duplicate component reference: {ref}")
        if a == b or not math.isfinite(value) or value <= 0:
            raise ValueError(f"Invalid terminals or value for {ref}")
        references.add(ref)
        original_nodes.update((a, b))
        stamps.append((ref, kind, ref, a, b, value))

    ports = graph["ports"]
    source_node, output_node = ports["input"], ports["output"]
    if (source_node == output_node or "0" in (source_node, output_node)
            or not {source_node, output_node} <= original_nodes):
        raise ValueError("Input and output must identify distinct connected non-ground nodes")
    ground_root = aliases.find("0")
    driven, output = aliases.find(source_node), aliases.find(output_node)
    if driven == ground_root:
        raise ValueError("Potentiometer end stop shorts the input voltage source to ground")
    for owner, kind, ref, a, b, value in stamps:
        a, b = aliases.find(a), aliases.find(b)
        terminals = ["0" if node == ground_root else node for node in (a, b)]
        if a != b:
            builders[kind](ref, *terminals, value)
        operations[owner].append({
            "operation": "stamp" if a != b else "bypassed_by_net_merge",
            "name": ref, "kind": kind, "terminals": terminals, "value_si": value,
        })

    def finish(source):
        if set(operations) != references:
            raise ValueError("Incomplete passive component accounting")
        if coverage is not None:
            coverage.update(schema_version=1, backend="passive_rc", sample_rate_hz=sample_rate,
                            source_sha256=sha256(source.encode()).hexdigest(), components=dict(operations))
        return source

    if output in (ground_root, driven):
        return finish(emit_vult(references, sample_rate, [], [], [], "0.0" if output == ground_root else "x"))
    if driven not in network.node_to_idx or output not in network.node_to_idx:
        raise ValueError("Potentiometer end stop leaves a port disconnected")

    mna = network.build_mna()
    present, past, _ = network.discretize_trapezoidal(mna)
    input_index = mna.node_map[driven] - 1
    unknowns = [i for i in range(len(mna.G)) if i != input_index]
    internal = np.ix_(unknowns, unknowns)
    try:
        # A grounded DC solution excludes floating or purely capacitive islands.
        np.linalg.cholesky(mna.G[internal])
        coefficients = np.linalg.solve(
            present[internal],
            np.column_stack((past[internal], -present[unknowns, input_index], past[unknowns, input_index])),
        )
    except np.linalg.LinAlgError as exc:
        raise ValueError("RC network has no unique grounded DC solution") from exc
    if not np.isfinite(coefficients).all():
        raise ValueError("RC discretization produced non-finite coefficients")

    states = [f"prev_v{index}" for index in unknowns]
    nodes = [f"v{index}" for index in unknowns]
    return finish(emit_vult(references, sample_rate, states, nodes, coefficients, f"v{mna.node_map[output] - 1}"))


def emit_vult(references, sample_rate, states, nodes, coefficients, output):
    lines = [f"// Passive RC network, {sample_rate:g} Hz", "// Components: " + ", ".join(sorted(references))]
    lines.append("fun filter_sample(x:real, setting:real) : real {")
    terms = [*states, "x", "prev_input"]
    if states:
        lines.extend(f"  mem {state};" for state in [*states, "prev_input"])
    for node, row in zip(nodes, coefficients, strict=True):
        expression = " + ".join(f"({value:.17e}) * {term}" for value, term in zip(row, terms, strict=True))
        lines.append(f"  val {node} = {expression};")
    lines.extend(f"  {state} = {node};" for state, node in zip(states, nodes, strict=True))
    if states:
        lines.append("  prev_input = x;")
    lines.extend([f"  return {output};", "}"])
    lines.extend([
        "fun process(x:real) : real { return filter_sample(x, 1.0); }",
        "fun noteOn(note:int, velocity:int, channel:int) {}",
        "fun noteOff(note:int, channel:int) {}",
        "fun controlChange(control:int, value:int, channel:int) {}",
    ])
    return "\n".join(lines) + "\n"
