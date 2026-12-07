"""Recognize a unity-gain Sallen–Key low-pass from explicit netlist connectivity."""

import re

from rc_netlist import read_components


FOLLOWER = re.compile(r"o[0-9]+", re.I)


def analyze_sallen_key(section):
    passive_rows = []
    followers = []
    for line in section.splitlines():
        fields = line.lower().split()
        if not fields or fields[0].startswith("*"):
            continue
        if FOLLOWER.fullmatch(fields[0]):
            followers.append(fields)
        else:
            passive_rows.append(line)

    if len(followers) != 1 or len(followers[0]) != 4:
        raise ValueError("Expected one ideal follower row: O1 out out sense.")
    name, output, negative, sense = followers[0]
    if output != "out" or negative != output or sense in {"in", "out", "0"}:
        raise ValueError("Expected an ideal unity-gain follower from sense to out.")

    parts = list(read_components("\n".join(passive_rows)))
    resistors = [part for part in parts if part.kind == "r"]
    capacitors = [part for part in parts if part.kind == "c"]
    if (len(resistors) != 2 or len(capacitors) != 2
            or len({part.designator for part in parts}) != 4
            or any(part.adjustable for part in parts)):
        raise ValueError("Expected two fixed resistors and two capacitors.")

    first = next((part for part in resistors if "in" in part.terminals), None)
    if first is None:
        raise ValueError("Expected an input resistor.")
    junction = next((net for net in first.terminals if net != "in"), None)
    if junction is None or junction in {"out", "0", sense}:
        raise ValueError("Expected a distinct junction between the input and sense resistors.")
    second = next(part for part in resistors if part is not first)
    if set(second.terminals) != {junction, sense}:
        raise ValueError("Expected a second resistor from the junction to the follower input.")

    by_net = {frozenset(part.terminals): part for part in capacitors}
    feedback = by_net.get(frozenset({junction, output}))
    shunt = by_net.get(frozenset({sense, "0"}))
    if feedback is None or shunt is None:
        raise ValueError("Expected feedback capacitance to out and shunt capacitance to ground.")
    return {
        "r1": first, "r2": second, "feedback_capacitance": feedback,
        "shunt_capacitance": shunt,
    }, {"designator": name.upper(), "terminals": {"out": output, "negative": negative, "positive": sense}}
