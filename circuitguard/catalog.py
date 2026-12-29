"""Offline JLCPCB material screening data.

The catalog deliberately separates records whose LCSC listing was inspected for
this repository snapshot from engineering-family candidates.  Candidates never
carry invented C numbers and are never eligible for an automatic substitution.
They are useful when a reviewer wants a repeatable checklist before looking up
the current JLCPCB listing and the manufacturer's datasheet.
"""

from itertools import product


def _record(key, kind, value, package, family, *, lcsc=None, library="",
            verification="manual_review", source="engineering-family-screen",
            basis="按器件标称值、封装和常见工作范围初筛",
            boundary="必须复核耐压、功率、温度、封装尺寸、引脚和实际库存"):
    return {
        "key": key,
        "kind": kind,
        "value": value,
        "package": package,
        "family": family,
        "lcsc": lcsc,
        "library": library,
        "verification": verification,
        "source": source,
        "parameter_basis": basis,
        "safety_boundary": boundary,
        "automatic_substitution": False,
    }


# These are the 19 snapshot rows already used by v1.  Each C number is linked
# in docs/SOURCES.md.  Only the three rows with ``target`` are priced swaps.
VERIFIED = [
    _record("C25744", "resistor", "10k", "0402", "basic-resistor", lcsc="C25744", library="basic", verification="verified_snapshot", source="docs/SOURCES.md", basis="JLCPCB listing snapshot, 1% 62.5mW 50V", boundary="仅同值、同封装、功率不低于原件且耐压有余量时可人工确认"),
    _record("C25076", "resistor", "100", "0402", "basic-resistor", lcsc="C25076", library="basic", verification="verified_snapshot", source="docs/SOURCES.md", basis="JLCPCB listing snapshot, 1% 62.5mW 50V", boundary="不得用于精密、脉冲或安全关键电阻替换"),
    _record("C25804", "resistor", "10k", "0603", "basic-resistor", lcsc="C25804", library="basic", verification="verified_snapshot", source="docs/SOURCES.md", basis="JLCPCB listing snapshot, 1% 100mW 75V", boundary="阻值、精度、功率、耐压、温漂和焊盘均需一致"),
    _record("C23162", "resistor", "4.7k", "0603", "basic-resistor", lcsc="C23162", library="basic", verification="verified_snapshot", source="docs/SOURCES.md", basis="JLCPCB listing snapshot, 1% 100mW 75V", boundary="I2C/USB 等功能阻值需按手册和实测波形复核"),
    _record("C23186", "resistor", "5.1k", "0603", "basic-resistor", lcsc="C23186", library="basic", verification="verified_snapshot", source="docs/SOURCES.md", basis="JLCPCB listing snapshot, 1% 100mW 75V", boundary="USB-C Rd 必须逐路独立，不能跨接口直接替换"),
    _record("C23138", "resistor", "330", "0603", "basic-resistor", lcsc="C23138", library="basic", verification="verified_snapshot", source="docs/SOURCES.md", basis="JLCPCB listing snapshot, 1% 100mW 75V", boundary="LED 峰值电流和脉冲功耗必须另算"),
    _record("C22962", "resistor", "220", "0603", "basic-resistor", lcsc="C22962", library="basic", verification="verified_snapshot", source="docs/SOURCES.md", basis="JLCPCB listing snapshot, 1% 100mW 75V", boundary="不能据此替换采样、分压或安全间距相关电阻"),
    _record("C1525", "capacitor", "100nF", "0402", "basic-ceramic", lcsc="C1525", library="basic", verification="verified_snapshot", source="docs/SOURCES.md", basis="JLCPCB listing snapshot, X7R 10% 16V", boundary="旁路位置仍需按回路、直流偏压和温度复核"),
    _record("C15195", "capacitor", "10nF", "0402", "basic-ceramic", lcsc="C15195", library="basic", verification="verified_snapshot", source="docs/SOURCES.md", basis="JLCPCB listing snapshot, X7R 10% 50V", boundary="滤波截止频率和介质损耗不得仅按标称值判断"),
    _record("C14663", "capacitor", "100nF", "0603", "basic-ceramic", lcsc="C14663", library="basic", verification="verified_snapshot", source="docs/SOURCES.md", basis="JLCPCB listing snapshot, X7R 10% 50V", boundary="必须确认直流偏压后有效容量仍满足手册要求"),
    _record("C6186", "ldo", "AMS1117-3.3", "SOT-223", "linear-regulator", lcsc="C6186", library="basic", verification="verified_snapshot", source="docs/SOURCES.md", basis="JLCPCB listing snapshot, 15V input family", boundary="输入上限、压差、耗散、热铜和稳定电容必须分别复核"),
    _record("C8678", "diode", "SS34", "SMA", "schottky", lcsc="C8678", library="basic", verification="verified_snapshot", source="docs/SOURCES.md", basis="JLCPCB listing snapshot, 3A 40V family", boundary="反向耐压、正向压降、峰值电流和热阻必须满足实际工况"),
    _record("C8545", "mosfet", "2N7002", "SOT-23", "n-mos", lcsc="C8545", library="basic", verification="verified_snapshot", source="docs/SOURCES.md", basis="JLCPCB listing snapshot, 60V small-signal family", boundary="VGS、RDS(on)、栅极电荷、体二极管和引脚必须核对"),
    _record("C84681", "uart", "CH340C", "SOP-16", "usb-uart", lcsc="C84681", library="extended", verification="verified_snapshot", source="docs/SOURCES.md", basis="JLCPCB listing snapshot, USB UART", boundary="不能与 SOP-8 CH340N 互换，必须核对引脚和封装"),
    _record("C2977777", "uart", "CH340N", "SOP-8", "usb-uart", lcsc="C2977777", library="extended", verification="verified_snapshot", source="docs/SOURCES.md", basis="JLCPCB listing snapshot, USB UART", boundary="只能在引脚、封装和驱动支持均一致时人工确认"),
    _record("C84620", "diode", "1N5819", "DO-41", "schottky", lcsc="C84620", library="extended", verification="verified_snapshot", source="docs/SOURCES.md", basis="JLCPCB listing snapshot, THT 1A 40V", boundary="DO-41 为插件封装，不能替代 SMA/SMT 料而不改工艺"),
    _record("C98220", "resistor", "10k", "0603", "extended-resistor", lcsc="C98220", library="extended", verification="verified_snapshot", source="docs/SOURCES.md", basis="JLCPCB listing snapshot, 1% 100mW 75V", boundary="仅在整单所有同号位号均满足基础库边界时替换",),
    _record("C99782", "resistor", "4.7k", "0603", "extended-resistor", lcsc="C99782", library="extended", verification="verified_snapshot", source="docs/SOURCES.md", basis="JLCPCB listing snapshot, 1% 100mW 75V", boundary="I2C 上拉需重算等效阻值、总线电容和灌电流"),
    _record("C77055", "capacitor", "100nF", "0603", "extended-ceramic", lcsc="C77055", library="extended", verification="verified_snapshot", source="docs/SOURCES.md", basis="JLCPCB listing snapshot, X7R 10% 50V", boundary="必须确认有效容量、ESR、偏压和稳定性后替换"),
]

VERIFIED[16]["target"] = "C25804"
VERIFIED[17]["target"] = "C23162"
VERIFIED[18]["target"] = "C14663"
for _row in VERIFIED[16:]:
    _row["automatic_substitution"] = True


_RESISTOR_VALUES = ("0R", "10R", "22R", "47R", "100R", "220R", "330R", "470R",
                    "1k", "2.2k", "4.7k", "5.1k", "10k", "22k", "47k", "100k", "1M")
_CAPACITOR_VALUES = ("1pF", "10pF", "22pF", "47pF", "100pF", "1nF", "10nF", "100nF",
                     "1uF", "2.2uF", "4.7uF", "10uF")


def _family_candidates():
    rows = []
    for value, package in product(_RESISTOR_VALUES, ("0402", "0603", "0805")):
        rows.append(_record(f"R-{package}-{value}", "resistor", value, package,
                            "basic-resistor-candidate", basis="E24/E96 阻值、英制封装和常见贴装功率筛选",
                            boundary="候选无已核验 C 编号，不得自动替换；复核精度、功率、耐压、温漂和焊盘"))
    for value, package in product(_CAPACITOR_VALUES, ("0402", "0603", "0805")):
        rows.append(_record(f"C-{package}-{value}", "capacitor", value, package,
                            "basic-ceramic-candidate", basis="常用 MLCC 标称值、英制封装和 X7R/X5R 应用范围筛选",
                            boundary="候选无已核验 C 编号；复核介质、偏压有效容量、耐压、纹波、温度和焊盘"))
    rows.extend([
        _record("ESD-USB-5V", "esd", "USB ESD 5V", "SOD-523", "usb-esd-candidate", basis="USB 低电容 ESD 应用的工作电压与封装筛选", boundary="必须核对 VRWM、钳位电压、结电容、IEC 等级和通道引脚"),
        _record("ESD-USB-5V-ARRAY", "esd", "USB ESD 5V 2-line", "SOT-23-6", "usb-esd-candidate", basis="双路 USB 数据线 ESD 阵列应用筛选", boundary="必须核对通道映射、泄漏和高速信号电容"),
        _record("TVS-24V-600W", "tvs", "24V TVS 600W", "SMBJ", "power-tvs-candidate", basis="24V 电源浪涌保护等级的工程筛选", boundary="必须按实际浪涌波形核对 VRWM、VC、IPP、热和 PCB 间距"),
        _record("TVS-CAN-BUS", "tvs", "CAN bus TVS", "SOT-23", "can-tvs-candidate", basis="CAN 总线双向钳位应用筛选", boundary="必须核对差分电容、对称性、IEC 61000-4-2 和总线速率"),
        _record("TVS-RS485", "tvs", "RS485 TVS", "SOT-23-6", "rs485-tvs-candidate", basis="RS485 A/B 双线保护应用筛选", boundary="必须核对 A/B 通道映射、钳位电压和共模范围"),
        _record("TVS-VBUS-20V", "tvs", "VBUS 20V TVS", "SMA", "power-tvs-candidate", basis="USB-PD 20V VBUS 瞬态保护筛选", boundary="不得以额定电压代替 PD 20V 瞬态和热设计校核"),
        _record("TVS-SM712", "tvs", "SM712", "SOT-23-3", "can-tvs-candidate", basis="Semtech SM712 官方数据手册与差分总线保护应用", boundary="SM712 面向非对称 RS485 保护，CAN 使用必须重新核对工作电压、引脚和 EMC"),
    ])
    for value, package, boundary in (
        ("AMS1117-3.3", "SOT-223", "核对输入上限、压差、热阻、稳定电容和散热铜"),
        ("AMS1117-5.0", "SOT-223", "核对 5V 输出精度、压差、热和输入瞬态"),
        ("ME6211-3.3", "SOT-23-5", "核对低功耗、输出电容 ESR、压差和封装引脚"),
        ("ME6211-1.8", "SOT-23-5", "核对输出电压、负载瞬态和有效电容"),
        ("RT9013-33GB", "SOT-23-5", "核对输入上限、使能逻辑、压差和稳定性"),
        ("AP2112K-3.3", "SOT-23-5", "核对 600mA 负载、热、压差和输入输出电容"),
    ):
        rows.append(_record(f"LDO-{value}", "ldo", value, package, "ldo-candidate", basis="常见 LDO 家族和封装的工程筛选", boundary=boundary + "；候选无已核验 C 编号，不得自动替换"))
    for value, package, boundary in (
        ("SS14", "SMA", "核对 1A/40V 等级、正向压降和热阻"),
        ("SS24", "SMA", "核对 2A/40V 等级、峰值电流和热阻"),
        ("SS34", "SMA", "核对 3A/40V 等级、正向压降和热阻"),
        ("1N4148W", "SOD-123", "核对反向耐压、脉冲电流和开关速度"),
        ("1N5819", "SOD-123", "核对 1A/40V 与封装，不得替代 DO-41 工艺而不复核"),
        ("ES1J", "SMA", "核对 600V、反向恢复和浪涌电流"),
        ("UF4007", "DO-41", "核对插件工艺、反向恢复和浪涌电流"),
        ("B5819W", "SOD-123", "核对肖特基漏电、耐压和封装引脚"),
    ):
        rows.append(_record(f"D-{value}-{package}", "diode", value, package, "diode-candidate", basis="常见肖特基/快恢复二极管族和封装筛选", boundary=boundary + "；候选无已核验 C 编号，不得自动替换"))
    rows.extend([
        _record("BUCK-TPS5430DDAR", "buck", "TPS5430DDAR", "SOIC-8-EP", "buck-candidate", basis="TI TPS5430 官方数据手册，5.5–36V 输入、1.221V 反馈基准、异步 Buck", boundary="必须按效率、续流肖特基、自举电容、开关频率、功率电感、散热焊盘和瞬态复核；候选无已核验 C 编号"),
        _record("BUCK-TPS54331DR", "buck", "TPS54331DR", "SOIC-8", "buck-candidate", basis="TI TPS54331 官方数据手册，3.5–28V 输入、0.8V 反馈基准", boundary="24V 母线需留瞬态余量，核对绝对最大值、UVLO、效率和热；候选无已核验 C 编号"),
        _record("ISO-B0505S-1WR3", "isolated_power", "B0505S-1WR3", "SIP-7", "isolated-power-candidate", basis="Mornsun B_S-1WR3 数据手册与嘉立创条目，5V→5V 1W 隔离模块", boundary="核对最小负载、输入输出去耦、隔离间距、温升和 1W 负载余量；候选无已核验 C 编号"),
    ])
    for value, package, boundary in (
        ("SN65HVD230", "SOIC-8", "核对 3.3V 供电、总线共模、ESD 和引脚"),
        ("TJA1050", "SOIC-8", "核对 5V 供电、待机脚、斜率和总线共模"),
        ("MCP2562", "SOIC-8", "核对 CAN FD 速率、VIO、终端和总线保护"),
        ("MAX3485ESA", "SOIC-8", "核对 3.3V RS485、焊盘、DE/RE 逻辑和热"),
        ("SP3485", "SOIC-8", "核对 3.3V RS485、ESD、共模和引脚"),
        ("MAX485", "SOIC-8", "核对 5V RS485、电平、终端和引脚"),
        ("CH340C", "SOP-16", "核对 USB UART 引脚、晶振/内部时钟和驱动"),
        ("CH340N", "SOP-8", "核对 USB UART 引脚、封装和驱动"),
        ("USB-C-16PIN", "USB-C-16", "核对 CC、VBUS、地、外壳和制造封装"),
        ("USB-C-24PIN", "USB-C-24", "核对 USB2/USB3 引脚、CC、SBU 和机械尺寸"),
    ):
        rows.append(_record(f"IF-{value}", "interface", value, package, "interface-candidate", basis="常见 USB/I2C/CAN/RS485 器件族和封装筛选", boundary=boundary + "；候选无已核验 C 编号，不得自动替换"))
    for value, package, boundary in (
        ("2N7002", "SOT-23", "核对 VDS、VGS、RDS(on)、栅电荷和引脚"),
        ("AO3400A", "SOT-23", "核对低压大电流 MOS 的 VDS、RDS(on) 和热"),
        ("SI2302", "SOT-23", "核对 VDS、门限、RDS(on) 和体二极管"),
        ("BSS138", "SOT-23", "核对电平转换方向、门限和漏电"),
        ("MMBT3904", "SOT-23", "核对 BJT 电流增益、饱和压降和引脚"),
        ("MMBT3906", "SOT-23", "核对 PNP 极性、电流增益和引脚"),
        ("BC847", "SOT-23", "核对 BJT 额定电压、增益分档和引脚"),
        ("BC857", "SOT-23", "核对 PNP 额定电压、增益分档和引脚"),
        ("PMOS-30V", "SOT-23", "核对反接保护的 VDS、RDS(on)、栅极驱动和体二极管"),
        ("NMOS-60V", "SOT-23", "核对电源开关的 VDS、RDS(on)、栅极电荷和热"),
    ):
        rows.append(_record(f"Q-{value}", "transistor", value, package, "mos-bjt-candidate", basis="通用 N-MOS/P-MOS/BJT 家族与 SOT-23 封装筛选", boundary=boundary + "；候选无已核验 C 编号，不得自动替换"))
    return rows


MATERIALS = VERIFIED + _family_candidates()


def material_summary():
    """Return a stable, JSON-safe catalog summary for reports and tests."""
    verified = sum(row["verification"] == "verified_snapshot" for row in MATERIALS)
    candidates = len(MATERIALS) - verified
    return {"total": len(MATERIALS), "verified_snapshot": verified,
            "manual_review_candidates": candidates,
            "automatic_substitution_rows": sum(row["automatic_substitution"] for row in MATERIALS)}


def material_rows():
    return [dict(row) for row in MATERIALS]
