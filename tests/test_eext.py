import json
import shutil
import subprocess
import unittest
from pathlib import Path

from circuitguard.parsers import normalize
from circuitguard.rules import audit


ROOT = Path(__file__).resolve().parents[1]


class Eext(unittest.TestCase):
    def test_manifest_and_bridge_contract(self):
        manifest = json.loads((ROOT / "jlc_eext/extension.json").read_text())
        self.assertEqual(manifest["main"], "bridge.js")
        self.assertIn("activeDocument", manifest["permissions"])
        self.assertIn("http://127.0.0.1:8765", manifest["network"]["allowlist"])
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js 不在当前验证环境")
        script = r'''
const b=require('./jlc_eext/bridge.js');
const d={title:'contract',rails:{GND:0, VDD:3.3},schematic:[
 {ref:'U1',value:'MAX3485ESA',footprint:'SOIC-8',lcsc:'C7603385',pins:{VCC:'VDD',GND:'GND',A:'A',B:'B'}},
 {ref:'R1',value:'10k',footprint:'R0603',lcsc:'C98220',pins:{1:'A',2:'GND'}}
]};
const p=b.serializeDocument(d);
if (!p.board || p.board.components.length!==2 || p.board.components[0].pins.VCC!=='VDD') process.exit(2);
let highlighted;
b.highlight({highlightDesignators: async refs => highlighted=refs}, ['U1','R1']).then(()=>{
 if (highlighted.join(',')!=='U1,R1') process.exit(3);
}).catch(()=>process.exit(4));
'''
        subprocess.run([node, "-e", script], cwd=ROOT, check=True, timeout=5)

    def test_case_artifacts(self):
        for stem in ("06-can-bus", "07-buck-power"):
            folder = ROOT / "examples" / stem
            for name in ("board.enet", "bom.csv", "cpl.csv", "fault_check.json", "expected_review.md"):
                self.assertTrue((folder / name).is_file(), (stem, name))
            self.assertIn("CircuitGuard-EDA", (folder / "expected_review.md").read_text())
            payload = {
                "enet": json.loads((folder / "board.enet").read_text()),
                "bom_csv": (folder / "bom.csv").read_text(),
                "cpl_csv": (folder / "cpl.csv").read_text(),
            }
            board = normalize(payload)
            self.assertEqual(len(board["components"]), 12 if stem == "06-can-bus" else 13)
            self.assertGreater(audit(payload)["cost"]["saved"], 0)
