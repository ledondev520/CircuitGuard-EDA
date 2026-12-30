import csv
import io
import json
import unittest
from copy import deepcopy
from pathlib import Path

from circuitguard.electrical import junction_temp_c, rc_rise_time_ns, rs485_bias, uart_rise_time_ns
from circuitguard.examples import example
from circuitguard.parsers import normalize
from circuitguard.rules import audit


ROOT = Path(__file__).resolve().parents[1]
NEW_CODES = {"USB05", "USB06", "DIFF01", "DIFF02", "ESD01", "ESD02", "ESD03",
             "BUS04", "BUS05", "BUS06", "THERM01"}
CASES = ("10-usbc-ethernet", "11-rs485-industrial", "12-ethernet-thermal")


def part(board, ref):
    return next(item for item in board["components"] if item["ref"] == ref)


def split_exports(board):
    enet = {"version": "2.0.0", "components": {}}
    bom, cpl = io.StringIO(), io.StringIO()
    material, placement = csv.writer(bom, lineterminator="\n"), csv.writer(cpl, lineterminator="\n")
    material.writerow(["Designator", "Comment", "Footprint", "LCSC Part #", "Quantity", "Kind", "Library"])
    placement.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    overlay = {k: v for k, v in board.items() if k != "components"}
    overlay["components"] = []
    for i, p in enumerate(board["components"]):
        material.writerow([p["ref"], p["value"], p["footprint"], p["lcsc"], 1, p.get("kind", ""), p.get("library", "")])
        placement.writerow([p["ref"], p["position"]["x"], p["position"]["y"], "Top", 0])
        enet["components"][f"pr3_{i}"] = {
            "props": {"Designator": p["ref"], "Value": p["value"], "FootprintName": p["footprint"],
                      "Supplier Part": p["lcsc"], "Kind": p.get("kind", "")},
            "pinInfoMap": {str(n): {"name": name, "net": net}
                           for n, (name, net) in enumerate(p["pins"].items(), 1)},
        }
        overlay["components"].append({k: v for k, v in p.items()
                                      if k not in ("pins", "value", "position", "footprint", "lcsc")})
    return {"enet": enet, "bom_csv": bom.getvalue(), "cpl_csv": cpl.getvalue(), "board": overlay}


class PR3Electrical(unittest.TestCase):
    def test_formula_helpers_are_reproducible(self):
        self.assertAlmostEqual(rc_rise_time_ns(4700, 100), 398.231, places=3)
        self.assertAlmostEqual(uart_rise_time_ns(2000, 50), 220.0, places=6)
        bias = rs485_bias(5, 680, 120, 680)
        self.assertAlmostEqual(bias["current_ma"], 3.378378, places=5)
        self.assertAlmostEqual(bias["idle_diff_v"], 0.405405, places=5)
        self.assertAlmostEqual(junction_temp_c(55, 0.54545454545, 35), 74.090909, places=5)

    def test_positive_cases_have_no_new_rule_findings(self):
        for name in CASES:
            with self.subTest(name=name):
                result = audit(example(name))
                self.assertFalse(NEW_CODES & {finding["code"] for finding in result["findings"]})
                self.assertGreaterEqual(result["wired"], len(example(name)["components"]))

    def test_split_exports_preserve_pr3_contracts(self):
        for name in CASES:
            with self.subTest(name=name):
                before, after = audit(example(name)), audit(split_exports(example(name)))
                for key in ("nets", "wired", "findings", "cost", "counts"):
                    self.assertEqual(before[key], after[key], key)

    def test_usb_vbus_tvs_window_and_esd_clamp(self):
        board = deepcopy(example("10-usbc-ethernet"))
        part(board, "D2")["vrwm_v"] = 4.0
        finding = next(f for f in audit(board)["findings"] if f["code"] == "USB06")
        self.assertEqual(finding["refs"], ["D2"])
        self.assertIn("V_RWM", finding["evidence"])
        self.assertEqual(finding["calculation"]["formula"], "V_RWM ≥ VBUS_normal；V_C ≤ downstream_abs_max")
        board = deepcopy(example("10-usbc-ethernet"))
        part(board, "D1")["vc_v"] = 13.0
        finding = next(f for f in audit(board)["findings"] if f["code"] == "ESD02")
        self.assertEqual(finding["refs"], ["D1", "J1"])

    def test_usb_diff_pair_and_return_path_faults_are_located(self):
        board = deepcopy(example("10-usbc-ethernet"))
        board["differential_pairs"][0]["measured_ohm"] = 120
        finding = next(f for f in audit(board)["findings"] if f["code"] == "DIFF01")
        self.assertIn("U1", finding["refs"])
        self.assertIn("90", finding["evidence"])
        board = deepcopy(example("10-usbc-ethernet"))
        board["differential_pairs"][0]["return_distance_mm"] = 3
        finding = next(f for f in audit(board)["findings"] if f["code"] == "DIFF02")
        self.assertIn("回流", finding["fix"])

    def test_rs485_bias_and_uart_rc_faults_have_calculation(self):
        board = deepcopy(example("11-rs485-industrial"))
        part(board, "R1")["value"] = "4.7k"
        finding = next(f for f in audit(board)["findings"] if f["code"] == "BUS05")
        self.assertEqual(set(finding["refs"]), {"R1", "R2", "R3"})
        self.assertAlmostEqual(finding["calculation"]["idle_diff_v"], 0.1090909, places=5)
        board = deepcopy(example("11-rs485-industrial"))
        part(board, "R4")["value"] = "2k"
        finding = next(f for f in audit(board)["findings"] if f["code"] == "BUS06")
        self.assertEqual(finding["refs"], ["R4"])
        self.assertAlmostEqual(finding["calculation"]["rise_time_ns"], 220.0)

    def test_thermal_and_ethernet_esd_faults_are_located(self):
        board = deepcopy(example("12-ethernet-thermal"))
        part(board, "U1")["r_theta_ja_c_w"] = 150
        finding = next(f for f in audit(board)["findings"] if f["code"] == "THERM01")
        self.assertEqual(finding["refs"], ["U1"])
        self.assertGreater(finding["calculation"]["tj_c"], finding["calculation"]["tj_max_c"])
        self.assertIn("Tj", finding["evidence"])
        board = deepcopy(example("12-ethernet-thermal"))
        board["esd_contracts"][0]["distance_mm"] = 12
        finding = next(f for f in audit(board)["findings"] if f["code"] == "ESD03")
        self.assertEqual(finding["refs"], ["D2", "J2"])

    def test_fixture_assets_and_fault_receipts(self):
        for name in CASES:
            folder = ROOT / "examples" / name
            for file_name in ("board.json", "board.enet", "netlist.enet", "bom.csv", "cpl.csv",
                              "expected_review.md", "fault_check.json"):
                self.assertTrue((folder / file_name).is_file(), (name, file_name))
            data = json.loads((folder / "fault_check.json").read_text(encoding="utf-8"))
            self.assertEqual(data["positive"]["expected_new_rules"], [])
            self.assertGreaterEqual(len(data["negative"]), 3)
            for item in data["negative"]:
                self.assertTrue(item["findings"], item["mutation"])
                self.assertTrue(all(f["refs"] and f["repair"] for f in item["findings"]))

    def test_rs485_power_and_invalid_resistance_are_structured(self):
        calc = rs485_bias(5, 10, 120, 470)
        self.assertTrue(calc["valid"])
        self.assertAlmostEqual(calc["low_bias_power_w"], calc["current_a"] ** 2 * 470)
        board = deepcopy(example("11-rs485-industrial"))
        part(board, "R1")["value"] = "10R"
        part(board, "R2")["value"] = "470R"
        board["bus_contracts"][0]["rating_w"] = 0.02
        finding = next(f for f in audit(board)["findings"] if f["code"] == "BUS05")
        self.assertIn("P_low", finding["evidence"])
        self.assertFalse(rs485_bias(5, 0, 120, 470)["valid"])
        self.assertFalse(rs485_bias(5, 0, 0, 0)["valid"])
        board["bus_contracts"][0].update({"bias_high_ohm": 0, "bias_low_ohm": 470, "termination_ohm": 120})
        board["bus_contracts"][0].pop("bias_high_ref", None)
        board["bus_contracts"][0].pop("bias_low_ref", None)
        board["bus_contracts"][0].pop("termination_ref", None)
        self.assertTrue(any(f["code"] == "BUS05" for f in audit(board)["findings"]))

    def test_esd_coverage_ground_and_usb_tvs_connection(self):
        board = deepcopy(example("10-usbc-ethernet"))
        board["esd_contracts"][0]["protected_nets"] = ["USB_DP_CONN", "USB_DM_CONN"]
        part(board, "D1")["pins"].pop("IO2")
        finding = next(f for f in audit(board)["findings"] if f["code"] == "ESD01")
        self.assertIn("USB_DM_CONN", finding["evidence"])
        board = deepcopy(example("10-usbc-ethernet"))
        part(board, "D1")["pins"]["GND"] = "FLOATING"
        self.assertTrue(any(f["code"] == "ESD01" for f in audit(board)["findings"]))
        board = deepcopy(example("10-usbc-ethernet"))
        part(board, "D2")["pins"]["A"] = "FLOATING"
        self.assertTrue(any(f["code"] == "USB05" for f in audit(board)["findings"]))

    def test_missing_contract_data_and_cpl_distance(self):
        board = deepcopy(example("10-usbc-ethernet"))
        board["differential_pairs"][0].pop("return_distance_mm")
        self.assertTrue(any(f["code"] == "DIFF02" for f in audit(board)["findings"]))
        board = deepcopy(example("12-ethernet-thermal"))
        part(board, "U1").pop("current_a")
        self.assertTrue(any(f["code"] == "THERM01" and "current_a" in f["evidence"]
                            for f in audit(board)["findings"]))
        board["esd_contracts"][0]["distance_mm"] = 4.0
        part(board, "D2")["position"] = {"x": 50, "y": 50}
        finding = next(f for f in audit(board)["findings"] if f["code"] == "ESD03")
        self.assertIn("CPL 实距", finding["evidence"])

    def test_bus04_rejects_zero_or_unparseable_pull_resistors(self):
        board = deepcopy(example("03-rp2040"))
        board["bus_contracts"] = [{"kind": "i2c", "net": "SDA", "pullup_ohm": 4700,
                                   "cap_pf": 100, "max_rise_time_ns": 500}]
        board["components"].append({"ref": "R_BAD", "value": "0R", "footprint": "R0603",
                                     "lcsc": "", "pins": {"1": "SDA", "2": "3V3"},
                                     "kind": "resistor", "position": {"x": 1, "y": 1}})
        self.assertTrue(any(f["code"] == "BUS04" for f in audit(board)["findings"]))
        board["components"][-1]["value"] = "bad"
        self.assertTrue(any(f["code"] == "BUS04" for f in audit(board)["findings"]))

    def test_recursive_contract_numbers_and_negative_ambient(self):
        base = {"components": [{"ref": "R1", "value": "1k", "footprint": "R0603",
                                 "lcsc": "C25804", "pins": {"1": "A", "2": "GND"}}]}
        with self.assertRaises(ValueError):
            normalize({"board": {**base, "engineering": {"nested": {"vcc_v": -5}}}})
        with self.assertRaises(ValueError):
            normalize({"board": {**base, "engineering": {"nested": {"distance_mm": float("nan")}}}})
        with self.assertRaises(ValueError):
            normalize({"board": {**base, "engineering": {"nested": {"r_theta_ja_c_w": -1}}}})
        self.assertEqual(normalize({"board": {**base, "engineering": {"ambient_c": -55}}})["engineering"]["ambient_c"], -55)
