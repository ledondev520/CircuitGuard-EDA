"""Check that all twelve examples retain their semantics through engineering exports."""
import csv
import io
import unittest
from circuitguard.examples import example
from circuitguard.rules import audit


def split_exports(board):
    enet = {"version": "2.0.0", "components": {}}
    bom, cpl = io.StringIO(), io.StringIO()
    material, placement = csv.writer(bom), csv.writer(cpl)
    material.writerow(["Designator", "Comment", "Footprint", "LCSC Part #", "Quantity"])
    placement.writerow(["Designator","Mid X","Mid Y","Layer","Rotation"])
    overlay = dict(board, components=[])
    for i, p in enumerate(board["components"]):
        material.writerow([p["ref"], p["value"], p["footprint"], p["lcsc"], 1])
        pos = p["position"]
        placement.writerow([p["ref"], pos["x"], pos["y"], "Top", 0])
        enet["components"][f"gge{i}"] = {
            "props": {"Designator":p["ref"], "Value":p["value"]},
            "pinInfoMap": {str(k):{"name":name,"net":net} for k,(name,net) in enumerate(p["pins"].items())}
        }
        overlay["components"].append({k:v for k,v in p.items()
                                      if k not in ["pins","value","position","footprint","lcsc"]})
    return dict(enet=enet,bom_csv=bom.getvalue(),cpl_csv=cpl.getvalue(),board=overlay)


class Interoperability(unittest.TestCase):
    def compare(self, name):
        board = example(name)
        before, after = audit(board), audit(split_exports(board))
        for key in ("nets","wired","findings","cost","counts"):
            self.assertEqual(before[key], after[key])

    def test_esp32(self):
        self.compare("01-esp32")

    def test_stm32(self):
        self.compare("02-stm32")

    def test_rp2040(self):
        self.compare("03-rp2040")

    def test_pd(self):
        self.compare("04-pd")

    def test_rs485(self):
        self.compare("05-rs485")

    def test_can_bus(self):
        self.compare("06-can-bus")

    def test_buck_power(self):
        self.compare("07-buck-power")

    def test_rs485_modbus(self):
        self.compare("08-rs485-modbus")

    def test_esp32s3_usb_pd(self):
        self.compare("09-esp32s3-usb-pd")
