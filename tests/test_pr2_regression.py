import csv
import io
import json
import math
import tempfile
import unittest
from pathlib import Path

from circuitguard.examples import FILES, example
from circuitguard.reports import report
from circuitguard.rules import audit
from jlc_eext.validate_bundle import build_archive, validate_archive, validate_root


ROOT = Path(__file__).resolve().parents[1]


def split_exports(board):
    enet = {"version": "2.0.0", "components": {}}
    bom, cpl = io.StringIO(), io.StringIO()
    material, placement = csv.writer(bom), csv.writer(cpl)
    material.writerow(["Designator", "Comment", "Footprint", "LCSC Part #", "Quantity", "Kind", "Library"])
    placement.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    overlay = {k: v for k, v in board.items() if k != "components"}
    overlay["components"] = []
    for i, p in enumerate(board["components"]):
        material.writerow([p["ref"], p["value"], p["footprint"], p["lcsc"], 1, p.get("kind", ""), p.get("library", "")])
        pos = p["position"]
        placement.writerow([p["ref"], pos["x"], pos["y"], pos.get("side", "Top"), pos.get("rotation", 0)])
        enet["components"][f"pr2_{i}"] = {
            "props": {"Designator": p["ref"], "Value": p["value"], "FootprintName": p["footprint"],
                      "Supplier Part": p["lcsc"], "Kind": p.get("kind", "")},
            "pinInfoMap": {str(n): {"name": name, "net": net}
                           for n, (name, net) in enumerate(p["pins"].items(), 1)},
        }
        overlay["components"].append({k: v for k, v in p.items()
                                      if k not in ("pins", "value", "position", "footprint", "lcsc")})
    return {"enet": enet, "bom_csv": bom.getvalue(), "cpl_csv": cpl.getvalue(), "board": overlay}


class PR2Regression(unittest.TestCase):
    def test_nine_cases_are_registered(self):
        self.assertEqual(len(FILES), 9)
        self.assertTrue({"08-rs485-modbus", "09-esp32s3-usb-pd"} <= set(FILES))

    def test_rs485_asset_set_is_complete(self):
        folder = ROOT / "examples" / "08-rs485-modbus"
        for name in ("board.enet", "board.json", "bom.csv", "cpl.csv", "fault_check.json", "expected_review.md"):
            self.assertTrue((folder / name).is_file(), name)

    def test_esp32_asset_set_is_complete(self):
        folder = ROOT / "examples" / "09-esp32s3-usb-pd"
        for name in ("board.enet", "board.json", "bom.csv", "cpl.csv", "fault_check.json", "expected_review.md"):
            self.assertTrue((folder / name).is_file(), name)

    def test_all_nine_examples_survive_split_exports(self):
        for name in FILES:
            with self.subTest(name=name):
                before = audit(example(name))
                after = audit(split_exports(example(name)))
                for key in ("nets", "wired", "findings", "cost", "counts"):
                    self.assertEqual(before[key], after[key], key)

    def test_rs485_feedback_formula(self):
        values = example("08-rs485-modbus")["engineering"]["buck_feedback"]
        calculated = values["vref_v"] * (1 + values["rtop_ohm"] / values["rbot_ohm"])
        self.assertAlmostEqual(calculated, values["calculated_v"], places=4)
        self.assertLess(abs(calculated - values["target_v"]), 0.02)

    def test_rs485_buck_loss_is_below_thermal_limit(self):
        values = example("08-rs485-modbus")["engineering"]["buck_loss"]
        calculated = values["pout_w"] * (1 / values["efficiency"] - 1)
        self.assertAlmostEqual(calculated, values["calculated_w"], places=5)
        self.assertLess(calculated, values["thermal_limit_w"])

    def test_rs485_bias_power_is_below_rating(self):
        values = example("08-rs485-modbus")["engineering"]["bias_network"]
        current = 5 / (680 + 680)
        self.assertAlmostEqual(current * 1000, values["current_ma"], places=4)
        self.assertLess(current * current * 680, values["rating_w"])

    def test_rs485_termination_power_is_below_rating(self):
        values = example("08-rs485-modbus")["engineering"]["termination"]
        self.assertAlmostEqual(5 / 120 * 1000, values["current_ma"], places=3)
        self.assertAlmostEqual(25 / 120, values["power_w"], places=5)
        self.assertLess(values["power_w"], values["rating_w"])

    def test_pd_feedback_formula(self):
        values = example("09-esp32s3-usb-pd")["engineering"]["buck_feedback"]
        calculated = values["vref_v"] * (1 + values["rtop_ohm"] / values["rbot_ohm"])
        self.assertAlmostEqual(calculated, values["calculated_v"], places=3)
        self.assertLess(abs(calculated - values["target_v"]), 0.02)

    def test_pd_buck_loss_is_below_thermal_limit(self):
        values = example("09-esp32s3-usb-pd")["engineering"]["buck_loss"]
        calculated = values["pout_w"] * (1 / values["efficiency"] - 1)
        self.assertAlmostEqual(calculated, values["calculated_w"], places=5)
        self.assertLess(calculated, values["thermal_limit_w"])

    def test_pd_ldo_loss_is_below_thermal_limit(self):
        values = example("09-esp32s3-usb-pd")["engineering"]["ldo_loss"]
        calculated = (values["vin_v"] - values["vout_v"]) * values["current_a"]
        self.assertAlmostEqual(calculated, values["calculated_w"], places=5)
        self.assertLess(calculated, values["thermal_limit_w"])

    def test_pd_cc_is_handled_by_controller(self):
        result = audit(example("09-esp32s3-usb-pd"))
        self.assertFalse({"USB01", "USB02", "USB03", "USB04"} & {f["code"] for f in result["findings"]})

    def test_new_cases_have_no_missing_or_far_supply_decoupling(self):
        for name in ("08-rs485-modbus", "09-esp32s3-usb-pd"):
            codes = {f["code"] for f in audit(example(name))["findings"]}
            self.assertFalse({"PWR06", "PWR07"} & codes, name)

    def test_rf_clearance_passes_at_fifteen_millimetres(self):
        result = audit(example("09-esp32s3-usb-pd"))
        self.assertNotIn("RF01", {f["code"] for f in result["findings"]})

    def test_rf_clearance_boundary_is_reported(self):
        board = example("09-esp32s3-usb-pd")
        antenna = next(p for p in board["components"] if p["ref"] == "A1")
        antenna["keepout_mm"] = 14
        result = audit(board)
        self.assertTrue(any(f["code"] == "RF01" and f["refs"] == ["A1"] for f in result["findings"]))

    def test_html_report_has_interactive_controls_and_pitfall_table(self):
        html = report(audit(example("09-esp32s3-usb-pd")), "html")
        self.assertIn("一键高亮清单", html)
        self.assertIn("copy-refs", html)
        self.assertIn("立创 SMT 换料避坑对照表", html)
        self.assertIn("connect-src 'none'", html)
        self.assertNotIn("<script src=", html)

    def test_html_report_escapes_imported_values(self):
        board = example("08-rs485-modbus")
        board["title"] = '<img src=x onerror=alert(1)>'
        html = report(audit(board), "html")
        self.assertNotIn("<img src=x", html)
        self.assertIn("&lt;img", html)

    def test_bundle_validator_checks_source(self):
        info = validate_root(ROOT / "jlc_eext")
        self.assertEqual(info["entry"], "./bridge.js")
        self.assertFalse(info["desktop_import_tested"])

    def test_bundle_validator_builds_and_reopens_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "circuitguard-eda-pr2.eext"
            built = build_archive(ROOT / "jlc_eext", archive)
            checked = validate_archive(archive)
            self.assertEqual(built["archive_members"], checked["members"])
            self.assertEqual(checked["members"], ["README.md", "bridge.d.ts", "bridge.js", "extension.json", "package.json"])

    def test_fault_check_matches_static_audit(self):
        for name in ("08-rs485-modbus", "09-esp32s3-usb-pd"):
            folder = ROOT / "examples" / name
            data = json.loads((folder / "fault_check.json").read_text())
            result = audit(example(name))
            actual = [(f["code"], f["refs"], f["evidence"]) for f in result["findings"]]
            recorded = [(f["id"], f["refs"], f["reason"]) for f in data["checks"]]
            self.assertEqual(recorded, actual, name)
            self.assertEqual(data["counts"], result["counts"])

    def test_engineering_numbers_are_finite(self):
        for name in ("08-rs485-modbus", "09-esp32s3-usb-pd"):
            text = json.dumps(example(name)["engineering"])
            self.assertNotIn("NaN", text)
            self.assertNotIn("Infinity", text)
