from http.client import HTTPConnection
import json
import threading
import unittest
from circuitguard.server import Handler, ThreadingHTTPServer


class Server(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1",0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.thread.join()
        cls.server.server_close()

    def request(self, path, body=None, status=200, **headers):
        conn = HTTPConnection("127.0.0.1", self.server.server_port, timeout=5)
        if body is not None:
            headers.setdefault("Content-Type","application/json")
        conn.request("GET" if body is None else "POST",path,body,headers)
        r = conn.getresponse()
        raw = r.read()
        conn.close()
        self.assertEqual(r.status,status,raw[:100])
        self.assertIn("default-src 'self'", r.getheader("Content-Security-Policy"))
        return raw

    def test_static(self):
        for path in ("/","/style.css","/app.js"):
            self.assertGreater(len(self.request(path)), 500)

    def test_registry(self):
        self.assertEqual(len(json.loads(self.request("/api/rules"))["rules"]),42)

    def test_all_examples(self):
        examples=json.loads(self.request("/api/examples"))
        self.assertEqual(len(examples),12)
        for ex in examples:
            response=json.loads(self.request("/api/audit",json.dumps({"example":ex["id"]})))
            self.assertEqual(response["board"]["title"],ex["title"])

    def test_reports(self):
        for fmt,mark in (("csv",b"C25804"),("html",b"<!doctype html>"),("md",b"# CircuitGuard")):
            result=self.request("/api/export/"+fmt,'{"example":"01-esp32"}')
            self.assertIn(mark,result)

    def test_upload(self):
        raw=self.request("/api/audit",json.dumps({"bom_csv":"位号,参数,封装,立创编号\nR1,10k,0603,C98220","fee":7}))
        self.assertEqual(json.loads(raw)["cost"]["saved"],7)

    def test_request_rejection(self):
        self.request("/../mcp_server.py",status=404)
        self.request("/api/export/exe","{}",404)
        self.request("/api/audit","not json",400)
        self.request("/api/audit","{}",415,**{"Content-Type":"text/plain"})
        self.request("/api/audit","{}",413,**{"Content-Length":"5000000"})
        self.request("/api/audit","{}",403,Origin="https://invalid.example")
        self.request("/api/examples",status=403,Host="invalid.example")
