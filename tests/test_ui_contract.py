import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class UIContract(unittest.TestCase):
    def test_full_reference_labels_and_json_controls(self):
        app = (ROOT / "circuitguard/web/app.js").read_text()
        self.assertIn("MAX3485ESA", (ROOT / "examples/05-rs485.json").read_text())
        self.assertIn("const mark=p.value.split(/[- ]/)[0] || p.ref", app)
        self.assertNotIn("slice(0,p.kind===\"mcu\"?9:6)", app)
        self.assertIn('id="expandPatch"', app)
        self.assertIn('id="copy"', app)
        self.assertIn('$("#copy .copyLabel").textContent', app)
        self.assertIn("class=\"part-label-bg\"", app)

    def test_mobile_inputs_have_touch_safe_size(self):
        css = (ROOT / "circuitguard/web/style.css").read_text()
        self.assertIn("touch-action:manipulation", css)
        self.assertIn("form input { font-size:16px }", css)
