"""Generate a Vult sample function from a fixed passive RC graph."""

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from circuit2vult.kicad_rc_import import import_kicad_rc
from circuit2vult.spice_rc_import import import_spice_rc
from circuit2vult.vultgen.rc_network import generate_rc_network
from circuit2vult.vultgen.sallen_key import generate_sallen_key


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("graph", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--sample-rate", type=float, default=48_000)
    parser.add_argument("--coverage", type=Path, help="Write per-component solver operations as JSON")
    formats = parser.add_mutually_exclusive_group()
    formats.add_argument("--sallen-key", action="store_true", help="Read ideal Sallen–Key component values from JSON")
    formats.add_argument("--kicad-xml", action="store_true", help="Read a KiCad XML RC netlist")
    formats.add_argument("--spice", action="store_true", help="Read a fixed-RC SPICE deck instead of JSON")
    parser.add_argument("--input-node", default="IN", help="Input net for KiCad XML")
    parser.add_argument("--ground-node", default="GND", help="Ground net for KiCad XML")
    parser.add_argument("--output-node", help="Output net for SPICE or KiCad XML")
    parser.add_argument("--pot-position", action="append", default=[], metavar="REF=POSITION",
                        help="Specify a KiCad potentiometer wiper position, from 0 to 1")
    args = parser.parse_args()
    if args.coverage and args.coverage.resolve() in (args.graph.resolve(), args.out.resolve()):
        parser.error("--coverage requires a separate output path")
    if args.pot_position and not args.kicad_xml:
        parser.error("--pot-position requires --kicad-xml")
    if args.sallen_key and args.coverage:
        parser.error("--coverage is available for RC graphs")
    try:
        contents = args.graph.read_text(encoding="utf-8")
        if args.sallen_key:
            source = generate_sallen_key(**json.loads(contents), sample_rate=args.sample_rate)
            args.out.write_text(source, encoding="utf-8")
            return
        if args.kicad_xml:
            positions = {}
            for setting in args.pot_position:
                ref, value = setting.split("=", 1)
                if ref in positions:
                    raise ValueError(f"Duplicate potentiometer position for {ref}")
                positions[ref] = float(value)
            graph = import_kicad_rc(contents, args.input_node, args.output_node or "OUT", args.ground_node, positions)
        elif args.spice:
            graph = import_spice_rc(contents, args.output_node or "out")
        else:
            graph = json.loads(contents)
        coverage = {}
        source = generate_rc_network(graph, args.sample_rate, coverage=coverage)
        args.out.write_text(source, encoding="utf-8")
        if args.coverage:
            args.coverage.write_text(json.dumps(coverage, indent=2) + "\n", encoding="utf-8")
    except (OSError, KeyError, TypeError, ValueError) as exc:
        parser.exit(1, f"Cannot generate RC network: {exc}\n")


if __name__ == "__main__":
    main()
