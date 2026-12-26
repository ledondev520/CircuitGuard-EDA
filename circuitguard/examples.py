"""Only bundled examples can be addressed by ID."""
from pathlib import Path
import json

FILES = {f.stem: f for f in sorted((Path(__file__).resolve().parents[1]/"examples").glob("*.json"))}


def example(key):
    if not isinstance(key, str) or key not in FILES:
        raise ValueError("未知案例")
    return json.loads(FILES[key].read_text(encoding="utf-8"))
