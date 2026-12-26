"""Batch review command. Input files are read only here, never by the MCP server."""
import argparse
import json
from pathlib import Path
import sys
from .tools import review, FILES
from .reports import report

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--example", choices=list(FILES))
for key in ("board", "enet", "bom", "netlist", "cpl"):
    parser.add_argument("--"+key, type=Path)
parser.add_argument("--fee", type=float)
parser.add_argument("--format", choices=["md","html","csv","json"], default="md")
args = vars(parser.parse_args())
fmt = args.pop("format")
try:
    data = {}
    for key, item in args.items():
        if item is None:
            continue
        if key in ("board","enet"):
            data[key] = json.loads(item.read_text(encoding="utf-8-sig"))
        elif key in ("bom","netlist","cpl"):
            data[key+"_csv"] = item.read_bytes()
        else:
            data[key] = item
    result = review(data)
    output = json.dumps(result, ensure_ascii=False, indent=2) if fmt == "json" else report(result, fmt)
    sys.stdout.buffer.write(output.encode("utf-8"))
except (OSError, ValueError, OverflowError, RecursionError) as exc:
    parser.error(str(exc))
