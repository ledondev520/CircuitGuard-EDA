"""One normalized board across CLI, web and MCP. No path resolution for remote inputs."""
import math
import re
from copy import deepcopy

from . import exports

NUMBERS = ("rated_v", "max_v", "recommended_max_v", "absolute_max_v", "dropout", "io_max",
           "load_pf", "stray_pf", "pad_count", "pin_count", "nominal_v", "current_a",
           "thermal_limit_w", "eta", "vref_v", "feedback_high_ohm", "feedback_low_ohm",
           "power_rating_w", "power_loss_w", "max_current_a", "rated_current_a",
           "stand_off_v", "clearance_mm", "keepout_mm", "ground_clearance_mm", "isolation_kv",
           # PR3 interface and thermal evidence fields
           "vrwm_v", "vc_v", "clamp_v", "normal_v", "downstream_abs_max_v", "vcc_v",
           "vrwm_neg_v", "vrwm_pos_v", "vc_neg_v", "vc_pos_v",
           "ambient_c", "r_theta_ja_c_w", "tj_max_c", "bus_cap_pf", "line_cap_pf",
           "rise_time_ns", "max_rise_time_ns", "pullup_ohm", "series_ohm",
           "termination_ohm", "bias_high_ohm", "bias_low_ohm", "target_ohm",
           "measured_ohm", "tolerance_pct", "distance_mm", "return_distance_mm", "max_return_distance_mm",
           "max_distance_mm", "max_bias_current_ma", "min_idle_diff_v", "rating_w",
           "power_rating_w", "tj_margin_c")
FLAGS = ("dnp", "protected", "internal_rd", "locked", "internal_pullups", "internal_enable_pullup")
KINDS = {"R": "resistor", "C": "capacitor", "Y": "crystal", "X": "crystal", "D": "diode"}
SIGNED_NUMBERS = {"ambient_c", "vrwm_neg_v", "vc_neg_v"}


def infer(ref, value):
    s = value.upper()
    for pattern, kind in [(r"CH224[KQ]|HUSB238|STUSB4500", "pd"),
                          (r"USB[-_ ]?(TYPE[-_ ]?)?C|TYPE[-_ ]?C", "usbc"),
                          (r"STM32|ESP32|RP2040|ATMEGA|GD32", "mcu"),
                          (r"MP2307|MP1584|LM2596|TPS5430|BUCK", "buck"),
                          (r"AMS1117|AP2112|ME6211|LDO", "ldo")]:
        if re.search(pattern, s):
            return kind
    return KINDS.get(re.match(r'[A-Z]+', ref)[0], "other")


def string(value, limit=160):
    if (not isinstance(value, str) or len(value) > limit or
            any(ord(x) < 32 or 0xD800 <= ord(x) <= 0xDFFF for x in value)):
        raise ValueError("字段需为单行短文本")
    return value.strip()


def number(n):
    if type(n) not in (int, float) or not math.isfinite(n) or abs(n) > 1e8:
        raise ValueError("数字超出范围")
    return n


def reference(s):
    ref = string(s, 40).upper()
    if not re.fullmatch(r'[A-Z][A-Z0-9_.-]*', ref):
        raise ValueError("位号为空或非法")
    return ref


def normalize(source):
    if not isinstance(source, dict):
        raise ValueError("工程需为 JSON 对象")
    src = deepcopy(source)
    if "components" in src:
        if isinstance(src["components"], dict):
            src = {"enet": src}
        else:
            src = {"board": src}
    if src.keys() - {"board", "enet", "bom_csv", "netlist_csv", "cpl_csv", "fee"}:
        raise ValueError("未知输入字段")
    board = src.get("board", {})
    if not isinstance(board, dict) or not isinstance(board.get("components", []), list):
        raise ValueError("board.components 需要数组")
    parts = {}
    if "enet" in src:
        for p in exports.enet(src["enet"]):
            ref = reference(p.get("ref"))
            if ref in parts:
                raise ValueError(f"enet 重复位号 {ref}")
            parts[ref] = p
    if "bom_csv" in src:
        for p in exports.bom(src["bom_csv"]):
            ref = reference(p["ref"])
            original = parts.setdefault(ref, {})
            if original.get("lcsc") and p.get("lcsc") and original["lcsc"] != p["lcsc"]:
                raise ValueError(f"{ref} 网表与 BOM 料号冲突")
            original.update(p)
    seen = set()
    for p in board.get("components", []):
        if not isinstance(p, dict):
            raise ValueError("元件需为对象")
        ref = reference(p.get("ref"))
        if ref in seen:
            raise ValueError(f"重复位号 {ref}")
        seen.add(ref)
        pins = parts.get(ref, {}).get("pins", {})
        parts.setdefault(ref, {}).update(p)
        if not isinstance(p.get("pins", {}), dict):
            raise ValueError("pins 需要引脚映射")
        for pin, net in p.get("pins", {}).items():
            label = string(pin, 64).upper()
            if label in pins and pins[label] != net:
                raise ValueError(f"{ref}.{label} 网络冲突")
            pins[label] = net
        parts[ref]["pins"] = pins
    if "netlist_csv" in src:
        for name, pin, net in exports.net_csv(src["netlist_csv"]):
            ref = reference(name)
            pins = parts.setdefault(ref, {}).setdefault("pins", {})
            pin = pin.upper()
            if pin in pins and pins[pin] != net:
                raise ValueError(f"{ref}.{pin} 网络冲突")
            pins[pin] = net
    orphans, mounted = [], set()
    overlay_orphans = []
    if board.get("has_cpl"):
        raw_refs = board.get("cpl_refs", [])
        raw_orphans = board.get("cpl_orphans", [])
        if not isinstance(raw_refs, list) or not isinstance(raw_orphans, list):
            raise ValueError("cpl_refs 与 cpl_orphans 需要数组")
        if "cpl_refs" in board:
            mounted = {reference(ref) for ref in raw_refs}
        overlay_orphans = [reference(ref) for ref in raw_orphans]
    if "cpl_csv" in src:
        for ref, position in exports.cpl(src["cpl_csv"]):
            mounted.add(ref)
            if reference(ref) in parts:
                parts[ref]["position"] = position
            else:
                orphans.append(ref)
    if not parts or len(parts) > 5000:
        raise ValueError("工程需含 1 到 5000 个元件，请导入 BOM 或网表")
    for ref, p in parts.items():
        p["ref"] = ref
        if "cpl_csv" in src:
            p["in_cpl"] = ref in mounted
        elif board.get("has_cpl") and "cpl_refs" in board:
            p["in_cpl"] = ref in mounted
        elif board.get("has_cpl"):
            p["in_cpl"] = bool(p.get("position"))
        for k in ("value", "footprint", "lcsc", "library", "role", "kind", "pad", "expected_pad"):
            p[k] = string(p.get(k, ""))
        p["lcsc"] = p["lcsc"].upper()
        p["role"] = p["role"].lower()
        if p["role"] not in ("", "sink", "pd_sink", "source", "drp"):
            raise ValueError(f"{ref} 未知供电角色")
        p["kind"] = p["kind"].lower() or infer(ref, p["value"])
        p["pins"] = {string(k, 64).upper(): string(v) for k, v in p.get("pins", {}).items()}
        if "" in p["pins"]:
            raise ValueError("引脚名为空")
        for k in NUMBERS:
            if k in p and k not in SIGNED_NUMBERS and number(p[k]) < 0:
                raise ValueError(f"{k} 不能为负")
        for k in FLAGS:
            if k in p and not isinstance(p[k], bool):
                raise ValueError(f"{k} 需要布尔值")
        if p["kind"] == "buck":
            if "eta" in p and not 0 < p["eta"] <= 1:
                raise ValueError("buck eta 需要在 (0, 1] 内")
            if "feedback_low_ohm" in p and p["feedback_low_ohm"] <= 0:
                raise ValueError("buck feedback_low_ohm 需要大于 0")
        if "position" in p:
            pos = p["position"]
            if not isinstance(pos, dict) or pos.get("side", "Top") not in ("Top", "Bottom"):
                raise ValueError("position 层无效")
            for k in ("x", "y"):
                number(pos.get(k))
            number(pos.get("rotation", 0))
    rails = board.get("rails", {})
    if not isinstance(rails, dict):
        raise ValueError("rails 需要电压映射")
    fee = number(src.get("fee", board.get("fee", 20)))
    if fee < 0 or round(fee, 2) != fee:
        raise ValueError("换料费需为非负元数，最多两位小数")
    orphans = list(dict.fromkeys(overlay_orphans + orphans))
    contract_keys = ("differential_pairs", "esd_contracts", "bus_contracts", "usb_vbus_contract",
                     "bom_contract", "engineering")

    def validate_contract_numbers(value, path="contract"):
        """Reject non-finite or invalid numeric evidence at every contract depth."""
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            number(value)
            return
        if isinstance(value, dict):
            for key, child in value.items():
                if key in NUMBERS:
                    number(child)
                    if key not in SIGNED_NUMBERS and child < 0:
                        raise ValueError(f"{path}.{key} 不能为负")
                validate_contract_numbers(child, f"{path}.{key}")
        elif isinstance(value, list):
            for index, child in enumerate(value):
                validate_contract_numbers(child, f"{path}[{index}]")

    contracts = {}
    for key in contract_keys:
        if key not in board:
            continue
        value = board[key]
        if key.endswith("contracts") or key == "differential_pairs":
            if not isinstance(value, list):
                raise ValueError(f"{key} 需要数组")
        elif not isinstance(value, dict):
            raise ValueError(f"{key} 需要对象")
        validate_contract_numbers(value, key)
        contracts[key] = deepcopy(value)
    return {"title": string(board.get("title", "导入工程")), "components": list(parts.values()),
            "rails": {string(k): number(v) for k, v in rails.items()}, "fee": fee,
            "has_cpl": bool(board.get("has_cpl", False) or "cpl_csv" in src), "orphans": orphans,
            **contracts}
