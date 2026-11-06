# Part of the APK.audio project — http://APK.audio — made by Anthony Kuzub
# MIT Licence. Free, for everyone, for ever. Full text in LICENSE at the root.
"""
ROAD-3598 answer 2: the deck's DXF is still the drawing (and still carries the deck on
APK_SPICE), its .ifc is offered beside it (convert.py x.cir x.ifc), and the DXF carries
every object of that model on the hidden APK_IFC layer (apk-ifc-dxf/1). The two
contracts twins under vendor/apkaudio_contracts are byte copies, held here when the
APK.audio checkout is around them. ezdxf and IfcOpenShell are used when importable.
"""
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from convert import main as convert_main                         # noqa: E402
from dxf_io import deck_to_dxf, dxf_to_deck                      # noqa: E402
from ifc_io import deck_model, deck_to_ifc                       # noqa: E402
from spice_io import read_netlist                                # noqa: E402
from vendor.apkaudio_contracts import ifc_dxf                    # noqa: E402

SAMPLE = HERE / "fixtures" / "sample_plant.cir"


def _contracts():
    for d in HERE.parents:
        p = d / "contracts" / "python" / "apkaudio_contracts"
        if (p / "ifc_dxf.py").exists():
            return p
    return None


class TestVendoredTwins(unittest.TestCase):
    @unittest.skipIf(_contracts() is None, "no APK.audio checkout around this repo")
    def test_byte_copies_of_contracts(self):
        for name in ("ifc_dxf.py", "ifc_guid.py"):
            mine = (HERE / "vendor" / "apkaudio_contracts" / name).read_bytes()
            theirs = (_contracts() / name).read_bytes()
            self.assertEqual(mine, theirs, f"fix: cp {_contracts() / name} {HERE / 'vendor/apkaudio_contracts' / name}")


class TestDeckIfc(unittest.TestCase):
    def setUp(self):
        self.deck = read_netlist(str(SAMPLE))

    def test_model_is_deterministic_and_names_every_card(self):
        a = deck_to_ifc(self.deck)
        self.assertEqual(a, deck_to_ifc(read_netlist(str(SAMPLE))))
        self.assertIn("FILE_SCHEMA(('IFC4X3_ADD2'));", a)
        self.assertEqual(a.count("=IFCELECTRICAPPLIANCE("), len(self.deck.cards))
        self.assertEqual(a.count("=IFCDISTRIBUTIONCIRCUIT("), len(self.deck.nets()))
        self.assertIn("'APK_SpiceCard'", a)

    def test_dxf_carries_the_model_and_still_the_deck(self):
        plain = deck_to_dxf(self.deck)
        dxf = deck_to_dxf(self.deck, with_ifc=True)
        self.assertNotIn("APK_IFC", plain)
        text, blobs = deck_model(self.deck)
        back = ifc_dxf.read_ifc_dxf(dxf)
        self.assertEqual([b["guid"] for b in back], [b["guid"] for b in blobs])
        for b in back:
            self.assertIn(b["step"], text)
        r1 = next(b for b in back if b["ifc"] == "IFCELECTRICAPPLIANCE")
        self.assertIn("APK_SpiceCard", r1["psets"])
        # the APK_SPICE manifest still reads back the same deck
        self.assertEqual(dxf_to_deck(dxf).to_spice(), dxf_to_deck(plain).to_spice())

    def test_convert_writes_ifc_and_a_dxf_with_its_model(self):
        with tempfile.TemporaryDirectory() as d:
            ifc, dxf = os.path.join(d, "plant.ifc"), os.path.join(d, "plant.dxf")
            self.assertEqual(convert_main([str(SAMPLE), ifc]), 0)
            self.assertEqual(convert_main([str(SAMPLE), dxf]), 0)
            self.assertTrue(Path(ifc).read_text().startswith("ISO-10303-21;"))
            self.assertTrue(ifc_dxf.read_ifc_dxf(Path(dxf).read_text()))

    def test_ifcopenshell_validates_the_model(self):
        try:
            import ifcopenshell
            import ifcopenshell.validate as V
        except ImportError:
            self.skipTest("ifcopenshell not installed")
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "plant.ifc")
            Path(p).write_text(deck_to_ifc(self.deck))
            f = ifcopenshell.open(p)
            log = V.json_logger()
            V.validate(f, log, express_rules=True)
            self.assertEqual(log.statements, [])
            self.assertEqual(len(f.by_type("IfcElectricAppliance")), len(self.deck.cards))

    def test_ezdxf_opens_the_drawing_with_the_layer_hidden(self):
        try:
            from ezdxf import recover
        except ImportError:
            self.skipTest("ezdxf not installed")
        dxf = deck_to_dxf(self.deck, with_ifc=True)
        doc, auditor = recover.read(io.BytesIO(dxf.encode("utf-8")))
        self.assertFalse(auditor.has_errors, [e.message for e in auditor.errors])
        layer = doc.layers.get("APK_IFC")
        self.assertTrue(layer.is_frozen() and layer.is_off())
        s = io.StringIO()
        doc.write(s)
        self.assertEqual(len(ifc_dxf.read_ifc_dxf(s.getvalue())), len(deck_model(self.deck)[1]))


if __name__ == "__main__":
    unittest.main()
