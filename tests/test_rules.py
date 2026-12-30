import unittest

from circuitguard.examples import example, FILES
from circuitguard.rules import audit, RULES

CASES = {
    "01-esp32": (40, 22.22, "USB01 DFM01 CAP02 PWR07 BOM01 BOM02"),
    "02-stm32": (20, 0, "CAP01 DFM01 DFM04 PWR03 DFM03 PIN01 PWR02 PWR06 BOM01"),
    "03-rp2040": (40, 33.33, "BUS02 DFM01 BUS01 DFM05 BOM01 BOM02"),
    "04-pd": (0, 0, "USB04 CAP03 DFM01 PWR04 PWR06 PWR07 PWR08"),
    "05-rs485": (60, 30, "DFM01 DFM02 DFM04 PIN01 PWR05 PWR07 PWR08 BOM01 BOM02"),
    "06-can-bus": (40, 33.33, "BOM01 BOM02 DFM01 PWR02 PWR07"),
    "07-buck-power": (20, 20, "BOM01 BOM02 DFM01 PWR02 PWR07 PWR08"),
    "08-rs485-modbus": (40, 40, "BOM01 BOM02 DFM01"),
    "09-esp32s3-usb-pd": (40, 40, "BOM01 BOM02 DFM01"),
}


def codes(b):
    return {f["code"] for f in audit(b)["findings"]}


def part(b, ref):
    return next(p for p in b["components"] if p["ref"] == ref)


class Boards(unittest.TestCase):
    def test_designs(self):
        self.assertTrue(set(CASES) <= set(FILES))
        for key, (amount, reduction, expected) in CASES.items():
            with self.subTest(case=key):
                board = example(key)
                result = audit(board)
                self.assertEqual(codes(board), set(expected.split()))
                self.assertEqual((result["cost"]["saved"], result["cost"]["reduction_pct"]), (amount, reduction))
                self.assertTrue(all(f["patch"] and f["evidence"] and f["refs"] for f in result["findings"]))

    def test_sink_both_orientations(self):
        b = example("01-esp32")
        self.assertEqual(audit(b)["findings"][0]["net"], "CC2")
        b["components"].append(dict(part(b, "R1"), ref="R4", pins={"1":"CC2","2":"GND"}))
        self.assertNotIn("USB01", codes(b))
        part(b,"R1")["dnp"] = True
        self.assertEqual(audit(b)["findings"][0]["net"], "CC1")

    def test_cc_short_and_wrong_value(self):
        b = example("01-esp32")
        part(b, "J1")["pins"]["CC2"] = "CC1"
        part(b, "R1")["value"] = "10k"
        self.assertTrue({"USB02","USB03"} <= codes(b))

    def test_source_exempt(self):
        b = example("01-esp32")
        part(b, "J1")["role"] = "source"
        self.assertNotIn("USB01", codes(b))

    def test_pd_corrected(self):
        b = example("04-pd")
        part(b, "U1")["pins"]["CC2"] = "CC_B"
        self.assertFalse({"USB01","USB04"} & codes(b))

    def test_pullups(self):
        b = example("03-rp2040")
        part(b, "R1")["pins"]["2"] = "3V3"
        part(b, "R2")["pins"]["1"] = "I2C0_SCL"
        self.assertFalse({"BUS01","BUS02","BUS03"} & codes(b))
        part(b, "R2")["value"] = "330"
        self.assertIn("BUS03", codes(b))

    def test_known_short(self):
        b = example("05-rs485")
        part(b, "U1")["pins"]["VDD"] = "GND"
        self.assertIn("PWR01", codes(b))

    def test_zero_ohm_short(self):
        b = example("01-esp32")
        part(b, "R2").update(value="0R", pins={"1":"3V3","2":"GND"})
        self.assertIn("PWR01", codes(b))

    def test_ldo_margin(self):
        b = example("02-stm32")
        b["rails"]["VIN"] = 4.4
        self.assertNotIn("PWR03", codes(b))
        b["rails"]["VIN"] = 4.39
        self.assertIn("PWR03", codes(b))

    def test_protection(self):
        b = example("05-rs485")
        part(b, "D1")["pins"] = {"A":"VRAW","K":"VIN"}
        self.assertIn("PWR02", codes(b))

    def test_ldo_heat(self):
        b = example("04-pd")
        b["rails"]["VBUS"] = 5
        self.assertFalse({"PWR04","PWR05","PWR08","CAP03"} & codes(b))

    def test_decoupling(self):
        b = example("01-esp32")
        part(b, "C1")["position"].update(x=17,y=11)
        b["components"].append(dict(part(b,"C2"),ref="C4",position=dict(x=38,y=16)))
        self.assertFalse({"PWR06","PWR07"} & codes(b))

    def test_polarity(self):
        b = example("02-stm32")
        part(b, "C2")["pins"] = {"+":"VIN","-":"GND"}
        self.assertNotIn("CAP01", codes(b))

    def test_derating_boundary(self):
        b = example("01-esp32")
        part(b, "C3")["rated_v"] = 7.5
        self.assertNotIn("CAP02", codes(b))

    def test_bias_and_pads(self):
        b = example("02-stm32")
        part(b, "U1")["pins"]["BOOT0"] = "GND"
        part(b, "U3")["pad_count"] = 17
        self.assertFalse({"PIN01","DFM04"} & codes(b))

    def test_load(self):
        b = example("03-rp2040")
        for ref in ("C3","C4"):
            part(b,ref)["value"] = "20pF"
        self.assertNotIn("DFM05", codes(b))

    def test_bad_mounting(self):
        b = {"bom_csv":"位号,封装,值,立创编号\nR1,0201,10k,C25804",
             "cpl_csv":"位号,中心X,中心Y,层,角度\nU1,1,2,顶层,90"}
        self.assertEqual(codes(b), {"DFM03","DFM06","DFM07","DFM08"})

    def test_rule_registry(self):
        self.assertEqual(len(RULES),42)
        self.assertEqual({s for _,_,items in CASES.values() for s in items.split()} |
                         set("USB02 USB03 PWR01 BUS03 DFM06 DFM07 DFM08 PWR09 RF01 USB05 USB06 DIFF01 DIFF02 ESD01 ESD02 ESD03 BUS04 BUS05 BUS06 THERM01".split()), set(RULES))

    def test_no_wiring_no_erc(self):
        b = {"bom_csv":"Designator,Comment,Footprint,LCSC Part #\nJ1,USB-C,TYPE-C,C2765186"}
        self.assertEqual(codes(b),set())
        self.assertEqual(audit(b)["wired"],0)

    def test_unknown_rail_voltage(self):
        b=example("03-rp2040")
        part(b,"R1")["pins"]["2"]="VCC"
        part(b,"R2")["pins"]={"1":"I2C0_SCL","2":"VDD"}
        self.assertFalse(codes(b) & {"BUS01","BUS02"})

    def test_vdd_hash_suffix_reaches_supply_rule(self):
        b = {"title": "VDD suffix", "rails": {"VDD": 3.3, "GND": 0}, "components": [
            {"ref": "U1", "value": "MCU", "footprint": "QFN", "lcsc": "C123",
             "kind": "mcu", "pins": {"VDD#2": "VDD", "GND": "GND"}}
        ]}
        self.assertIn("PWR06", codes(b))

    def test_vdd_numeric_suffixes_and_control_labels(self):
        b = {"title": "VDD labels", "rails": {"VDD1": 3.3, "VDD2": 1.8, "GND": 0}, "components": [
            {"ref": "U1", "value": "MCU", "footprint": "QFN", "lcsc": "C123", "kind": "mcu",
             "pins": {"VDD1": "VDD1", "VDD2": "VDD2", "VDD_ENABLE": "EN", "VDD_SENSE": "SENSE",
                      "VDD_FB": "FB", "VDD_SW": "SW", "VDD_FLAG": "FLAG", "GND": "GND"}}
        ]}
        findings = audit(b)["findings"]
        self.assertEqual(sum(f["code"] == "PWR06" for f in findings), 2)
        self.assertFalse(any(f["code"] == "PWR06" and f["net"] in {"EN", "SENSE", "FB", "SW", "FLAG"} for f in findings))

    def test_buck_uses_efficiency_loss_without_ldo_dropout(self):
        b = {"title": "buck", "rails": {"VBUS": 24, "5V": 5, "GND": 0}, "components": [
            {"ref": "U1", "value": "TPS5430DDAR", "footprint": "SOIC-8-EP", "lcsc": "C123", "kind": "buck",
             "pins": {"IN": "VBUS", "OUT": "5V", "GND": "GND"}, "current_a": 1, "eta": 0.85,
             "thermal_limit_w": 0.5, "dropout": 99, "vref_v": 1.221, "feedback_high_ohm": 30900,
             "feedback_low_ohm": 10000}
        ]}
        findings = audit(b)["findings"]
        self.assertIn("PWR08", {f["code"] for f in findings})
        self.assertNotIn("PWR03", {f["code"] for f in findings})
        self.assertTrue(any("η=0.85" in f["evidence"] for f in findings if f["code"] == "PWR08"))

    def test_cpl_overrides_example(self):
        result=audit({"board":example("01-esp32"),
                      "cpl_csv":"位号,中心X,中心Y,层,角度\nU1,1,2,顶层,90"})
        self.assertEqual(sum(f["code"]=="DFM06" for f in result["findings"]),9)
