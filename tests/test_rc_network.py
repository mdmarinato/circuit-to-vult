import json
import unittest

from circuit2vult.vultgen.rc_network import generate_rc_network
from converter import ROOT


class PotentiometerTests(unittest.TestCase):
    def setUp(self):
        self.graph = json.loads((ROOT / "tests/corpus/rc/potentiometer.json").read_text())
        self.pot = self.graph["components"][0]

    def test_wiper_position_changes_generated_coefficients(self):
        first = generate_rc_network(self.graph)
        self.pot["position"] = 0.75
        self.assertNotEqual(first, generate_rc_network(self.graph))

    def test_invalid_positions_are_rejected(self):
        for position in (-0.5, 1.5, float("nan")):
            with self.subTest(position=position), self.assertRaisesRegex(ValueError, "potentiometer"):
                self.pot["position"] = position
                generate_rc_network(self.graph)

    def test_repeated_terminal_is_rejected(self):
        self.pot["terminals"] = ["0", "0", "in"]
        with self.assertRaisesRegex(ValueError, "potentiometer"):
            generate_rc_network(self.graph)

    def test_end_stop_cannot_short_the_ideal_voltage_source(self):
        self.pot["terminals"] = ["0", "in", "out"]
        self.pot["position"] = 0
        with self.assertRaisesRegex(ValueError, "shorts the input"):
            generate_rc_network(self.graph)

    def test_coverage_accounts_for_pot_and_bypassed_load_at_ground_stop(self):
        self.pot["position"] = 0
        coverage = {}
        generate_rc_network(self.graph, coverage=coverage)
        parts = coverage["components"]
        self.assertEqual(set(parts), {"VR1", "R1", "C1"})
        self.assertEqual([op["operation"] for op in parts["VR1"]], ["merge_nets", "stamp"])
        self.assertEqual(parts["R1"][0]["operation"], "bypassed_by_net_merge")
        self.assertEqual(parts["C1"][0]["operation"], "bypassed_by_net_merge")

    def test_ladder_coverage_matches_every_component_once(self):
        graph = json.loads((ROOT / "tests/corpus/rc/loaded_cascade.json").read_text())
        coverage = {}
        generate_rc_network(graph, coverage=coverage)
        expected = {part["designator"] for part in graph["components"]}
        self.assertEqual(set(coverage["components"]), expected)
        for ref, operations in coverage["components"].items():
            self.assertEqual([(op["name"], op["operation"]) for op in operations], [(ref, "stamp")])
