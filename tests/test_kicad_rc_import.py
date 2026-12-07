from pathlib import Path
import unittest

from circuit2vult.kicad_rc_import import component_value, import_kicad_rc
from circuit2vult.vultgen.rc_network import generate_rc_network


class KiCadImportTests(unittest.TestCase):
    deck = (Path(__file__).parent / "corpus/rc/loaded_cascade.xml").read_text()

    def test_engineering_suffixes(self):
        self.assertEqual(component_value("4k7", "r"), 4700)
        self.assertEqual(component_value("1M", "r"), 1e6)
        self.assertEqual(component_value("1m", "r"), 0.001)
        self.assertAlmostEqual(component_value("4n7", "c"), 4.7e-9, places=15)

    def test_missing_pin(self):
        with self.assertRaisesRegex(ValueError, "Missing terminal assignment for R1"):
            import_kicad_rc(self.deck.replace('<node ref="R1" pin="1" pintype="passive"/>', ''))

    def test_duplicate_pin(self):
        with self.assertRaisesRegex(ValueError, "multiply assigned"):
            import_kicad_rc(self.deck.replace('ref="R1" pin="1"', 'ref="R1" pin="2"'))

    def test_wiper_pin_order(self):
        deck = """<export><components><comp ref="RV1"><value>10k</value>
        <libsource lib="Device" part="R_Potentiometer"/></comp></components><nets>
        <net name="OUT"><node ref="RV1" pin="2"/></net><net name="IN"><node ref="RV1" pin="3"/></net>
        <net name="GND"><node ref="RV1" pin="1"/></net></nets></export>"""
        with self.assertRaisesRegex(ValueError, "position.*RV1"):
            import_kicad_rc(deck)
        graph = import_kicad_rc(deck, positions={"RV1": 0.75})
        self.assertEqual(graph["components"][0]["terminals"], ["0", "out", "in"])
        self.assertIn("RV1", generate_rc_network(graph))
