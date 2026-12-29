"""Conservative, all-occurrences-or-none feeder changes for one assembly order."""
import csv
import io
import re
from collections import defaultdict
from decimal import Decimal

from .catalog import material_rows, material_summary
from .parsers import normalize

# Snapshot, NOT a live ordering service. See docs/SOURCES.md.
# value, package, class, engineering constraints, approved candidate for review
CATALOG = {
    "C25744": ("10k", "0402", "basic", "1% 62.5mW 50V", ""),
    "C25076": ("100", "0402", "basic", "1% 62.5mW 50V", ""),
    "C25804": ("10k", "0603", "basic", "1% 100mW 75V", ""),
    "C23162": ("4.7k", "0603", "basic", "1% 100mW 75V", ""),
    "C23186": ("5.1k", "0603", "basic", "1% 100mW 75V", ""),
    "C23138": ("330", "0603", "basic", "1% 100mW 75V", ""),
    "C22962": ("220", "0603", "basic", "1% 100mW 75V", ""),
    "C1525": ("100nF", "0402", "basic", "10% X7R 16V", ""),
    "C15195": ("10nF", "0402", "basic", "10% X7R 50V", ""),
    "C14663": ("100nF", "0603", "basic", "10% X7R 50V", ""),
    "C6186": ("AMS1117-3.3", "SOT-223", "basic", "15V", ""),
    "C8678": ("SS34", "SMA", "basic", "3A 40V", ""),
    "C8545": ("2N7002", "SOT-23", "basic", "60V", ""),
    "C84681": ("CH340C", "SOP-16", "extended", "USB UART", ""),
    "C2977777": ("CH340N", "SOP-8", "extended", "USB UART", ""),
    "C84620": ("1N5819", "DO-41", "extended", "THT 1A 40V", ""),
    "C98220": ("10k", "0603", "extended", "1% 100mW 75V", "C25804"),
    "C99782": ("4.7k", "0603", "extended", "1% 100mW 75V", "C23162"),
    "C77055": ("100nF", "0603", "extended", "10% X7R 50V", "C14663"),
}

# Keep the original tuple interface for the optimizer while making the full
# offline directory inspectable through the same public constant.  Candidate
# keys are descriptive family keys because they intentionally do not carry an
# unverified LCSC C number.  They have no ``target`` and therefore can never
# enter an automatic swap.
for _row in material_rows():
    _key = _row["lcsc"] or _row["key"]
    CATALOG.setdefault(_key, (_row["value"], _row["package"], _row["library"],
                              _row["parameter_basis"], _row.get("target", "")))


def units(s):
    """Return ohms or farads, rejecting unparsed trailing conditions."""
    s = s.strip().replace("Ω", "").replace("µ", "u").replace("μ", "u")
    s = re.sub(r'(?i)ohms?$', '', s).rstrip("Ff")
    match = re.fullmatch(r'(\d+)([RrKkMmunp])(\d+)', s)
    if match:
        s = f"{match[1]}.{match[3]}{match[2]}"
    match = re.fullmatch(r'(\d*\.?\d+)([RrKkMmunp]?)', s)
    if not match:
        return None
    scale = {"K": 3, "k": 3, "M": 6, "m": -3, "u": -6, "n": -9, "p": -12}
    return float(Decimal(match[1]).scaleb(scale.get(match[2], 0)))


def package(s):
    return re.sub(r"^[RC](?=\d{4}$)", "", s.upper().replace("-", "").replace(" ", ""))


def match_part(p, sku):
    value, fp, _, spec, _ = CATALOG[sku]
    kind = "capacitor" if value.endswith("F") else "resistor"
    return (p["kind"] in (("capacitor", "ceramic", "polar", "tantalum", "electrolytic")
                           if kind == "capacitor" else ("resistor",))
            and package(p["footprint"]) == fp
            and units(p["value"]) == units(value)
            and p.get("rated_v", 0) <= int(spec.split()[-1][:-1]))


def optimize(board):
    groups = defaultdict(list)
    same = defaultdict(list)
    for p in board["components"]:
        if p.get("dnp"):
            continue
        sku = p["lcsc"]
        if re.fullmatch(r'C\d+', sku):
            groups[sku].append(p)
            if p["kind"] in ("resistor", "capacitor", "ceramic") and p["footprint"] and units(p["value"]) is not None:
                same[p["kind"], package(p["footprint"]), units(p["value"])].append(p)
    swaps = []
    for sku, parts in groups.items():
        if sku not in CATALOG:
            continue
        _, _, _, spec, target = CATALOG[sku]
        if not target or not all(
                not p.get("locked") and match_part(p, sku)
                and p["library"].lower() in ("", "extended", "extended part", "扩展库")
                for p in parts):
            continue
        if not all(match_part(p, target) and p["library"].lower() in ("", "basic", "basic part", "基础库")
                   for p in groups.get(target, [])):
            continue
        swaps.append({"from": sku, "to": target, "refs": [p["ref"] for p in parts],
                      "spec": spec, "fee": board["fee"],
                      "engineering_check": {
                          "status": "candidate_requires_engineering_review",
                          "value_and_package": "pass: same normalized value and package",
                          "electrical_margin": "pass: candidate snapshot rating is not below the source row",
                          "manufacturing": "review: verify current basic-library status, pad and placement process",
                          "safety_boundary": "do not apply to safety, precision, pulse, thermal or certified circuits without datasheet sign-off",
                          "evidence": "verified_snapshot rows in docs/SOURCES.md, current listing and datasheet still take precedence",
                      }})
    mapping = {s["from"]: s["to"] for s in swaps}
    before = len(groups)
    after = len({mapping.get(code, code) for code in groups})
    merge = [[p["ref"] for p in group] for group in same.values()
             if len({p["lcsc"] for p in group}) > 1]
    inventory = {sku: {"value": value, "footprint": fp, "library": library, "spec": spec}
                 for sku, (value, fp, library, spec, _) in CATALOG.items() if sku in groups}
    return {"catalog_matches": inventory, "before": before, "after": after, "reduction_pct": round(100*(before-after)/before, 2) if before else 0,
            "fee": board["fee"], "saved": float(Decimal(str(board["fee"])) * len(swaps)),
            "swaps": swaps, "merge": merge, "catalog": material_summary(),
            "catalog_rows": len(material_rows())}


def bom_comparison(board, result=None):
    """Build a deterministic before/after BOM review with per-item evidence.

    This is a comparison artifact only. It does not mutate the board and never
    turns a manual-review candidate into a replacement.
    """
    # Accept either a normalized board or a raw ``{"components": [...]}``
    # design. Normalization supplies kind/value/library defaults before the
    # comparison walks every BOM row.
    normalized = normalize(board)
    board = normalized
    result = result or optimize(board)
    mapping = {swap["from"]: swap["to"] for swap in result["swaps"]}
    checks = {swap["from"]: swap["engineering_check"] for swap in result["swaps"]}
    items = []
    for part in board["components"]:
        if part.get("dnp"):
            continue
        before = part["lcsc"]
        after = mapping.get(before, before)
        item = {
            "ref": part["ref"], "value": part["value"], "footprint": part["footprint"],
            "before_lcsc": before, "after_lcsc": after,
            "changed": before != after,
            "engineering_check": checks.get(before, {
                "status": "unchanged",
                "reason": "未满足整组、库别、值、封装或额定值安全边界，保留原料并人工复核",
            }),
        }
        items.append(item)
    return {"summary": {"active_lines": len(items), "changed_lines": sum(i["changed"] for i in items),
                         "source_skus": result["before"], "result_skus": result["after"],
                         "estimated_fee_saving": result["saved"]}, "items": items}


def csv_bom(board, result):
    """Produce a candidate list only. Neutralize spreadsheet formula prefixes."""
    mapping = {s["from"]: s["to"] for s in result["swaps"]}
    rows = defaultdict(list)
    for p in board["components"]:
        if p.get("dnp"):
            continue
        sku = mapping.get(p["lcsc"], p["lcsc"])
        value = CATALOG[sku][0] if sku in mapping.values() else p["value"]
        rows[value, p["footprint"], sku].append(p["ref"])
    out = io.StringIO(newline="")
    writer = csv.writer(out)
    writer.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Quantity"])
    for (value, fp, sku), refs in rows.items():
        cells = [value, ",".join(refs), fp, sku, str(len(refs))]
        writer.writerow(["'" + x if x.startswith(("=", "+", "-", "@")) else x for x in cells])
    return "\ufeff" + out.getvalue()
