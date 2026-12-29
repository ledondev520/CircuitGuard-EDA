import unittest
from circuitguard.parsers import normalize


class Imports(unittest.TestCase):
    def test_grouped(self):
        raw = '位号,器件名,封装,立创商城编号,数量\n"R1,R2",10k,R0603,C25804,2'
        a, b = normalize({"bom_csv": raw.encode("gb18030")})["components"]
        self.assertEqual((a["lcsc"], b["ref"], b["kind"]), ("C25804", "R2", "resistor"))

    def test_join(self):
        data = {"bom_csv": "\ufeffDesignator,Comment,Footprint,LCSC Part #\nU1,STM32F103,LQFP48,C1",
                "netlist_csv": '网络,网络节点\n3V3,"U1.VDD C1.1"\nGND,C1-2',
                "cpl_csv": "Designator,Mid X,Mid Y,Layer,Rotation\nU1,100mil,-1mm,T,90\nU5,1,1,B,0"}
        b = normalize(data)
        self.assertEqual(b["components"][0]["position"]["x"], 2.54)
        self.assertEqual(b["components"][1]["pins"]["2"], "GND")
        self.assertEqual(b["orphans"], ["U5"])

    def test_enet(self):
        b = normalize({"version": "2.0.0", "components": {"gge11": {
            "props": {"Designator": "U1", "Footprint": "hash", "FootprintName": "QFN",
                      "Supplier Part": "C123", "Value": "RP2040"},
            "pinInfoMap": {"1": {"name": "VDD", "net": "A"}, "2": {"name": "VDD", "net": "B"}}}}})
        p = b["components"][0]
        self.assertEqual((p["kind"], p["footprint"], p["pins"]["VDD#2"]), ("mcu", "QFN", "B"))

    def test_pin_csv(self):
        p = normalize({"netlist_csv": "Net Name;Designator;Pin\nVBUS;J1;A4"})["components"][0]
        self.assertEqual(p["pins"], {"A4": "VBUS"})

    def test_malformed(self):
        for data in ({"bom_csv": "Designator,Qty,Value\nR1,3,1k"},
                     {"bom_csv": "位号,封装\nC1,0603\nC1,0805"},
                     {"netlist_csv": "Net,Nodes\nA,R1.1\nB,R1.1"},
                     {"components": [{"ref": "R1", "rated_v": float("nan")}]},
                     {"components": [{"ref": "C1", "pins": []}]}, {"components": []}):
            with self.subTest(data=data), self.assertRaises(ValueError):
                normalize(data)

    def test_import_kit(self):
        import json
        from pathlib import Path
        from circuitguard.rules import audit
        root = Path(__file__).resolve().parents[1] / "examples" / "import"
        data = {"bom_csv": (root/"bom.csv").read_bytes(), "cpl_csv": (root/"cpl.csv").read_bytes()}
        for fmt, payload in [("enet",json.loads((root/"power.enet").read_bytes())),
                             ("netlist_csv",(root/"nets.csv").read_bytes())]:
            original = {**data,fmt:payload}
            self.assertEqual([f["code"] for f in audit(original)["findings"]], ["USB01"])
            original["board"] = json.loads((root/"fix.json").read_bytes())
            self.assertEqual([f["code"] for f in audit(original)["findings"]], ["DFM06"])
            original["cpl_csv"] = (root/"cpl-fixed.csv").read_bytes()
            self.assertEqual(audit(original)["findings"], [])

    def test_conflicting_pin(self):
        with self.assertRaises(ValueError):
            normalize({"components":[{"ref":"U1","pins":{"Vdd":"3V3","VDD":"5V"}}]})

    def test_reject_bad_input(self):
        for p in ({"ref":"J1", "role":"soucre"}, {"ref":"U1","value":"\ud834"}):
            with self.assertRaises(ValueError):
                normalize({"components":[p]})

    def test_bridge_board_cpl_marker(self):
        board = normalize({"board": {"title": "bridge", "has_cpl": True, "components": [
            {"ref": "R1", "value": "10k", "footprint": "R0603", "lcsc": "C25804",
             "position": {"x": 1, "y": 2, "side": "Bottom", "rotation": 90}}
        ]}})
        self.assertTrue(board["has_cpl"])
        self.assertTrue(board["components"][0]["in_cpl"])

    def test_buck_parameter_bounds(self):
        with self.assertRaises(ValueError):
            normalize({"components": [{"ref": "U1", "value": "TPS5430", "kind": "buck", "eta": 0}]})
