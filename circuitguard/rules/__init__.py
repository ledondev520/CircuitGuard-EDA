"""Evidence-based checks. Pins carry electrical names, nets carry connectivity."""
from collections import Counter, defaultdict
from math import dist
import re

from ..bom_optimizer import CATALOG, match_part, optimize, package, units
from ..parsers import normalize

# code, severity, title, actionable disposition
RULES = {
    "USB01": ("error", "CC 缺少独立下拉", "确认是受电母座，CC1、CC2 各用一颗 5.1 kΩ 接地，勿共用。"),
    "USB02": ("error", "两路 CC 被短接", "拆分 CC1、CC2，分别布线并检查正反插。"),
    "USB03": ("warning", "CC 下拉阻值异常", "核对并联等效值和容差，按受电设计复核 Rd。"),
    "USB04": ("error", "PD 控制器漏接 CC", "按控制器手册接通两路 CC，核对内部 Rd，勿盲加外部电阻。"),
    "BUS01": ("warning", "I²C 缺少上拉", "核对模块内置上拉，再按总线电容、速率与灌电流选择阻值。"),
    "BUS02": ("error", "I²C 上拉超过引脚耐压", "改接兼容的逻辑电源或增加双向电平转换。"),
    "BUS03": ("warning", "I²C 等效上拉偏离常用范围", "按器件手册计算 Rp 范围，并测量上升沿。"),
    "PWR01": ("error", "电源与地疑似直连", "断电检查网标、零欧跨接与回流路径，排除短接再上电。"),
    "PWR02": ("warning", "输入缺少防反接证据", "复核接口极性，评估串联肖特基或防反接 MOS 与浪涌保护。"),
    "PWR03": ("error", "稳压器压差不足", "按实际负载与温度查最大压差，校核最低输入或改用低压差方案。"),
    "PWR04": ("error", "输入电压超限", "复核峰值和绝对最大额定值，换高耐压器件或增加前级。"),
    "PWR05": ("warning", "输入耐压余量不足", "输入达到额定上限的 80%，复核瞬态与降额。"),
    "PWR06": ("warning", "缺少 100 nF 高频旁路", "靠近供电脚放置 100 nF 并缩短回流，另核手册要求的稳定电容。"),
    "PWR07": ("warning", "去耦电容距离偏大", "复核电源脚到电容与地过孔的实际回路，中心距离仅供初筛。"),
    "PWR08": ("warning", "稳压器估算耗散超预算", "按铜面积、环境温度及热阻复核结温，考虑开关稳压。"),
    "PWR09": ("error", "降压反馈设定偏差", "按芯片手册 Vref、反馈分压电阻和容差重新计算目标输出。"),
    "PIN01": ("warning", "关键控制脚可能悬空", "按芯片启动模式复核内部偏置，为控制脚提供确定的上电状态。"),
    "CAP01": ("error", "极性电容疑似反接", "正端接高电位，检查符号与实物极性标记。"),
    "CAP02": ("warning", "电容耐压降额不足", "按至少 1.5 倍工作电压初筛，结合纹波、偏压、温度和手册复核。"),
    "CAP03": ("error", "电容工作电压超额定值", "降低应力或更换足额耐压器件，再核对瞬态峰值。"),
    "DFM01": ("error", "缺失或无效的立创料号", "补齐真实 C 编号，核对采购与贴装方式。"),
    "DFM02": ("error", "缺少封装", "指定可核验的 PCB 封装名，并核对尺寸。"),
    "DFM03": ("warning", "微型阻容工艺风险", "手焊或经济型贴装优先评估 0402 及以上，并确认产线能力。"),
    "DFM04": ("error", "焊盘与器件定义不符", "核对焊盘编号、裸露散热焊盘和推荐 land pattern。"),
    "DFM05": ("warning", "晶振负载电容待复核", "按 CL = C1×C2/(C1+C2) + Cstray 校核，实测频偏与起振。"),
    "DFM06": ("warning", "贴片坐标缺失", "核对是否手贴或漏出坐标，复查层、角度与原点。"),
    "DFM07": ("warning", "坐标表多出位号", "核对 BOM 版本与不贴件列表。"),
    "DFM08": ("error", "料号与标称规格不符", "核对封装、阻容值与耐压，消除物料冲突后再下单。"),
    "BOM01": ("saving", "可改用基础库", "核实当期库别、精度、温漂、功率与库存，确认后再替换。"),
    "BOM02": ("info", "同值同封装可归并", "逐项比对精度、耐压、材质、功率及认证，不重复计算换料费。"),
    "RF01": ("warning", "天线净空不足", "按天线数据手册保留铜、过孔、屏蔽罩、电池和外壳净空，再做整机 OTA 与 EMC 复核。"),
}
POWER = {"VIN", "VDD", "3V3", "VCC", "VDDA", "VBUS", "IOVDD", "IN", "VDDIO"}
GROUND = {"GND", "AGND", "DGND", "VSS", "0", "PGND"}


def voltage(board, net):
    if not net:
        return None
    if net in board["rails"]:
        return board["rails"][net]
    if net.upper() in GROUND:
        return 0
    m = re.fullmatch(r'\+?(\d+)V(\d*)', net.upper())
    if m and len(net) < 12:
        return float(m[1] + "." + m[2])
    return None


def equivalent(entries):
    return 0 if any(r == 0 for r in entries) else 1/sum(1/r for r in entries)


def audit(source):
    board = normalize(source)
    active = [p for p in board["components"] if not p.get("dnp")]
    findings = []
    cost = optimize(board)
    nodes, peers = defaultdict(set), defaultdict(list)
    by_ref = {p["ref"]: p for p in active}

    def emit(code, refs, evidence, net="", patch=None):
        level, title, fix = RULES[code]
        findings.append(dict(code=code, level=level, title=title, refs=list(dict.fromkeys(refs)),
                             evidence=evidence, net=net, fix=fix,
                             patch=patch or {"review": refs, "action": fix}))

    def volts(net):
        return voltage(board, net)

    for p in active:
        nets = [v for v in p["pins"].values() if v]
        for net in nets:
            nodes[net].add(p["ref"])
        if len(nets) == 2 and nets[0] != nets[1]:
            for a, b in (nets, reversed(nets)):
                peers[a].append((p, b))

    def links(net, kind, ground=True):
        kind_matches = (lambda part_kind: part_kind in ("capacitor", "ceramic", "polar", "electrolytic", "tantalum")) if kind == "capacitor" else (lambda part_kind: part_kind == kind)
        return [(p, other) for p, other in peers[net] if kind_matches(p["kind"]) and
                (volts(other) == 0 if ground else (volts(other) or 0) > 0 or
                 (volts(other) is None and other.upper() in {"VCC", "VDD", "VIO", "VDDIO"}))]

    def bypass(p, net):
        caps = [c for c, _ in links(net, "capacitor") if units(c["value"]) == 1e-7]
        if not caps:
            emit("PWR06", [p["ref"]], f"{net} 未见 100 nF 到地", net,
                 {"add": {"value": "100nF", "pins": {"1": net, "2": "GND"}}, "near": p["ref"]})
        elif p.get("position") and all(c.get("position") for c in caps):
            def xy(part):
                return [part["position"][k] for k in ("x", "y")]
            closest = min(caps, key=lambda c: dist(xy(c), xy(p)))
            mm = dist(xy(closest), xy(p))
            if mm > 5:
                emit("PWR07", [p["ref"], closest["ref"]], f"最近中心距离 {mm:.2f} mm > 5 mm", net)

    buses = defaultdict(list)
    for p in active:
        ref, pins, kind = p["ref"], p["pins"], p["kind"]
        seen_supply = set()
        for name, net in pins.items():
            label = name.split("#")[0]
            if label in ("EN", "BOOT0", "NRST", "CHIP_PU") and not p.get("internal_enable_pullup") and (
                    not net or (len(nodes[net]) == 1 and volts(net) is None)):
                emit("PIN01", [ref], f"{ref}.{label} 没有可见驱动或偏置", net)
            if not net:
                continue
            if re.search(r'(^|_)(SDA|SCL)\d*$', label) or re.fullmatch(r'(I2C\d*_)?(SDA|SCL)\d*', net.upper()):
                buses[net].append(p)
            # ``VDD#2`` has already become ``VDD``. Numeric suffixes such as
            # VDD1/VDD2 are rails, while control labels remain ordinary pins.
            vdd_suffix = re.fullmatch(r"VDD\d+", label)
            vdd_control = {"VDD_ENABLE", "VDD_SENSE", "VDD_FB", "VDD_SW", "VDD_FLAG"}
            supply = label in POWER or bool(vdd_suffix) or (
                label.startswith("VDD_") and label not in vdd_control) or (
                kind in ("ldo", "buck") and label in ("OUT", "VOUT"))
            if supply and (label != "IN" or kind == "ldo"):
                if volts(net) == 0 or any(n == net and k.split("#")[0] in GROUND for k, n in pins.items()):
                    emit("PWR01", [ref], f"{ref}.{label} 与地同网", net)
                elif kind in ("ldo", "buck", "mcu") and net not in seen_supply:
                    bypass(p, net)
                seen_supply.add(net)
        if kind == "resistor" and units(p["value"]) == 0:
            v = {volts(n) for n in pins.values()}
            if 0 in v and any(x for x in v):
                emit("PWR01", [ref], "零欧电阻跨接电源与地", " / ".join(pins.values()))
        if kind == "dc_input" and pins and not p.get("protected"):
            net = pins.get("+", pins.get("VIN", ""))
            if not any(q["kind"] == "diode" and q["pins"].get("A") == net and
                       q["pins"].get("K") == other and volts(other) != 0 for q, other in peers[net]):
                emit("PWR02", [ref], "未标明防反接，未识别到正向串联二极管", net)
        if kind == "usbc" and pins and p["role"] not in ("source", "drp"):
            channels = [pins.get("CC1", pins.get("A5", "")), pins.get("CC2", pins.get("B5", ""))]
            if channels[0] and channels[0] == channels[1]:
                emit("USB02", [ref], "CC1 = CC2", channels[0])
            for i, net in enumerate(channels, 1):
                pin = f"CC{i}"
                controller = bool(net) and any(by_ref[r]["kind"] == "pd" and net in
                                 [by_ref[r]["pins"].get(k) for k in ("CC1", "CC2")] for r in nodes[net])
                if controller or p.get("internal_rd"):
                    continue
                if p["role"] == "pd_sink":
                    emit("USB04", [ref], f"{pin} 未连接 PD 控制器", net)
                    continue
                resistors = links(net, "resistor")
                values = [units(q["value"]) for q, _ in resistors]
                if not values:
                    emit("USB01", [ref], f"{ref}.{pin} 未见到地 Rd", net or pin,
                         {"connect": f"{ref}.{pin}", "via": "5.1k", "to": "GND"})
                elif None in values or not 4080 <= equivalent(values) <= 6120:
                    emit("USB03", [ref] + [q["ref"] for q, _ in resistors], f"{pin} 阻值 (Ω) {values}", net)
        if kind == "ldo":
            net = pins.get("IN") or pins.get("VIN")
            vin = volts(net)
            vout = volts(pins.get("OUT") or pins.get("VOUT"))
            if vout is None:
                vout = p.get("nominal_v")
            if vin is not None and vout is not None:
                if "dropout" in p and vin - vout + 1e-9 < p["dropout"]:
                    emit("PWR03", [ref], f"{vin} − {vout} = {vin-vout:.3g} V < {p['dropout']} V", net)
                loss = (vin - vout) * p.get("current_a", 0)
                if loss > p.get("thermal_limit_w", float("inf")):
                    emit("PWR08", [ref], f"{loss:.3g} W > {p['thermal_limit_w']} W", net)
            if vin is not None and "max_v" in p and vin >= p["max_v"] * 0.8:
                emit("PWR04" if vin > p["max_v"] else "PWR05", [ref],
                     f"输入 {vin} V，额定上限 {p['max_v']} V", net)
        if kind == "buck":
            net = pins.get("IN") or pins.get("VIN")
            vin = volts(net)
            vout = volts(pins.get("OUT") or pins.get("VOUT"))
            if vout is None:
                vout = p.get("nominal_v")
            if vin is not None and "max_v" in p and vin >= p["max_v"] * 0.8:
                emit("PWR04" if vin > p["max_v"] else "PWR05", [ref],
                     f"输入 {vin} V，推荐工作上限 {p['max_v']} V", net)
            if vout is not None:
                eta = p.get("eta", 0.85)
                current = p.get("current_a", 0)
                loss = vout * current * (1.0 / eta - 1.0)
                if loss > p.get("thermal_limit_w", float("inf")):
                    emit("PWR08", [ref],
                         f"按 η={eta:.2f} 估算开关损耗 {loss:.3g} W > {p['thermal_limit_w']} W", net)
                high, low, vref = (p.get("feedback_high_ohm"), p.get("feedback_low_ohm"), p.get("vref_v"))
                if high and low and vref:
                    expected = vref * (1.0 + high / low)
                    if abs(expected - vout) > max(0.02 * abs(vout), 0.01):
                        emit("PWR09", [ref],
                             f"Vref {vref:g} V，R上 {high:g} Ω，R下 {low:g} Ω，计算输出 {expected:.3f} V，目标 {vout:g} V", net)
        if kind in ("capacitor", "ceramic", "polar", "electrolytic", "tantalum") and len(pins) == 2:
            a, b = (pins["+"], pins["-"]) if "+" in pins and "-" in pins else tuple(pins.values())
            va, vb = volts(a), volts(b)
            if va is not None and vb is not None:
                delta = abs(va - vb)
                if "+" in pins and "-" in pins and va < vb:
                    emit("CAP01", [ref], f"正端 {va} V，负端 {vb} V", a)
                if "rated_v" in p and p["rated_v"] < 1.5 * delta:
                    emit("CAP03" if p["rated_v"] < delta else "CAP02", [ref],
                         f"工作 {delta:g} V，额定 {p['rated_v']} V，建议 ≥ {1.5*delta:g} V", a,
                         {"ref": ref, "minimum_voltage_V": 1.5 * delta})
        if kind == "crystal" and pins and "load_pf" in p:
            loads = []
            for net in dict.fromkeys(pins.values()):
                if net and volts(net) != 0:
                    loads.append(sum((units(c["value"]) or 0)*1e12 for c, _ in links(net, "capacitor")))
            cl = None
            if len(loads) == 2 and all(loads) and "stray_pf" in p:
                cl = loads[0]*loads[1]/sum(loads) + p["stray_pf"]
            if cl is None or abs(cl - p["load_pf"]) > 1:
                actual = "缺负载或杂散参数" if cl is None else f"估算 {cl:.2f} pF"
                emit("DFM05", [ref], f"{actual}，标称 {p['load_pf']} pF")
        dfm(p, board, emit)

    for ref in board["orphans"]:
        emit("DFM07", [ref], "CPL 有此位号，工程未找到")
    for net, devices in buses.items():
        devices = [p for p in devices if p["kind"] != "resistor"]
        refs = list(dict.fromkeys(p["ref"] for p in devices))
        if not refs:
            continue
        pulls = links(net, "resistor", False)
        if not pulls and not any(p.get("internal_pullups") for p in devices):
            emit("BUS01", refs, f"{net} 未见连接到已知正电源的上拉", net,
                 {"net": net, "via": "Rp", "to": "VIO", "verify": "tr / Cbus / IOL"})
        values = [units(p["value"]) for p, _ in pulls]
        if values and None not in values and not 1000 <= equivalent(values) <= 10000:
            emit("BUS03", refs + [p["ref"] for p, _ in pulls], f"等效 {equivalent(values):.1f} Ω", net)
        for pull, rail in pulls:
            if volts(rail) is None:
                continue
            bad = [p for p in devices if p.get("io_max", float("inf")) < volts(rail)]
            if bad:
                emit("BUS02", [p["ref"] for p in bad] + [pull["ref"]],
                     f"{rail} 上拉 {volts(rail)} V，最低引脚上限 {min(p['io_max'] for p in bad)} V", net)
    for swap in cost["swaps"]:
        emit("BOM01", swap["refs"], f"{swap['from']} → {swap['to']} · {swap['spec']} · 可省 ¥{swap['fee']:.2f}",
             patch=swap)
    for refs in cost["merge"]:
        emit("BOM02", refs, "同值同封装使用多个料号，仅供复核")
    findings.sort(key=lambda f: (["error", "warning", "saving", "info"].index(f["level"]),
                                 0 if f["code"].startswith("USB") else 1, f["code"]))
    counts = Counter(f["level"] for f in findings)
    wired = sum(bool(p["pins"]) for p in active)
    return {"board": board, "findings": findings, "cost": cost, "nets": sum(bool(v) for v in nodes.values()),
            "wired": wired, "counts": {k: counts[k] for k in ("error", "warning", "saving", "info")}}


def dfm(p, board, emit):
    refs = [p["ref"]]
    sku, fp = p["lcsc"], package(p["footprint"])
    if not re.fullmatch(r"C\d+", sku):
        emit("DFM01", refs, "LCSC Part # 未填或格式不符")
    if not fp:
        emit("DFM02", refs, "Footprint 为空")
    if fp in ("0201", "01005") and p["kind"] in ("resistor", "capacitor"):
        emit("DFM03", refs, f"{fp} 英制封装")
    if (p["pad"] and p["expected_pad"] and p["pad"] != p["expected_pad"]) or (
            "pin_count" in p and "pad_count" in p and p["pin_count"] != p["pad_count"]):
        emit("DFM04", refs, f"引脚 / 焊盘 {p.get('pin_count','?')} / {p.get('pad_count','?')} · "
             f"{p['expected_pad']} / {p['pad']}")
    if board["has_cpl"] and not p["in_cpl"]:
        emit("DFM06", refs, "CPL 未列出此位号")
    if sku in CATALOG and fp and CATALOG[sku][1] in ("0603", "0402"):
        if not match_part(p, sku):
            emit("DFM08", refs, f"{sku} 对照值 " + " / ".join(CATALOG[sku][:2]) + "，规格不符或无法解析")
    if p["kind"] == "antenna":
        keepout = p.get("keepout_mm")
        clearance = p.get("clearance_mm")
        if keepout is None or clearance is None or min(keepout, clearance) < 15:
            emit("RF01", refs, f"天线净空 keepout={keepout!r} mm、clearance={clearance!r} mm，要求至少 15 mm")
