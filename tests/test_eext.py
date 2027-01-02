import json
import shutil
import subprocess
import unittest
from pathlib import Path

from circuitguard.parsers import normalize
from circuitguard.rules import audit
from circuitguard.examples import example


ROOT = Path(__file__).resolve().parents[1]


class Eext(unittest.TestCase):
    def test_manifest_and_bridge_contract(self):
        manifest = json.loads((ROOT / "jlc_eext/extension.json").read_text())
        self.assertEqual(manifest["entry"], "./bridge.js")
        self.assertIn("eda", manifest["engines"])
        self.assertIn("sch", manifest["headerMenus"])
        self.assertNotIn("main", manifest)
        self.assertNotIn("permissions", manifest)
        self.assertEqual(manifest["headerMenus"]["sch"][0]["menuItems"][0]["registerFn"], "registerReview")
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js 不在当前验证环境")
        script = r'''
(async()=>{ const b=await import('./jlc_eext/bridge.js');
let rejected=false; try { b.assertLoopbackEndpoint('https://evil.example/steal'); } catch { rejected=true; }
if (!rejected) process.exit(5);
if (b.positionOf({x:'',y:''})!==null) process.exit(6);
const pos=b.positionOf({'Mid X':'1.5','Mid Y':'2.5',Layer:'Bottom',Rotation:'90'});
if (!pos || pos.side!=='Bottom' || pos.rotation!==90) process.exit(7);
const d={title:'contract',rails:{GND:0, VDD:3.3},engineering:{surge_contract:{distance_mm:4,normal_v:24,downstream_abs_max_v:60}},differential_pairs:[{name:'USB2',p_net:'DP',n_net:'DM',target_ohm:90}],schematic:[
 {ref:'U1',value:'MAX3485ESA',footprint:'SOIC-8',lcsc:'C7603385',pins:{VCC:'VDD',GND:'GND',A:'A',B:'B'},x:1,y:2,distance_mm:4,normal_v:3.3,downstream_abs_max_v:12},
 {ref:'R1',value:'10k',footprint:'R0603',lcsc:'C98220',pins:{1:'A',2:'GND'}}
],bom:[{ref:'U1',value:'',footprint:'',lcsc:'',pins:{}}],cpl:[{Designator:'U1','Mid X':'3','Mid Y':'4',Layer:'Bottom',Rotation:'90'}]};
const p=b.serializeDocument(d);
const u1=p.board.components.find(x=>x.ref==='U1');
if (!p.board || p.board.components.length!==2 || u1.pins.VCC!=='VDD' || u1.lcsc!=='C7603385' || u1.position.side!=='Bottom' || u1.position.rotation!==90 || u1.distance_mm!==4 || u1.normal_v!==3.3 || u1.downstream_abs_max_v!==12 || p.board.has_cpl!==true || p.board.engineering.surge_contract.downstream_abs_max_v!==60 || p.board.differential_pairs[0].target_ohm!==90) process.exit(2);
let highlighted;
b.highlight({highlightDesignators: async refs => highlighted=refs}, ['U1','R1']).then(()=>{
 if (highlighted.join(',')!=='U1,R1') process.exit(3);
}).catch(()=>process.exit(4)); })();
'''
        subprocess.run([node, "-e", script], cwd=ROOT, check=True, timeout=5)

    def test_case_artifacts(self):
        for stem in ("06-can-bus", "07-buck-power", "08-rs485-modbus", "09-esp32s3-usb-pd"):
            folder = ROOT / "examples" / stem
            for name in ("board.enet", "bom.csv", "cpl.csv", "fault_check.json", "expected_review.md"):
                self.assertTrue((folder / name).is_file(), (stem, name))
            self.assertIn("CircuitGuard-EDA", (folder / "expected_review.md").read_text())
            payload = {
                "enet": json.loads((folder / "board.enet").read_text()),
                "bom_csv": (folder / "bom.csv").read_text(),
                "cpl_csv": (folder / "cpl.csv").read_text(),
                "board": json.loads((folder / "board.json").read_text()),
            }
            board = normalize(payload)
            expected_components = {"06-can-bus": 22, "07-buck-power": 14,
                                   "08-rs485-modbus": 24, "09-esp32s3-usb-pd": 29}[stem]
            self.assertEqual(len(board["components"]), expected_components)
            self.assertGreater(audit(payload)["cost"]["saved"], 0)
            expected = audit(example(stem))
            actual = audit(payload)
            for key in ("nets", "wired", "findings", "cost", "counts"):
                self.assertEqual(actual[key], expected[key], (stem, key))

    def test_bridge_cpl_missing_and_orphan_findings(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js 不在当前验证环境")
        script = r'''
(async()=>{ const b=await import('./jlc_eext/bridge.js');
const d={title:'cpl-edge',rails:{GND:0},schematic:[
 {ref:'U1',value:'MCU',footprint:'QFN',lcsc:'C123',kind:'mcu',pins:{VDD:'GND'},x:1,y:2},
 {ref:'R1',value:'10k',footprint:'R0603',lcsc:'C25804',pins:{1:'GND',2:'GND'},x:2,y:2}
],cpl:[
 {Designator:'R1','Mid X':'100mil','Mid Y':'2.54mm',Layer:'B',Rotation:'90'},
 {Designator:'ORPHAN99','Mid X':'1mm','Mid Y':'2mm',Layer:'Top',Rotation:'0'}
]};
const p=b.serializeDocument(d); console.log(JSON.stringify(p)); })();
'''
        raw = subprocess.check_output([node, "-e", script], cwd=ROOT, text=True, timeout=5)
        payload = json.loads(raw.strip().splitlines()[-1])
        result = audit(payload)
        self.assertTrue(any(f["code"] == "DFM06" and "U1" in f["refs"] for f in result["findings"]))
        self.assertTrue(any(f["code"] == "DFM07" and "ORPHAN99" in f["refs"] for f in result["findings"]))

    def test_bridge_does_not_coerce_blank_numeric_fields_to_zero(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js 不在当前验证环境")
        script = r'''
(async()=>{ const b=await import('./jlc_eext/bridge.js');
const p=b.serializeDocument({title:'blank-numeric',rails:{GND:0},schematic:[
 {ref:'U1',value:'MCU',footprint:'QFN',lcsc:'',pins:{VDD:'GND'},current_a:'',eta:'   ',ambient_c:null,x:1,y:2}
]});
const u1=p.board.components.find(x=>x.ref==='U1');
if (Object.prototype.hasOwnProperty.call(u1,'current_a') || Object.prototype.hasOwnProperty.call(u1,'eta') || Object.prototype.hasOwnProperty.call(u1,'ambient_c')) process.exit(8);
})();
'''
        subprocess.run([node, "-e", script], cwd=ROOT, check=True, timeout=5)
