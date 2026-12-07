"""Vult export for a fixed two-stage RC ladder with grounded capacitors."""

import math


def ladder_source(graph):
    """Return Vult for IN–R–stage–R–OUT, with shunt capacitors and an optional load."""
    components = graph["components"]
    if not 4 <= len(components) <= 5 or any(part["kind"] not in ("r", "c") for part in components):
        raise ValueError("Two-stage export requires fixed resistors and capacitors.")
    nodes = set(graph["nodes"])
    inner = nodes - {"in", "out", "0"}
    if len(inner) != 1 or not {"in", "out", "0"} <= nodes:
        raise ValueError("Use IN, OUT, ground and one intermediate node for a two-stage RC ladder.")
    stage, = inner
    parts = {}
    for part in components:
        key = part["kind"], frozenset(pin["node"] for pin in part["pins"])
        if key in parts:
            raise ValueError("Use one component per position in the two-stage RC ladder.")
        parts[key] = part["value"]
    keys = (
        ("r", frozenset(("in", stage))),
        ("r", frozenset((stage, "out"))),
        ("c", frozenset((stage, "0"))),
        ("c", frozenset(("out", "0"))),
    )
    load_key = ("r", frozenset(("out", "0")))
    if set(parts) - {load_key} != set(keys):
        raise ValueError("Use two series resistors, one capacitor to ground at each stage, "
                         "and an optional output load to ground.")

    r1, r2, c1, c2 = (parts[key] for key in keys)
    g1, g2 = 1 / r1, 1 / r2
    load = 1 / parts[load_key] if load_key in parts else 0
    d1, d2 = 96_000 * c1, 96_000 * c2
    left, right = d1 + g1, d2 + load
    determinant = left * right + g2 * (left + right)
    if not math.isfinite(determinant) or determinant <= 0:
        raise ValueError("The ladder component values exceed the supported numerical range.")

    # Trapezoidal nodal update: v[n] = (2 L^-1 D - I) v[n-1] + L^-1 b (x[n]+x[n-1]).
    # D contains 2*C*fs. L is D plus the conductance matrix, and b = [g1, 0].
    i11, i12, i22 = (right + g2) / determinant, g2 / determinant, (left + g2) / determinant
    a11, a12 = 2 * i11 * d1 - 1, 2 * i12 * d2
    a21, a22 = 2 * i12 * d1, 2 * i22 * d2 - 1
    b1, b2 = i11 * g1, i12 * g1
    if not all(map(math.isfinite, (a11, a12, a21, a22, b1, b2))):
        raise ValueError("The ladder coefficients exceed the supported numerical range.")

    return f"""// Two-stage trapezoidal RC ladder, 48000 Hz.
fun filter_sample(x:real, setting:real) : real {{
  mem prev_x;
  mem stage_v;
  mem out_v;
  val u = x + prev_x;
  val next_stage = ({a11:.16e}) * stage_v + ({a12:.16e}) * out_v + ({b1:.16e}) * u;
  val next_out = ({a21:.16e}) * stage_v + ({a22:.16e}) * out_v + ({b2:.16e}) * u;
  prev_x = x;
  stage_v = next_stage;
  out_v = next_out;
  return next_out;
}}
fun process(x:real) : real {{ return filter_sample(x, 1.0); }}
fun noteOn(note:int, velocity:int, channel:int) {{}}
fun noteOff(note:int, channel:int) {{}}
fun controlChange(control:int, value:int, channel:int) {{}}
"""
