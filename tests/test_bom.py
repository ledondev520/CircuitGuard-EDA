import unittest
from circuitguard.bom_optimizer import csv_bom, optimize, units
from circuitguard.parsers import normalize

DATA = """Designator,Comment,Footprint,LCSC Part #
"R1,R2",10kΩ,R0603,C98220
R3,10K,0603,C25804
C1,0.1uF,C0603,C77055
R4,4K7,0603,C99782"""


class Pricing(unittest.TestCase):
    def setUp(self):
        self.b = normalize({"bom_csv": DATA, "fee": 19.99})

    def test_per_distinct_sku(self):
        r = optimize(self.b)
        self.assertEqual((r["before"], r["after"], r["saved"], r["reduction_pct"]), (4, 3, 59.97, 25))
        self.assertEqual(r["merge"], [["R1", "R2", "R3"]])

    def test_lock_or_mismatch(self):
        for change in ({"locked": True}, {"library": "基础库"}, {"value": "10M"},
                       {"footprint": "0402"}, {"rated_v": 100}):
            b = normalize({"bom_csv": DATA})
            b["components"][1].update(change)
            self.assertEqual(optimize(b)["saved"], 40)

    def test_no_blind_substitution(self):
        b = normalize({"bom_csv": DATA.replace("C98220", "C999999999")})
        self.assertEqual(optimize(b)["saved"], 40)
        self.assertIn("C999999999", csv_bom(b, optimize(b)))

    def test_export_round_trip(self):
        self.b["components"][-1]["dnp"] = True
        b = normalize({"bom_csv": csv_bom(self.b, optimize(self.b))})
        self.assertEqual(len(b["components"]), 4)
        self.assertEqual(optimize(b)["saved"], 0)
        self.assertEqual(b["components"][0]["lcsc"], "C25804")

    def test_formula(self):
        self.b["components"][2]["footprint"] = "=1+1"
        self.assertIn("'=1+1", csv_bom(self.b, optimize(self.b)))

    def test_units(self):
        self.assertEqual([units(s) for s in ("0R", "2R2", "5k1", "4.7KΩ", "1M", "100nF", "0.1µF")],
                         [0, 2.2, 5100, 4700, 1e6, 1e-7, 1e-7])
