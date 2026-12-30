import csv
import io
import json
import math
import tempfile
import subprocess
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
    def test_all_cases_are_registered(self):
        self.assertEqual(len(FILES), 12)
        self.assertTrue({"08-rs485-modbus", "09-esp32s3-usb-pd"} <= set(FILES))

    def test_rs485_asset_set_is_complete(self):
        folder = ROOT / "examples" / "08-rs485-modbus"
        for name in ("board.enet", "board.json", "bom.csv", "cpl.csv", "fault_check.json", "expected_review.md"):
            self.assertTrue((folder / name).is_file(), name)

    def test_esp32_asset_set_is_complete(self):
        folder = ROOT / "examples" / "09-esp32s3-usb-pd"
        for name in ("board.enet", "board.json", "bom.csv", "cpl.csv", "fault_check.json", "expected_review.md"):
            self.assertTrue((folder / name).is_file(), name)

    def test_all_examples_survive_split_exports(self):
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
        current = 5 / (680 + 120 + 680)
        self.assertAlmostEqual(current * 1000, values["current_ma"], places=4)
        self.assertAlmostEqual(current * 120, values["idle_differential_v"], places=5)
        self.assertAlmostEqual(values["idle_diff_v"], values["idle_differential_v"], places=5)
        self.assertLess(current * current * 680, values["resistor_rating_w"])

    def test_rs485_termination_power_is_below_rating(self):
        values = example("08-rs485-modbus")["engineering"]["termination"]
        current = 5 / (680 + 120 + 680)
        self.assertAlmostEqual(current * 1000, values["current_ma"], places=3)
        self.assertAlmostEqual(current * 120, values["idle_differential_v"], places=5)
        self.assertAlmostEqual(values["idle_diff_v"], values["idle_differential_v"], places=5)
        self.assertAlmostEqual(current * current * 120, values["power_w"], places=5)
        self.assertGreaterEqual(values["rating_w"], 0.5)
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

    def test_external_antenna_variant_has_no_conflicting_pcb_antenna(self):
        board = example("09-esp32s3-usb-pd")
        refs = {p["ref"] for p in board["components"]}
        u4 = next(p for p in board["components"] if p["ref"] == "U4")
        self.assertEqual(u4["value"], "ESP32-S3-WROOM-1U")
        self.assertNotIn("A1", refs)
        self.assertNotIn("R7", refs)
        self.assertIn("IPEX", u4["footprint"])


    def test_rs485_reverse_polarity_diode_is_serial_and_verified(self):
        board = example("08-rs485-modbus")
        by = {p["ref"]: p for p in board["components"]}
        self.assertEqual(by["J1"]["pins"]["+"], "VIN_RAW")
        self.assertEqual(by["D2"]["pins"], {"A": "VIN_RAW", "K": "VBUS"})
        self.assertEqual(by["D2"]["value"], "SS34")
        self.assertEqual(by["D2"]["lcsc"], "C8678")
        self.assertEqual(by["D2"]["max_current_a"], 3)
        self.assertNotEqual(by["J1"]["pins"]["+"], by["D2"]["pins"]["K"])

    def test_rs485_voltage_domain_and_three_channel_isolation(self):
        board = example("08-rs485-modbus")
        by = {p["ref"]: p for p in board["components"]}
        self.assertEqual(by["U3"]["value"], "MAX485ESA")
        self.assertEqual(by["U3"]["pins"]["VCC"], "ISO_5V")
        self.assertEqual(by["U4"]["value"], "ISO7731DW")
        self.assertEqual(by["U4"]["footprint"], "SOIC-16W")
        self.assertEqual(by["U4"]["channels"], 3)
        self.assertEqual(by["U4"]["pins"]["A1"], "TXD")
        self.assertEqual(by["U4"]["pins"]["B1"], "TXD_ISO")
        self.assertEqual(by["U4"]["pins"]["A2"], "DE_RE")
        self.assertEqual(by["U4"]["pins"]["B2"], "DE_RE_ISO")
        self.assertEqual(by["U4"]["pins"]["A3"], "RXD_ISO")
        self.assertEqual(by["U4"]["pins"]["B3"], "RXD")
        text = json.dumps(board, ensure_ascii=False)
        nets = {net for part in board["components"] for net in part["pins"].values()}
        self.assertNotIn("DE_ISO", nets)
        self.assertNotIn("RE_ISO", nets)

    def test_ldo_enable_is_on_input_rail(self):
        board = example("09-esp32s3-usb-pd")
        u3 = next(p for p in board["components"] if p["ref"] == "U3")
        self.assertEqual(u3["pins"]["EN"], "SYS_5V")
        self.assertNotEqual(u3["pins"]["EN"], u3["pins"]["OUT"])
        self.assertFalse(u3["startup_deadlock"])

    def test_auto_download_cross_coupling_and_uart(self):
        board = example("09-esp32s3-usb-pd")
        by = {p["ref"]: p for p in board["components"]}
        self.assertEqual(by["Q1"]["pins"], {"B": "Q1_B", "C": "ESP_EN", "E": "RTS"})
        self.assertEqual(by["Q2"]["pins"], {"B": "Q2_B", "C": "GPIO0", "E": "DTR"})
        self.assertEqual(by["R3"]["pins"], {"1": "DTR", "2": "Q1_B"})
        self.assertEqual(by["R4"]["pins"], {"1": "RTS", "2": "Q2_B"})
        self.assertEqual(by["U5"]["pins"]["TXD"], by["U4"]["pins"]["U0RXD"])
        self.assertEqual(by["U5"]["pins"]["RXD"], by["U4"]["pins"]["U0TXD"])

    def test_usb_series_resistors_packages_and_cfg_pulldowns(self):
        board = example("09-esp32s3-usb-pd")
        by = {p["ref"]: p for p in board["components"]}
        self.assertEqual(by["R5"]["pins"], {"1": "USB_DP", "2": "ESP_USB_DP"})
        self.assertEqual(by["R6"]["pins"], {"1": "USB_DM", "2": "ESP_USB_DM"})
        self.assertEqual(by["U4"]["pins"]["USB_DP"], "ESP_USB_DP")
        self.assertEqual(by["U4"]["pins"]["USB_DM"], "ESP_USB_DM")
        self.assertEqual(by["U1"]["footprint"], "ESSOP-10")
        self.assertEqual(by["U2"]["footprint"], "WSON-8")
        self.assertEqual(by["U1"]["pins"]["CFG1"], "CFG1_9V")
        self.assertEqual(by["U1"]["pins"]["CFG2"], "CFG2_9V")
        self.assertEqual(by["R10"]["pins"], {"1": "CFG1_9V", "2": "GND"})
        self.assertEqual(by["R11"]["pins"], {"1": "CFG2_9V", "2": "GND"})

    def test_reset_delay_meets_requirement(self):
        board = example("09-esp32s3-usb-pd")
        by = {p["ref"]: p for p in board["components"]}
        self.assertEqual(by["C1"]["value"], "1uF")
        tau_ms = 10000 * 1e-6 * 1000
        self.assertGreaterEqual(tau_ms, 5)
        self.assertAlmostEqual(tau_ms, board["engineering"]["reset_delay"]["tau_ms"], places=6)

    def test_asset_reports_and_netlists_are_rebuilt(self):
        for name in ("08-rs485-modbus", "09-esp32s3-usb-pd"):
            folder = ROOT / "examples" / name
            self.assertTrue((folder / "netlist.enet").is_file())
            self.assertTrue((folder / "report.html").is_file())
            self.assertIn("CircuitGuard-EDA", (folder / "report.html").read_text())

    def test_git_history_uses_circuitguard_identity_only(self):
        raw = subprocess.check_output(
            ["git", "log", "--no-merges", "--format=%an <%ae> | %cn <%ce>"], cwd=ROOT, text=True
        ).splitlines()
        self.assertTrue(raw)
        allowed = {
            "CircuitGuard-EDA <noreply@circuitguard.invalid> | CircuitGuard-EDA <noreply@circuitguard.invalid>",
            "CircuitGuard Contributors <maintainers@circuitguard.invalid> | CircuitGuard Contributors <maintainers@circuitguard.invalid>",
        }
        self.assertTrue(set(raw).issubset(allowed), f"unexpected identities: {set(raw) - allowed}")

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
            self.assertEqual(checked["members"], ["README.md", "bridge.d.ts", "bridge.js", "extension.json", "icon.svg", "package.json"])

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
