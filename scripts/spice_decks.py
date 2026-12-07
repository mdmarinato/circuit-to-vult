"""Generate reproducible SPICE decks for the circuit2vult comparison benches."""

import argparse
from pathlib import Path
import sys


def ac_deck(netlist, title="Linear test circuit", sweep=False):
    """Wrap a workbench netlist with the unity AC stimulus used in verification."""
    lines = [title, "VIN in 0 AC 1"]
    for statement in netlist.splitlines()[1:-1]:
        name, *pins = statement.split()
        if name.upper().startswith("O"):
            output, minus, plus = pins
            statement = f"E{name} {output} 0 {plus} {minus} 1e9"
        lines.append(statement)
    if sweep:
        lines.append(".ac dec 100 20 40000")
    return "\n".join([*lines, ".end", ""])


def korg_variants(audit):
    if audit["netlist"] is None:
        raise ValueError("Only an intact audited Korg branch can be exported.")
    netlist = audit["netlist"]
    # Use the named component, so other instances of the same value stay intact.
    parts = [line.split() for line in netlist.splitlines()]
    c21, = [fields for fields in parts if fields and fields[0] == "C21"]
    nominal = c21[-1]
    doubled = "6600p"
    if nominal != "3300p":
        raise ValueError("The Korg comparison expects nominal C21 = 3300p.")
    variant = [" ".join([*fields[:-1], doubled]) if fields is c21 else " ".join(fields)
               for fields in parts]
    return {nominal: netlist, doubled: "\n".join(variant)}


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from monotron_audit import audit_monotron

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Directory for the two Korg AC decks.")
    args = parser.parse_args()
    variants = korg_variants(audit_monotron())
    args.output.mkdir(parents=True, exist_ok=True)
    for capacitance, netlist in variants.items():
        path = args.output / f"korg-c21-{capacitance}.cir"
        path.write_text(ac_deck(netlist, f"Korg audited branch C21={capacitance}", sweep=True))
        print(path)
