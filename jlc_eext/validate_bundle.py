"""Validate and optionally build the offline CircuitGuard .eext archive.

This checks the package contract and ZIP safety locally. It deliberately does
not claim that a particular 嘉立创 EDA desktop release has loaded the bundle.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path, PurePosixPath
import re
import sys
import zipfile

REQUIRED = ("extension.json", "package.json", "bridge.js", "bridge.d.ts", "README.md", "icon.svg")
MAX_FILE_BYTES = 512 * 1024


def _safe_member(name: str) -> bool:
    path = PurePosixPath(name)
    return bool(name) and not path.is_absolute() and ".." not in path.parts and "\\" not in name


def validate_root(root: Path) -> dict:
    root = root.resolve()
    if not root.is_dir():
        raise ValueError(f"扩展目录不存在: {root}")
    missing = [name for name in REQUIRED if not (root / name).is_file()]
    if missing:
        raise ValueError("缺少扩展文件: " + ", ".join(missing))
    try:
        manifest = json.loads((root / "extension.json").read_text(encoding="utf-8"))
        package = json.loads((root / "package.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("extension.json 或 package.json 无效") from exc
    if manifest.get("entry") != "./bridge.js":
        raise ValueError("entry 必须指向 ./bridge.js")
    if manifest.get("icon") != "./icon.svg":
        raise ValueError("icon 必须指向 ./icon.svg")
    uuid = manifest.get("uuid", "")
    if not isinstance(uuid, str) or not re.fullmatch(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[1-5][0-9a-fA-F]{3}-[89abAB][0-9a-fA-F]{3}-[0-9a-fA-F]{12}", uuid):
        raise ValueError("uuid 必须是有效 UUID")
    if not isinstance(manifest.get("engines", {}).get("eda"), str):
        raise ValueError("缺少 engines.eda")
    if not manifest.get("headerMenus", {}).get("sch"):
        raise ValueError("缺少 sch headerMenus")
    if package.get("type") != "module":
        raise ValueError("package.json 必须声明 module")
    files = []
    for path in root.iterdir():
        if path.name.startswith(".") or path.name == "__pycache__":
            continue
        if not path.is_file() or not _safe_member(path.name):
            raise ValueError(f"扩展根目录含不允许的条目: {path.name}")
        if path.stat().st_size > MAX_FILE_BYTES:
            raise ValueError(f"扩展文件过大: {path.name}")
        files.append(path.name)
    bridge = (root / "bridge.js").read_text(encoding="utf-8")
    icon = (root / "icon.svg").read_text(encoding="utf-8")
    if ("<svg" not in icon or "<script" in icon.lower() or "<image" in icon.lower() or
            "<foreignobject" in icon.lower() or "href=\"http" in icon.lower()):
        raise ValueError("icon.svg 必须是无外链静态 SVG")
    if "assertLoopbackEndpoint" not in bridge or "https://" in bridge or "child_process" in bridge:
        raise ValueError("bridge.js 未保持回环-only 离线边界")
    return {"root": str(root), "required": list(REQUIRED), "files": sorted(files),
            "entry": manifest["entry"], "desktop_import_tested": False}


def build_archive(root: Path, output: Path) -> dict:
    info = validate_root(root)
    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in REQUIRED:
            archive.write(root / name, arcname=name)
    info["archive"] = str(output)
    with zipfile.ZipFile(output) as archive:
        info["archive_members"] = sorted(archive.namelist())
    validate_archive(output)
    return info


def validate_archive(archive_path: Path) -> dict:
    with zipfile.ZipFile(archive_path) as archive:
        names = archive.namelist()
        if sorted(names) != sorted(REQUIRED):
            raise ValueError(".eext 成员必须恰好包含: " + ", ".join(REQUIRED))
        for name in names:
            if not _safe_member(name):
                raise ValueError(f"ZIP 成员路径不安全: {name}")
            if archive.getinfo(name).file_size > MAX_FILE_BYTES:
                raise ValueError(f"ZIP 成员过大: {name}")
        manifest = json.loads(archive.read("extension.json"))
        if manifest.get("entry") != "./bridge.js":
            raise ValueError("ZIP 内 entry 必须指向 ./bridge.js")
    return {"archive": str(archive_path.resolve()), "members": sorted(names),
            "desktop_import_tested": False}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--output", type=Path, help="可选，写出并校验 .eext ZIP")
    parser.add_argument("--check-archive", type=Path, help="只校验已有 .eext ZIP")
    args = parser.parse_args(argv)
    try:
        if args.check_archive:
            result = validate_archive(args.check_archive)
        elif args.output:
            result = build_archive(args.root, args.output)
        else:
            result = validate_root(args.root)
    except (OSError, ValueError, zipfile.BadZipFile, json.JSONDecodeError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
