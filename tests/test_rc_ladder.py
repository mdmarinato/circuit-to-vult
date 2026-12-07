from pathlib import Path
from unittest import TestCase

from converter import analyze_netlist


LADDER = (Path(__file__).resolve().parents[1] / "examples/loaded_rc.cir").read_bytes()


class LadderTests(TestCase):
    def test_load_changes_vult_coefficients(self):
        loaded = analyze_netlist(LADDER)
        lighter = analyze_netlist(LADDER.replace(b"22k", b"44k"))
        self.assertEqual(loaded["kind"], "rc_ladder")
        self.assertNotEqual(loaded["source"], lighter["source"])

    def test_load_is_optional(self):
        unloaded = analyze_netlist(LADDER.replace(b"RLOAD out 0 22k\n", b""))
        self.assertEqual(unloaded["kind"], "rc_ladder")

    def test_unrelated_topology_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "one component per position"):
            analyze_netlist(LADDER.replace(b"C2 out 0", b"C2 stage 0"))
