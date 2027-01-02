"""Build PR3 JSON, ENET, BOM, CPL and deterministic fault fixtures."""
from __future__ import annotations

import csv
from copy import deepcopy
import io
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from circuitguard.rules import audit  # noqa: E402


def part(ref, value, footprint, lcsc, pins, kind, x, y, **extra):
    return {"ref": ref, "value": value, "footprint": footprint, "lcsc": lcsc,
            "pins": pins, "kind": kind, "position": {"x": x, "y": y}, **extra}


def usb_ethernet():
    return {
        "title": "10 USB-C 高速差分与 VBUS 浪涌保护",
        "rails": {"GND": 0, "VBUS": 5, "3V3": 3.3},
        "usb_vbus_contract": {"connector_ref": "J1", "tvs_ref": "D2", "net": "VBUS",
                              "normal_v": 5.0, "downstream_abs_max_v": 24.0},
        "differential_pairs": [{"name": "USB2 D+/D-", "kind": "usb2", "p_net": "USB_DP_MCU",
                                "n_net": "USB_DM_MCU", "target_ohm": 90, "tolerance_pct": 10,
                                "measured_ohm": 87, "return_path": "GND", "return_distance_mm": 0.8,
                                "max_return_distance_mm": 1.5, "series_refs": ["R3", "R4"],
                                "series_ohm": 22, "series_tolerance_ohm": 5}],
        "esd_contracts": [{"name": "USB2", "connector_ref": "J1", "protector_ref": "D1",
                           "protected_nets": ["USB_DP_CONN", "USB_DM_CONN"], "normal_v": 3.3,
                           "downstream_abs_max_v": 12.0, "distance_mm": 5.0, "max_distance_mm": 10}],
        "bom_contract": {"fee_basis": "single-side SMT setup snapshot", "catalog": "offline_verified_rows"},
        "components": [
            part("J1", "USB-C-16P", "USB-C-16", "C2765186",
                 {"VBUS": "VBUS", "GND": "GND", "CC1": "CC1", "CC2": "CC2",
                  "D+": "USB_DP_CONN", "D-": "USB_DM_CONN"}, "usbc", 5, 18, role="sink", surge_required=True),
            part("U1", "USB2-MCU", "QFN-32", "",
                 {"VDD": "3V3", "GND": "GND", "USB_DP": "USB_DP_MCU", "USB_DM": "USB_DM_MCU"},
                 "mcu", 40, 18, io_max=3.6),
            part("R1", "5.1k", "R0603", "C23186", {"1": "CC1", "2": "GND"}, "resistor", 12, 13, library="basic"),
            part("R2", "5.1k", "R0603", "C23186", {"1": "CC2", "2": "GND"}, "resistor", 12, 23, library="basic"),
            part("R3", "22R", "R0603", "", {"1": "USB_DP_CONN", "2": "USB_DP_MCU"}, "resistor", 24, 16),
            part("R4", "22R", "R0603", "", {"1": "USB_DM_CONN", "2": "USB_DM_MCU"}, "resistor", 24, 20),
            part("D1", "USBLC6-2SC6", "SOT-23-6", "",
                 {"IO1": "USB_DP_CONN", "IO2": "USB_DM_CONN", "GND": "GND"}, "tvs", 10, 18,
                 vrwm_v=5.25, vc_v=12.0, clamp_v=12.0, datasheet_note="ST USBLC6-2SC6: V_RM 5.25 V; V_CL approximately 12 V at 1 A and 17 V at 5 A, IEC 8/20 us"),
            part("D2", "SMBJ5.0A", "SMBJ", "", {"K": "VBUS", "A": "GND"}, "tvs", 9, 26,
                 vrwm_v=5.0, vc_v=9.2),
            part("C1", "100nF", "C0603", "C14663", {"1": "3V3", "2": "GND"}, "ceramic", 37, 16,
                 library="basic", rated_v=16),
            part("C2", "10uF", "C0805", "", {"1": "VBUS", "2": "GND"}, "ceramic", 8, 24,
                 rated_v=10),
        ],
    }


def rs485():
    return {
        "title": "11 工业 RS485 Modbus 偏置、终端与边沿预算",
        "rails": {"GND": 0, "VCC5": 5, "3V3": 3.3},
        "differential_pairs": [{"name": "RS485 A/B", "kind": "rs485", "p_net": "RS485_A",
                                "n_net": "RS485_B", "target_ohm": 120, "tolerance_pct": 10,
                                "measured_ohm": 117, "return_path": "GND", "return_distance_mm": 2.0,
                                "max_return_distance_mm": 4}],
        "esd_contracts": [{"name": "RS485", "connector_ref": "J1", "protector_ref": "D1",
                           "protected_nets": ["RS485_A", "RS485_B"], "normal_v": 5.0,
                           "downstream_abs_max_v": 24.0, "distance_mm": 3.0, "max_distance_mm": 8}],
        "bus_contracts": [
            {"name": "RS485 idle bias", "kind": "rs485", "a_net": "RS485_A", "b_net": "RS485_B",
             "vcc_v": 5, "bias_high_ref": "R1", "bias_low_ref": "R2", "termination_ref": "R3",
             "max_bias_current_ma": 10, "min_idle_diff_v": 0.2, "rating_w": 0.125},
            {"name": "MCU UART TX", "kind": "uart", "net": "UART_TX", "series_ref": "R4",
             "cap_pf": 50, "max_rise_time_ns": 100},
        ],
        "bom_contract": {"fee_basis": "single-side SMT setup snapshot", "catalog": "offline_verified_rows"},
        "components": [
            part("J1", "RS485-TERM-3P", "TerminalBlock-3P", "",
                 {"A": "RS485_A", "B": "RS485_B", "GND": "GND"}, "connector", 68, 18),
            part("U1", "MAX3485ESA", "SOIC-8", "C7603385",
                 {"VCC": "3V3", "GND": "GND", "A": "RS485_A", "B": "RS485_B",
                  "DI": "UART_TX_DRV", "RO": "UART_RX", "DE": "DE", "RE": "RE"}, "interface", 46, 18),
            part("U2", "MCU-RS485", "QFN-32", "",
                 {"VDD": "3V3", "GND": "GND", "UART_TX": "UART_TX", "UART_RX": "UART_RX",
                  "DE": "DE", "RE": "RE"}, "mcu", 25, 18, io_max=3.6),
            part("R1", "680R", "R0603", "", {"1": "RS485_A", "2": "VCC5"}, "resistor", 58, 12,
                 power_rating_w=0.125),
            part("R2", "680R", "R0603", "", {"1": "RS485_B", "2": "GND"}, "resistor", 58, 24,
                 power_rating_w=0.125),
            part("R3", "120R", "R1206", "", {"1": "RS485_A", "2": "RS485_B"}, "resistor", 62, 18,
                 power_rating_w=0.5),
            part("R4", "33R", "R0603", "", {"1": "UART_TX", "2": "UART_TX_DRV"}, "resistor", 35, 12),
            part("D1", "SM712", "SOT-23-3", "",
                 {"IO1": "RS485_A", "IO2": "RS485_B", "GND": "GND"}, "tvs", 65, 18,
                 vrwm_neg_v=-7.0, vrwm_pos_v=12.0, vc_neg_v=-12.0, vc_pos_v=19.0, vrwm_v=12.0, vc_v=19.0, datasheet_note="Semtech SM712 asymmetric window: working -7/+12 V, clamp -12/+19 V"),
            part("C1", "100nF", "C0603", "C14663", {"1": "VCC5", "2": "GND"}, "ceramic", 43, 14,
                 library="basic", rated_v=16),
            part("C2", "100nF", "C0603", "C14663", {"1": "3V3", "2": "GND"}, "ceramic", 22, 14,
                 library="basic", rated_v=16),
        ],
    }


def ethernet_thermal():
    return {
        "title": "12 工业以太网 PHY 与 24V 降压热功耗",
        "rails": {"GND": 0, "VBUS": 24, "5V": 5, "3V3": 3.3},
        "differential_pairs": [
            {"name": "ETH TX", "kind": "ethernet", "p_net": "ETH_TXP", "n_net": "ETH_TXN",
             "target_ohm": 100, "tolerance_pct": 10, "measured_ohm": 98, "return_path": "GND",
             "return_distance_mm": 1.0, "max_return_distance_mm": 2.0},
            {"name": "ETH RX", "kind": "ethernet", "p_net": "ETH_RXP", "n_net": "ETH_RXN",
             "target_ohm": 100, "tolerance_pct": 10, "measured_ohm": 102, "return_path": "GND",
             "return_distance_mm": 1.1, "max_return_distance_mm": 2.0},
        ],
        "esd_contracts": [{"name": "Ethernet", "connector_ref": "J2", "protector_ref": "D2",
                           "protected_nets": ["ETH_TXP", "ETH_TXN", "ETH_RXP", "ETH_RXN"],
                           "normal_v": 2.5, "downstream_abs_max_v": 10.0, "distance_mm": 4.0,
                           "max_distance_mm": 10}],
        "engineering": {"surge_contract": {"net": "VBUS", "tvs_ref": "D1",
                                             "downstream_refs": ["U1", "C1"],
                                             "normal_v": 24.0, "downstream_abs_max_v": 60.0}},
        "bom_contract": {"fee_basis": "single-side SMT setup snapshot", "catalog": "offline_verified_rows"},
        "components": [
            part("J1", "DC-IN-24V", "TerminalBlock-2P", "", {"+": "VBUS", "-": "GND"},
                 "dc_input", 4, 18, protected=True),
            part("J2", "RJ45-MAGJACK", "RJ45-TH", "",
                 {"TXP": "ETH_TXP", "TXN": "ETH_TXN", "RXP": "ETH_RXP", "RXN": "ETH_RXN", "GND": "GND"},
                 "connector", 78, 18, notes="RJ45 MagJack 的 PHY 侧经过磁性器件连接到 PHY，网线侧接触点面向线缆；两侧不能当作同一铜网。"),
            part("U1", "TPS54360", "SOIC-8-EP", "",
                 {"VIN": "VBUS", "OUT": "5V", "SW": "SW5", "GND": "GND", "FB": "FB5"},
                 "buck", 24, 18, nominal_v=5, max_v=60, eta=0.88, vref_v=0.8,
                 feedback_high_ohm=52300, feedback_low_ohm=10000, current_a=0.8,
                 thermal_limit_w=1.0, ambient_c=55, r_theta_ja_c_w=35, tj_max_c=125,
                 internal_enable_pullup=True),
            part("U2", "AMS1117-3.3", "SOT-223", "C6186", {"IN": "5V", "OUT": "3V3", "GND": "GND"},
                 "ldo", 30, 18, max_v=15, dropout=1.1, current_a=0.2, thermal_limit_w=0.8,
                 ambient_c=55, r_theta_ja_c_w=90, tj_max_c=125, thermal_basis="90 °C/W assumes a moderate SOT-223 copper area; verify copper area and stackup."),
            part("U3", "LAN8720A", "QFN-24", "",
                 {"VDD": "3V3", "GND": "GND", "TXP": "ETH_TXP", "TXN": "ETH_TXN",
                  "RXP": "ETH_RXP", "RXN": "ETH_RXN"}, "interface", 62, 18),
            part("D1", "SMBJ33CA", "SMBJ", "", {"K": "VBUS", "A": "GND"}, "tvs", 10, 28,
                 vrwm_v=33, vc_v=53),
            part("D2", "USBLC6-4SC6", "SOT-23-6", "",
                 {"IO1": "ETH_TXP", "IO2": "ETH_TXN", "IO3": "ETH_RXP", "IO4": "ETH_RXN", "GND": "GND"},
                 "tvs", 74, 18, vrwm_v=5, vc_v=8,
                 datasheet_note="ST USBLC6-4SC6: four-line low-capacitance ESD array in SOT-23-6; verify the final pin map and clamp conditions against the selected datasheet before production."),
            part("L1", "33uH", "IND-SMD", "", {"1": "SW5", "2": "5V"}, "inductor", 33, 10),
            part("R1", "52.3k", "R0603", "", {"1": "FB5", "2": "5V"}, "resistor", 17, 28),
            part("R2", "10k", "R0603", "C25804", {"1": "FB5", "2": "GND"}, "resistor", 23, 28, library="basic"),
            part("C1", "100nF", "C0805", "", {"1": "VBUS", "2": "GND"}, "ceramic", 19, 18,
                 library="manual_review", rated_v=63),
            part("C2", "100nF", "C0603", "C14663", {"1": "5V", "2": "GND"}, "ceramic", 27, 18,
                 library="basic", rated_v=16),
            part("C3", "100nF", "C0603", "C14663", {"1": "3V3", "2": "GND"}, "ceramic", 33, 18,
                 library="basic", rated_v=16),
            part("C4", "100nF", "C0603", "C14663", {"1": "3V3", "2": "GND"}, "ceramic", 60, 18,
                 rated_v=16),
        ],
    }


CASES = {"10-usbc-ethernet": usb_ethernet, "11-rs485-industrial": rs485,
         "12-ethernet-thermal": ethernet_thermal}


def by_ref(board, ref):
    return next(item for item in board["components"] if item["ref"] == ref)


FAULTS = {
    "10-usbc-ethernet": [
        ("VBUS TVS V_RWM 低于正常电压", lambda b: by_ref(b, "D2").__setitem__("vrwm_v", 4.0)),
        ("USB ESD V_C 超过下游绝对最大", lambda b: by_ref(b, "D1").__setitem__("vc_v", 13.0)),
        ("USB2 差分阻抗偏离 90Ω", lambda b: b["differential_pairs"][0].__setitem__("measured_ohm", 120.0)),
    ],
    "11-rs485-industrial": [
        ("RS485 上偏置误改为 4.7kΩ", lambda b: by_ref(b, "R1").__setitem__("value", "4.7k")),
        ("UART 串阻误改为 2kΩ", lambda b: by_ref(b, "R4").__setitem__("value", "2k")),
        ("RS485 差分阻抗偏离 120Ω", lambda b: b["differential_pairs"][0].__setitem__("measured_ohm", 150.0)),
    ],
    "12-ethernet-thermal": [
        ("Buck RθJA 最坏结温超限", lambda b: by_ref(b, "U1").__setitem__("r_theta_ja_c_w", 150.0)),
        ("Ethernet ESD 阵列离连接器过远", lambda b: b["esd_contracts"][0].__setitem__("distance_mm", 12.0)),
        ("Ethernet TX 差分阻抗偏离 100Ω", lambda b: b["differential_pairs"][0].__setitem__("measured_ohm", 130.0)),
        ("24V TVS 钳位超过下游耐压", lambda b: by_ref(b, "D1").__setitem__("vc_v", 65.0)),
    ],
}


def split_exports(board):
    enet = {"version": "2.0.0", "components": {}}
    bom, cpl = io.StringIO(), io.StringIO()
    material = csv.writer(bom, lineterminator="\n")
    placement = csv.writer(cpl, lineterminator="\n")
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


def main():
    examples = ROOT / "examples"
    for stem, builder in CASES.items():
        board = builder()
        (examples / f"{stem}.json").write_text(json.dumps(board, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        folder = examples / stem
        folder.mkdir(exist_ok=True)
        payload = split_exports(board)
        (folder / "board.json").write_text(json.dumps(payload["board"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (folder / "board.enet").write_text(json.dumps(payload["enet"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (folder / "bom.csv").write_text(payload["bom_csv"], encoding="utf-8")
        (folder / "cpl.csv").write_text(payload["cpl_csv"], encoding="utf-8")
        (folder / "netlist.enet").write_text(json.dumps(payload["enet"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        blank_refs = [p["ref"] for p in board["components"] if not p.get("lcsc")]
        (folder / "expected_review.md").write_text(
            f"# CircuitGuard-EDA {stem}\n\n"
            "该夹具是离线静态工程演示，PR3 电气契约正例不应产生新增 USB/ESD/差分/总线/热规则。\n"
            f"未在 docs/SOURCES.md 核验的料号保持空白，预期由 DFM01 提醒人工补齐：{', '.join(blank_refs) or '无'}。\n"
            "故障注入由 tests/test_pr3_electrical.py 复制并修改单个字段复现，采购料号与数据手册仍需投产前复核。\n",
            encoding="utf-8")
        negative = []
        for label, mutate in FAULTS[stem]:
            faulty = deepcopy(board)
            mutate(faulty)
            findings = [f for f in audit(faulty)["findings"] if f["code"] in {
                "USB05", "USB06", "DIFF01", "DIFF02", "ESD01", "ESD02", "ESD03",
                "BUS04", "BUS05", "BUS06", "THERM01", "PWR04"}]
            negative.append({"mutation": label, "findings": [
                {"id": f["code"], "refs": f["refs"], "evidence": f["evidence"],
                 "formula": f.get("calculation"), "repair": f["fix"]} for f in findings]})
        (folder / "fault_check.json").write_text(json.dumps({
            "case": stem, "positive": {"expected_new_rules": []}, "negative": negative,
            "note": "正例来自同目录 board.json，负例只改变一个明确字段。公式证据是静态估算，修复建议不自动改网表。"
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
