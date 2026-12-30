"""Evidence-based checks. Pins carry electrical names, nets carry connectivity."""
from collections import Counter, defaultdict
from math import dist
import re

from ..bom_optimizer import CATALOG, match_part, optimize, package, units
from ..electrical import (buck_loss_w, junction_temp_c, ldo_loss_w, rc_rise_time_ns,
                          rs485_bias, uart_rise_time_ns, within)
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
    "USB05": ("error", "VBUS 缺少浪涌 TVS 证据", "在连接器 VBUS 入口并联合适 TVS，核对 V_RWM、V_C、峰值脉冲和回流路径。"),
    "USB06": ("error", "VBUS TVS 电压窗口不成立", "让 V_RWM 不低于正常 VBUS，让 V_C 不超过下游绝对最大额定值，并按数据手册复核。"),
    "DIFF01": ("error", "高速差分阻抗超出窗口", "按叠层、线宽、间距和连接器模型复算 90/100/差分目标阻抗，补齐实测或场求解证据。"),
    "DIFF02": ("warning", "高速差分回流路径不完整", "在整段差分对旁保持连续参考平面，缩短跨分割距离并复核换层回流过孔。"),
    "ESD01": ("error", "接口缺少 ESD 保护器件", "在连接器侧放置低寄生 ESD 阵列，逐线接入并保持最短回路到参考地。"),
    "ESD02": ("error", "ESD 钳位电压超过下游耐压", "更换低 V_C 器件或增加前级隔离，按最坏 IEC 脉冲与芯片绝对最大值复核。"),
    "ESD03": ("warning", "ESD 器件离连接器过远", "把 ESD 阵列移到连接器入口，避免保护电流先流过高速信号走线。"),
    "BUS04": ("error", "I²C RC 上升时间超限", "按 t_r = 0.8473 × Rp × Cbus 计算，减小上拉、缩短走线或降低总线电容/速率。"),
    "BUS05": ("error", "RS485 偏置或终端裕量不足", "按 I = V/(Rhigh+Rterm+Rlow)、V_AB = I×Rterm 复算，核对空闲差分电压和电阻功耗。"),
    "BUS06": ("warning", "UART 边沿 RC 预算超限", "按 t_r ≈ 2.2 × Rseries × Cline 复核串阻、线缆电容和波特率，必要时调整驱动。"),
    "THERM01": ("error", "稳压器结温超出额定", "按 Tj = Ta + P_loss × RθJA 计算最坏结温，改善铜箔/散热或降低负载并复核额定值。"),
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

    def emit(code, refs, evidence, net="", patch=None, calculation=None):
        level, title, fix = RULES[code]
        findings.append(dict(code=code, level=level, title=title, refs=list(dict.fromkeys(refs)),
                             evidence=evidence, net=net, fix=fix,
                             patch=patch or {"review": refs, "action": fix},
                             **({"calculation": calculation} if calculation else {})))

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
                thermal_keys = ("ambient_c", "r_theta_ja_c_w", "tj_max_c")
                has_thermal_evidence = any(key in p for key in thermal_keys)
                if "current_a" in p:
                    loss = (vin - vout) * p["current_a"]
                    if loss > p.get("thermal_limit_w", float("inf")):
                        emit("PWR08", [ref], f"{loss:.3g} W > {p['thermal_limit_w']} W", net)
                else:
                    loss = None
                if has_thermal_evidence:
                    missing = [key for key in ("current_a", *thermal_keys) if key not in p]
                    if missing:
                        emit("THERM01", [ref], f"{ref} 缺少热校核参数：{', '.join(missing)}", net,
                             calculation={"formula": "P_loss=(Vin−Vout)×I; Tj=Ta+P_loss×RθJA",
                                          "missing": missing, "vin_v": vin, "vout_v": vout})
                    else:
                        tj = junction_temp_c(p["ambient_c"], loss, p["r_theta_ja_c_w"])
                        if tj > p["tj_max_c"]:
                            emit("THERM01", [ref],
                                 f"P_loss=(Vin−Vout)×I={loss:.3f} W；Tj={p['ambient_c']:g}+{loss:.3f}×{p['r_theta_ja_c_w']:g}={tj:.2f} °C > {p['tj_max_c']:g} °C",
                                 net, calculation={"formula": "P_loss=(Vin−Vout)×I; Tj=Ta+P_loss×RθJA",
                                                   "vin_v": vin, "vout_v": vout, "current_a": p["current_a"],
                                                   "loss_w": loss, "ambient_c": p["ambient_c"],
                                                   "r_theta_ja_c_w": p["r_theta_ja_c_w"], "tj_c": tj,
                                                   "tj_max_c": p["tj_max_c"]})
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
                thermal_keys = ("ambient_c", "r_theta_ja_c_w", "tj_max_c")
                has_thermal_evidence = any(key in p for key in thermal_keys)
                if "current_a" in p:
                    current = p["current_a"]
                    loss = vout * current * (1.0 / eta - 1.0)
                    if loss > p.get("thermal_limit_w", float("inf")):
                        emit("PWR08", [ref],
                             f"按 η={eta:.2f} 估算开关损耗 {loss:.3g} W > {p['thermal_limit_w']} W", net)
                else:
                    current = None
                    loss = None
                if has_thermal_evidence:
                    missing = [key for key in ("current_a", *thermal_keys) if key not in p]
                    if missing:
                        emit("THERM01", [ref], f"{ref} 缺少热校核参数：{', '.join(missing)}", net,
                             calculation={"formula": "P_loss=Pout×(1/η−1); Tj=Ta+P_loss×RθJA",
                                          "missing": missing, "vout_v": vout, "efficiency": eta})
                    else:
                        tj = junction_temp_c(p["ambient_c"], loss, p["r_theta_ja_c_w"])
                        if tj > p["tj_max_c"]:
                            emit("THERM01", [ref],
                                 f"P_loss=Pout×(1/η−1)={loss:.3f} W；Tj={p['ambient_c']:g}+{loss:.3f}×{p['r_theta_ja_c_w']:g}={tj:.2f} °C > {p['tj_max_c']:g} °C",
                                 net, calculation={"formula": "P_loss=Pout×(1/η−1); Tj=Ta+P_loss×RθJA",
                                                   "vout_v": vout, "current_a": current, "efficiency": eta,
                                                   "loss_w": loss, "ambient_c": p["ambient_c"],
                                                   "r_theta_ja_c_w": p["r_theta_ja_c_w"], "tj_c": tj,
                                                   "tj_max_c": p["tj_max_c"]})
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

    # PR3 contracts are explicit evidence exported alongside the schematic.
    # They keep the new checks opt-in for older projects whose exports did not
    # contain impedance, ESD or worst-case thermal metadata.
    if board.get("usb_vbus_contract"):
        contract = board["usb_vbus_contract"]
        vbus_net = contract.get("net")
        connector = by_ref.get(contract.get("connector_ref", ""))
        if not vbus_net and connector:
            vbus_net = connector["pins"].get("VBUS")
        if not vbus_net:
            vbus_net = next((p["pins"].get("VBUS") for p in active if p["kind"] == "usbc"), "VBUS")
        tvs = by_ref.get(contract.get("tvs_ref", ""))
        if tvs is None:
            tvs = next((p for p in active if p["kind"] in ("tvs", "esd") and
                        vbus_net in p["pins"].values() and any(volts(n) == 0 for n in p["pins"].values())), None)
        if tvs is None:
            emit("USB05", [contract.get("connector_ref", "J?")],
                 f"{vbus_net} 未找到连接器侧 VBUS-GND TVS", vbus_net,
                 {"add": "VBUS TVS", "net": vbus_net})
        else:
            tvs_nets = set(tvs.get("pins", {}).values())
            grounded = any(volts(net) == 0 or str(net).upper() in GROUND for net in tvs_nets)
            valid_tvs_kind = tvs.get("kind") in ("tvs", "esd")
            if vbus_net not in tvs_nets or not grounded or not valid_tvs_kind:
                missing = []
                if vbus_net not in tvs_nets:
                    missing.append(f"VBUS={vbus_net}")
                if not grounded:
                    missing.append("有效参考地")
                if not valid_tvs_kind:
                    missing.append("TVS/ESD 器件类型")
                emit("USB05", [contract.get("connector_ref", "J?"), tvs["ref"]],
                     f"显式 TVS {tvs['ref']} 未实际连接 {'、'.join(missing)}", vbus_net,
                     {"ref": tvs["ref"], "vbus_net": vbus_net, "pins": tvs.get("pins", {})})
            else:
                normal = contract.get("normal_v", volts(vbus_net))
                downstream = contract.get("downstream_abs_max_v")
                vrwm = tvs.get("vrwm_v", contract.get("vrwm_v"))
                vc = tvs.get("vc_v", tvs.get("clamp_v", contract.get("vc_v")))
                if (vrwm is None or vc is None or normal is None or downstream is None or
                        vrwm + 1e-9 < normal or vc > downstream):
                    emit("USB06", [tvs["ref"]],
                         f"TVS {tvs['ref']}：V_RWM={vrwm!r} V，正常 VBUS={normal!r} V，V_C={vc!r} V，下游绝对最大={downstream!r} V",
                         vbus_net,
                         {"ref": tvs["ref"], "vrwm_v": vrwm, "vc_v": vc, "normal_v": normal,
                          "downstream_abs_max_v": downstream},
                         calculation={"formula": "V_RWM ≥ VBUS_normal；V_C ≤ downstream_abs_max",
                                      "vrwm_v": vrwm, "normal_v": normal, "vc_v": vc,
                                      "downstream_abs_max_v": downstream})

    surge = board.get("engineering", {}).get("surge_contract") if isinstance(board.get("engineering"), dict) else None
    if isinstance(surge, dict):
        tvs = by_ref.get(surge.get("tvs_ref", ""))
        downstream = surge.get("downstream_abs_max_v")
        vc = tvs.get("vc_v", tvs.get("clamp_v")) if tvs else surge.get("vc_v")
        if downstream is None or vc is None or vc > downstream:
            emit("PWR04", [surge.get("tvs_ref", "TVS")] + list(surge.get("downstream_refs", [])),
                 f"浪涌契约：V_C={vc!r} V，下游绝对最大={downstream!r} V",
                 surge.get("net", ""), {"tvs_ref": surge.get("tvs_ref"),
                                         "vc_v": vc, "downstream_abs_max_v": downstream,
                                         "downstream_refs": surge.get("downstream_refs", [])},
                 calculation={"formula": "V_C ≤ downstream_abs_max_v", "vc_v": vc,
                              "downstream_abs_max_v": downstream})

    for pair in board.get("differential_pairs", []):
        if not isinstance(pair, dict):
            continue
        pnet, nnet = pair.get("p_net", ""), pair.get("n_net", "")
        refs = list(pair.get("refs", []))
        refs.extend(nodes.get(pnet, set()))
        refs.extend(nodes.get(nnet, set()))
        refs = list(dict.fromkeys(refs)) or [pair.get("name", "diff-pair")]
        target = pair.get("target_ohm")
        tolerance = pair.get("tolerance_pct", 10)
        measured = pair.get("measured_ohm")
        if target is None or measured is None or not within(measured, target, tolerance):
            emit("DIFF01", refs,
                 f"{pair.get('name', '差分对')}：Zdiff={measured!r} Ω，目标 {target!r} Ω ± {tolerance:g}%",
                 f"{pnet}/{nnet}",
                 {"pair": pair.get("name", ""), "p_net": pnet, "n_net": nnet,
                  "target_ohm": target, "measured_ohm": measured, "tolerance_pct": tolerance},
                 calculation={"formula": "|Zmeasured−Ztarget| ≤ Ztarget×tolerance",
                              "target_ohm": target, "measured_ohm": measured,
                              "tolerance_pct": tolerance})
        return_path = pair.get("return_path")
        max_return = pair.get("max_return_distance_mm")
        distance = pair.get("return_distance_mm")
        if not return_path or distance is None or (max_return is not None and distance > max_return):
            emit("DIFF02", refs,
                 f"{pair.get('name', '差分对')}：参考回流={return_path or '未声明'}，跨参考面距离={distance!r} mm，允许≤{max_return!r} mm",
                 f"{pnet}/{nnet}",
                 {"return_path": return_path, "return_distance_mm": distance,
                  "max_return_distance_mm": max_return})
        series_refs = pair.get("series_refs", [])
        if series_refs and pair.get("series_ohm") is not None:
            expected = pair["series_ohm"]
            for sref in series_refs:
                part = by_ref.get(sref)
                actual = units(part.get("value", "")) if part else None
                if actual is None or abs(actual - expected) > pair.get("series_tolerance_ohm", 5):
                    emit("DIFF01", [sref] + refs,
                         f"串联阻值 {sref}={actual!r} Ω，目标 {expected:g} Ω",
                         f"{pnet}/{nnet}", {"ref": sref, "expected_ohm": expected, "actual_ohm": actual})

    for contract in board.get("esd_contracts", []):
        if not isinstance(contract, dict):
            continue
        protected_nets = set(contract.get("protected_nets", []))
        protector = by_ref.get(contract.get("protector_ref", ""))
        connector = by_ref.get(contract.get("connector_ref", ""))
        refs = [r for r in (contract.get("protector_ref"), contract.get("connector_ref")) if r]
        if protector:
            refs.append(protector["ref"])
        protector_nets = set(protector.get("pins", {}).values()) if protector else set()
        missing_nets = sorted(protected_nets - protector_nets)
        has_ground = bool(protector and any(volts(net) == 0 or str(net).upper() in GROUND
                                            for net in protector_nets))
        valid_protector_kind = bool(protector and protector.get("kind") in ("tvs", "esd"))
        if not protector or missing_nets or not has_ground or not valid_protector_kind:
            details = []
            if missing_nets:
                details.append("缺保护网络=" + ",".join(missing_nets))
            if protector and not has_ground:
                details.append("未连接有效参考地")
            if protector and not valid_protector_kind:
                details.append("保护器件类型不是 TVS/ESD")
            emit("ESD01", refs or [contract.get("name", "interface")],
                 f"{contract.get('name', '接口')}：" + ("；".join(details) or "未找到 ESD 阵列"),
                 ",".join(sorted(protected_nets)), {"protected_nets": sorted(protected_nets),
                                                    "missing_nets": missing_nets,
                                                    "grounded": has_ground})
            continue
        normal = contract.get("normal_v")
        downstream = contract.get("downstream_abs_max_v")
        vrwm = protector.get("vrwm_v", contract.get("vrwm_v"))
        vc = protector.get("vc_v", protector.get("clamp_v", contract.get("vc_v")))
        if (vrwm is None or vc is None or normal is None or downstream is None or
                vrwm + 1e-9 < normal or vc > downstream):
            emit("ESD02", refs, f"{protector['ref']}：V_RWM={vrwm!r} V，V_C={vc!r} V，下游绝对最大={downstream!r} V",
                 ",".join(sorted(protected_nets)), {"ref": protector["ref"], "vrwm_v": vrwm,
                  "vc_v": vc, "downstream_abs_max_v": downstream},
                 calculation={"formula": "V_RWM ≥ Vsignal_normal；V_C ≤ downstream_abs_max",
                              "vrwm_v": vrwm, "vc_v": vc, "normal_v": normal,
                              "downstream_abs_max_v": downstream})
        connector_position = connector.get("position") if connector else None
        protector_position = protector.get("position") if protector else None
        cpl_distance = None
        if (isinstance(connector_position, dict) and isinstance(protector_position, dict) and
                all(isinstance(position.get(axis), (int, float)) and
                    not isinstance(position.get(axis), bool) for position in (connector_position, protector_position)
                    for axis in ("x", "y"))):
            cpl_distance = dist((connector_position["x"], connector_position["y"]),
                                (protector_position["x"], protector_position["y"]))
        hand_distance = contract.get("distance_mm", protector.get("distance_mm"))
        distance = cpl_distance if hand_distance is None else hand_distance
        max_distance = contract.get("max_distance_mm", 10)
        contradictory = (cpl_distance is not None and hand_distance is not None and
                         abs(hand_distance - cpl_distance) > max(1.0, 0.2 * max(hand_distance, cpl_distance)))
        if distance is None or distance > max_distance or contradictory or (
                cpl_distance is not None and cpl_distance > max_distance):
            reason = f"{protector['ref']} 到连接器 {contract.get('connector_ref', '?')}：有效距离 {distance!r} mm，允许≤{max_distance:g} mm"
            if cpl_distance is not None:
                reason += f"；CPL 实距 {cpl_distance:.3f} mm"
            if contradictory:
                reason += f"；手填 {hand_distance:.3f} mm 与 CPL 实距矛盾"
            emit("ESD03", refs, reason, ",".join(sorted(protected_nets)),
                 {"distance_mm": distance, "hand_distance_mm": hand_distance,
                  "cpl_distance_mm": cpl_distance, "max_distance_mm": max_distance})

    for contract in board.get("bus_contracts", []):
        if not isinstance(contract, dict):
            continue
        kind = str(contract.get("kind", "")).lower()
        refs = [r for r in (contract.get("controller_ref"), contract.get("termination_ref"),
                            contract.get("bias_high_ref"), contract.get("bias_low_ref"),
                            contract.get("series_ref")) if r]
        if kind == "i2c":
            net_list = contract.get("nets") or ([contract["net"]] if contract.get("net") else [])
            for net in net_list:
                pulls = links(net, "resistor", False)
                pull_values = [units(p[0]["value"]) for p in pulls]
                invalid_pull = bool(pulls) and (any(value is None or value <= 0 for value in pull_values))
                if invalid_pull:
                    emit("BUS04", refs + [p[0]["ref"] for p in pulls],
                         f"{net} 实际上拉阻值不可解析或非正值：{pull_values!r} Ω，拒绝回退到契约 Rp",
                         net, {"net": net, "pull_values_ohm": pull_values, "pull_refs": [p[0]["ref"] for p in pulls]})
                    continue
                rp = equivalent(pull_values) if pulls else contract.get("pullup_ohm")
                cap_pf = contract.get("cap_pf", contract.get("bus_cap_pf"))
                limit = contract.get("max_rise_time_ns")
                if rp is None or cap_pf is None or limit is None:
                    emit("BUS04", refs or list(nodes.get(net, [])), f"{net} 缺 Rp、Cbus 或最大上升时间证据", net)
                    continue
                rise = rc_rise_time_ns(rp, cap_pf)
                if rise > limit:
                    emit("BUS04", refs + list(nodes.get(net, [])),
                         f"{net}：t_r=0.8473×{rp:.3g}Ω×{cap_pf:.3g}pF×1e−3={rise:.2f} ns > {limit:g} ns", net,
                         {"net": net, "rp_ohm": rp, "cap_pf": cap_pf, "rise_time_ns": rise,
                          "max_rise_time_ns": limit},
                         calculation={"formula": "t_r=0.8473×Rp×Cbus", "rp_ohm": rp,
                                      "cap_pf": cap_pf, "rise_time_ns": rise, "max_rise_time_ns": limit})
        elif kind == "rs485":
            high = contract.get("bias_high_ohm")
            low = contract.get("bias_low_ohm")
            term = contract.get("termination_ohm")
            for field, ref_key in (("bias_high_ohm", "bias_high_ref"), ("bias_low_ohm", "bias_low_ref"), ("termination_ohm", "termination_ref")):
                if contract.get(field) is None and contract.get(ref_key) in by_ref:
                    value = units(by_ref[contract[ref_key]].get("value", ""))
                    if field == "bias_high_ohm": high = value
                    elif field == "bias_low_ohm": low = value
                    else: term = value
            vcc = contract.get("vcc_v")
            if None in (vcc, high, low, term):
                emit("BUS05", refs or [contract.get("name", "RS485")], "RS485 缺 VCC、偏置或终端阻值证据", contract.get("a_net", "A"))
                continue
            calc = rs485_bias(vcc, high, term, low)
            if not calc.get("valid", False):
                emit("BUS05", refs or [contract.get("name", "RS485")],
                     f"RS485 参数无效：{calc.get('warning', '无法计算')}", contract.get("a_net", "A"),
                     {"values": calc.get("values", {}), "warning": calc.get("warning")},
                     calculation={"formula": "I=V/(Rhigh+Rterm+Rlow); P=I²R",
                                  "vcc_v": vcc, "bias_high_ohm": high, "termination_ohm": term,
                                  "bias_low_ohm": low, "warning": calc.get("warning")})
                continue
            current_limit = contract.get("max_bias_current_ma")
            min_diff = contract.get("min_idle_diff_v", 0)
            rating = contract.get("rating_w")
            ok = ((current_limit is None or calc["current_ma"] <= current_limit) and
                  calc["idle_diff_v"] >= min_diff and
                  (rating is None or (calc["bias_power_w"] <= rating and
                                      calc["termination_power_w"] <= rating and
                                      calc["low_bias_power_w"] <= rating)))
            if not ok:
                current_limit_text = "未声明" if current_limit is None else f"{current_limit:g}"
                rating_text = "未声明" if rating is None else f"{rating:g}"
                emit("BUS05", refs or [contract.get("name", "RS485")],
                     f"I={calc['current_ma']:.3f} mA（上限 {current_limit_text}），V_AB={calc['idle_diff_v']:.3f} V（下限 {min_diff:g}），P_high={calc['bias_power_w']:.4f} W，P_term={calc['termination_power_w']:.4f} W，P_low={calc['low_bias_power_w']:.4f} W（额定 {rating_text} W）",
                     contract.get("a_net", "A"), {"current_ma": calc["current_ma"], "idle_diff_v": calc["idle_diff_v"],
                      "bias_power_w": calc["bias_power_w"], "termination_power_w": calc["termination_power_w"],
                      "low_bias_power_w": calc["low_bias_power_w"]},
                     calculation={"formula": "I=V/(Rhigh+Rterm+Rlow); V_AB=I×Rterm; P=I²R",
                                  "vcc_v": vcc, "bias_high_ohm": high, "termination_ohm": term,
                                  "bias_low_ohm": low, **calc, "max_bias_current_ma": current_limit,
                                  "min_idle_diff_v": min_diff, "rating_w": rating})
        elif kind == "uart":
            series = contract.get("series_ohm")
            if series is None and contract.get("series_ref") in by_ref:
                series = units(by_ref[contract["series_ref"]].get("value", ""))
            cap_pf, limit = contract.get("cap_pf", contract.get("line_cap_pf")), contract.get("max_rise_time_ns")
            if series is None or cap_pf is None or limit is None:
                emit("BUS06", refs or [contract.get("name", "UART")], "UART 缺串阻、线电容或最大边沿证据", contract.get("net", "UART"))
                continue
            rise = uart_rise_time_ns(series, cap_pf)
            if rise > limit:
                emit("BUS06", refs or [contract.get("name", "UART")],
                     f"t_r=2.2×{series:.3g}Ω×{cap_pf:.3g}pF×1e−3={rise:.2f} ns > {limit:g} ns",
                     contract.get("net", "UART"), {"series_ohm": series, "cap_pf": cap_pf,
                      "rise_time_ns": rise, "max_rise_time_ns": limit},
                     calculation={"formula": "t_r≈2.2×Rseries×Cline", "series_ohm": series,
                                  "cap_pf": cap_pf, "rise_time_ns": rise, "max_rise_time_ns": limit})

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
