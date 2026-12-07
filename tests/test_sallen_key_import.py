import unittest

from circuit2vult.sallen_key_import import analyze_sallen_key


class SallenKeyImportTests(unittest.TestCase):
    circuit = """C8 0 sense 22n
R9 mid sense 4.7k
O3 out out sense
C2 mid out 47n
R6 mid in 3.3k"""

    def test_maps_roles_by_connectivity(self):
        roles, follower = analyze_sallen_key(self.circuit)
        self.assertEqual(roles["r1"].designator, "R6")
        self.assertEqual(roles["feedback_capacitance"].designator, "C2")
        self.assertEqual(follower["terminals"]["positive"], "sense")

    def test_rejects_wrong_feedback_and_follower_pins(self):
        for changed in (
            self.circuit.replace("C2 mid out", "C2 mid 0"),
            self.circuit.replace("O3 out out sense", "O3 out sense out"),
        ):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                analyze_sallen_key(changed)
