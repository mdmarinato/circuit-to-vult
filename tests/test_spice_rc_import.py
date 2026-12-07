import unittest

from circuit2vult.spice_rc_import import import_spice_rc


class SpiceRCImportTests(unittest.TestCase):
    def test_values_and_custom_output(self):
        graph = import_spice_rc(
            "Title\nVin signal 0 DC 0 AC 1\nRseries signal sense 1meg\nCshunt sense 0 2.2e1n\n.end\n",
            output="SENSE",
        )
        self.assertEqual(graph["ports"], {"input": "signal", "output": "sense", "ground": "0"})
        self.assertEqual(graph["components"][0]["value_si"], 1e6)
        self.assertAlmostEqual(graph["components"][1]["value_si"], 22e-9)

    def test_unmodeled_statements_are_rejected(self):
        for statement in (".include device.lib", "D1 out 0 diode", "R1 in out {variable}"):
            with self.subTest(statement=statement), self.assertRaisesRegex(ValueError, "Line 3:"):
                import_spice_rc(f"Title\nVin in 0 DC 0 AC 1\n{statement}\n.end\n")
