import json
from pathlib import Path
import subprocess
import sys
import unittest

from circuitguard.reports import report
from circuitguard.tools import review

ROOT = Path(__file__).resolve().parents[1]


class Protocol(unittest.TestCase):
    def send(self, messages):
        raw = "\n".join(m if isinstance(m, str) else json.dumps(dict(jsonrpc="2.0", **m))
                        for m in messages) + "\n"
        run = subprocess.run([sys.executable, str(ROOT/"mcp_server.py")], input=raw,
                             capture_output=True, text=True, timeout=8, check=True)
        self.assertEqual(run.stderr, "")
        return [json.loads(s) for s in run.stdout.splitlines()]

    def test_stdio_tools(self):
        calls = ["list_rules", "audit_schematic", "optimize_jlcpcb_bom", "check_usbc_power_tree",
                 "generate_review_report"]
        messages = [dict(id=1, method="initialize", params={"protocolVersion":"2025-06-18",
                    "capabilities":{}, "clientInfo":{"name":"test","version":"1"}}),
                    dict(method="notifications/initialized"), dict(id=2,method="tools/list")]
        for i, name in enumerate(calls):
            args = {"example":"01-esp32"} if i else {}
            messages.append(dict(id=3+i, method="tools/call", params=dict(name=name,arguments=args)))
        replies = self.send(messages)
        self.assertEqual([m["id"] for m in replies], list(range(1,8)))
        self.assertEqual(replies[0]["result"]["protocolVersion"], "2025-06-18")
        self.assertEqual({x["name"] for x in replies[1]["result"]["tools"]}, set(calls))
        rules, full, cost, power, report_data = [m["result"]["structuredContent"] for m in replies[2:]]
        self.assertEqual(len(rules["rules"]), 30)
        self.assertEqual(cost, full["cost"])
        self.assertEqual(cost["saved"], 40)
        self.assertEqual(power["findings"][0]["code"], "USB01")
        self.assertIn("J1.CC2", report_data["text"])

    def test_stdio_errors_and_recovery(self):
        replies = self.send(["{", "[]", dict(id=0,method="absent"),
            dict(id="a", method="tools/call", params=dict(name="bogus")),
            dict(id="b", method="tools/call", params=dict(name="audit_schematic",arguments={"example":"../file"})),
            dict(id=9,method="ping")])
        self.assertEqual([m["error"]["code"] for m in replies[:4]], [-32700,-32600,-32601,-32602])
        self.assertTrue(replies[4]["result"]["isError"])
        self.assertEqual(replies[5]["result"], {})

    def test_report_escape(self):
        result = review({"board":{"title":"<script>alert(1)</script>", "components":[{"ref":"R1"}]}})
        for fmt in ("html","md"):
            self.assertNotIn("<script>", report(result,fmt))
        self.assertIn("0 / 1", report(result,"md"))

    def test_cli(self):
        result = subprocess.check_output([sys.executable,"-m","circuitguard","--example","05-rs485",
                                          "--fee","15.5","--format","json"],cwd=ROOT, timeout=8)
        self.assertEqual(json.loads(result)["cost"]["saved"], 46.5)
