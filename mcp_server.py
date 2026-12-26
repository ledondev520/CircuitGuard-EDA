"""Line-delimited MCP JSON-RPC on stdio. stdout is protocol-only."""
import json
import sys
from circuitguard.tools import TOOLS, invoke, schema

VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")


def response(msg):
    valid = isinstance(msg, dict) and msg.get("jsonrpc") == "2.0" and isinstance(msg.get("method"), str)
    ident = msg.get("id") if valid else None
    def error(code, text):
        return {"jsonrpc":"2.0", "id":ident, "error":{"code":code, "message":text}}
    if not valid or ("id" in msg and type(ident) not in (str, int)):
        ident = None
        return error(-32600, "Invalid request")
    if "id" not in msg:
        return None
    method, args = msg["method"], msg.get("params", {})
    if not isinstance(args, dict):
        return error(-32602, "Expected object params")
    if method == "initialize":
        ver = args.get("protocolVersion")
        result = {"protocolVersion":ver if ver in VERSIONS else VERSIONS[0],
                  "capabilities":{"tools":{"listChanged":False}},
                  "serverInfo":{"name":"circuitguard-eda", "version":"1.0.0"}}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools":[{"name":k, "description":v, "inputSchema":schema(k),
                           "annotations":{"readOnlyHint":True, "openWorldHint":False}}
                          for k,v in TOOLS.items()]}
    elif method == "tools/call":
        name = args.get("name")
        if not isinstance(name, str) or name not in TOOLS:
            return error(-32602, "Unknown tool")
        try:
            data = invoke(name, args.get("arguments", {}))
            result = {"content":[{"type":"text","text":data.get("text") or json.dumps(data,ensure_ascii=False)}],
                      "structuredContent":data, "isError":False}
        except (ValueError, TypeError, OverflowError, RecursionError) as exc:
            result = {"content":[{"type":"text","text":str(exc)}], "isError":True}
    else:
        return error(-32601, "Method not found")
    return {"jsonrpc":"2.0","id":ident,"result":result}


def main():
    for line in sys.stdin.buffer:
        try:
            result = response(json.loads(line))
            if result is None:
                continue
            out = json.dumps(result, allow_nan=False)
        except (ValueError, RecursionError):
            out = '{"jsonrpc":"2.0","id":null,"error":{"code":-32700,"message":"Parse error"}}'
        print(out, flush=True)


if __name__ == "__main__":
    main()
