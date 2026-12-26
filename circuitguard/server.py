"""Loopback-only review UI. No filesystem API, uploads are processed in memory."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
import argparse
import json

from .examples import example, FILES
from .tools import invoke, review
from .reports import report

WEB = Path(__file__).with_name("web")
STATIC = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
          "/style.css": ("style.css", "text/css")}
FORMATS = {"csv":"text/csv", "md":"text/markdown", "html":"text/html"}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, status, data, mime="application/json", filename=None):
        if not isinstance(data, bytes):
            data = json.dumps(data, allow_nan=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' data:; "
                         "object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.end_headers()
        self.wfile.write(data)

    def allowed(self):
        port = self.server.server_port
        host = self.headers.get("Host")
        return host in (f"localhost:{port}", f"127.0.0.1:{port}") and (
            self.headers.get("Origin") in (None, "http://" + host))

    def do_GET(self):
        if not self.allowed():
            return self.send(403, {"error":"仅限本机同源请求"})
        path = urlsplit(self.path).path
        if path in STATIC:
            name, mime = STATIC[path]
            return self.send(200, (WEB/name).read_bytes(), mime)
        if path == "/api/examples":
            return self.send(200, [{"id":k,"title":example(k)["title"]} for k in FILES])
        if path == "/api/rules":
            return self.send(200, invoke("list_rules", {}))
        return self.send(404, {"error":"未知路径"})

    def do_POST(self):
        if not self.allowed():
            return self.send(403, {"error":"仅限本机同源请求"})
        if self.headers.get_content_type() != "application/json":
            return self.send(415, {"error":"需要 JSON"})
        fmt = self.path.removeprefix("/api/export/")
        if self.path not in ("/api/audit", *("/api/export/"+k for k in FORMATS)):
            return self.send(404, {"error":"未知路径"})
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if not 0 < n <= 4*1024*1024:
                return self.send(413, {"error":"工程限 4 MiB"})
            payload = json.loads(self.rfile.read(n))
            if not isinstance(payload,dict):
                raise ValueError("请输入工程对象")
            result = review(payload)
            if self.path == "/api/audit":
                return self.send(200, result)
            return self.send(200, report(result, fmt).encode(), FORMATS[fmt], "circuitguard."+fmt)
        except (ValueError, TypeError, RecursionError, OverflowError) as exc:
            return self.send(400, {"error":str(exc)[:240]})


def serve(port=8765):
    with ThreadingHTTPServer(("127.0.0.1",port),Handler) as server:
        print(f"CircuitGuard-EDA http://127.0.0.1:{server.server_port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    serve(parser.parse_args().port)
