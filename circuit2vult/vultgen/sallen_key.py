"""Compile an ideal unity-gain Sallen–Key low-pass prototype."""

import math

from .rc_network import emit_vult


def generate_sallen_key(r1, r2, feedback_capacitance, shunt_capacitance, sample_rate=48_000):
    """Use resistors in series, C1 from their junction to output, and C2 to ground."""
    values = (r1, r2, feedback_capacitance, shunt_capacitance, sample_rate)
    if any(not math.isfinite(value) or value <= 0 for value in values):
        raise ValueError("Sallen–Key values and sample rate must be finite and positive")

    # H(s) = 1 / (1 + (R1+R2)*C2*s + R1*R2*C1*C2*s²).
    # State variables are output and its derivative scaled by one sample interval.
    # At s = 2*fs*(1-z^-1)/(1+z^-1), this is the trapezoidal update.
    linear = (r1 + r2) * shunt_capacitance * sample_rate
    quadratic = r1 * r2 * feedback_capacitance * shunt_capacitance * sample_rate * sample_rate
    denominator = 1 + 2 * linear + 4 * quadratic
    if not math.isfinite(denominator) or quadratic <= 0:
        raise ValueError("Sallen–Key coefficients are outside the numeric range")
    coefficients = [
        [(2 * linear + 4 * quadratic - 1) / denominator, 4 * quadratic / denominator,
         1 / denominator, 1 / denominator],
        [-4 / denominator, (4 * quadratic - 2 * linear - 1) / denominator,
         2 / denominator, 2 / denominator],
    ]
    source = emit_vult(
        {"R1", "R2", "C1", "C2", "E1"}, sample_rate,
        ["prev_output", "prev_slope"], ["output", "slope"], coefficients, "output",
    )
    return source.replace("// Passive RC network", "// Ideal unity-gain Sallen-Key low-pass", 1)
