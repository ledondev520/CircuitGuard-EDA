"""Read one line per pin, grouped BOMs and centroid tables. No spreadsheet execution."""
import csv
import io
import math
import re


def key(s):
    return re.sub(r'[\s_#()（）.-]', '', s).lower()


ALIASES = {
    "ref": "Designator|Designators|RefDes|Reference|位号|器件位号|元件位号",
    "value": "Value|Comment|器件名|名称|参数|值|标称值|元件值|Name|Manufacturer Part",
    "footprint": "FootprintName|Footprint|Package|封装|封装名|封装名称",
    "lcsc": "LCSC Part #|Supplier Part|立创商城编号|立创编号|商品编号|供应商编号|LCSC|JLCPCB Part #",
    "library": "JLCPCB Part Class|Library|库类型|物料类型",
    "qty": "Quantity|Qty|数量|用量",
    "x": "Mid X|Center X|X|X坐标|中心X|中心X(mm)|Mid X(mm)",
    "y": "Mid Y|Center Y|Y|Y坐标|中心Y|中心Y(mm)|Mid Y(mm)",
    "side": "Layer|Side|层|层别|贴装层",
    "rotation": "Rotation|Angle|角度|旋转角度|旋转",
    "pin": "Pin Name|Pin|Pin Number|引脚名|引脚|管脚|引脚编号",
    "net": "Net Name|Net|网络名|网络|网络名称",
    "nodes": "Nodes|Node|网络节点|节点|Pins",
    "kind": "Kind|类型",
    "rated_v": "Voltage Rated|Rated Voltage|额定电压|耐压",
    "mount": "Mount|贴装|装配|Add into BOM",
    "dnp": "DNP|不贴装",
}


def fields(raw):
    row = {key(k): str(v).strip() for k, v in raw.items() if k and v is not None}
    return {field: next(row[key(k)] for k in aliases.split('|') if row.get(key(k)))
            for field, aliases in ALIASES.items() if any(row.get(key(k)) for k in aliases.split('|'))}


def metadata(row):
    part = {k: row[k] for k in ("ref", "value", "lcsc", "kind", "footprint", "library") if k in row}
    if "rated_v" in row:
        voltage = re.fullmatch(r'(\d+(?:\.\d+)?)\s*[vV]?', row["rated_v"])
        if voltage:
            part["rated_v"] = float(voltage[1])
    if row.get("dnp", "").lower() in ("yes", "true", "1", "是", "dnp") or row.get(
            "mount", "").lower() in ("no", "否", "0", "false", "dnp", "不贴"):
        part["dnp"] = True
    return part


def read_csv(data):
    if isinstance(data, bytes):
        try:
            data = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            data = data.decode("gb18030")
    if not isinstance(data, str) or not data.strip():
        raise ValueError("CSV 为空")
    data = data.lstrip("\ufeff").strip()
    header = data.splitlines()[0]
    delim = max(",;\t", key=header.count)
    try:
        reader = csv.DictReader(io.StringIO(data), delimiter=delim, strict=True)
        if not reader.fieldnames or len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError("CSV 表头重复")
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"CSV 第 {reader.line_num} 行列数不符，请给合并位号加双引号")
            yield fields(row)
        if reader.line_num < 2:
            raise ValueError("CSV 无数据行")
    except csv.Error as exc:
        raise ValueError("CSV 格式错误") from exc


def bom(data):
    seen = set()
    for row in read_csv(data):
        refs = re.split(r'[,，、;；\s]+', row.get("ref", ""))
        if not refs[0] or not any(k in row for k in ("value", "lcsc", "footprint")):
            raise ValueError("BOM 缺位号或器件字段")
        if "qty" in row and int(row["qty"]) != len(refs):
            raise ValueError(f"{refs[0]} 数量与位号数不符")
        for ref in refs:
            if ref.upper() in seen:
                raise ValueError(f"BOM 重复位号 {ref}")
            seen.add(ref.upper())
            yield dict(metadata(row), ref=ref)


def coordinate(s):
    match = re.fullmatch(r'([+-]?(?:\d+\.?\d*|\.\d+))\s*(mm|mil|°)?', s, re.I)
    if not match or not math.isfinite(float(match[1])):
        raise ValueError("坐标或角度无效")
    return float(match[1]) * (0.0254 if (match[2] or "").lower() == "mil" else 1)


def cpl(data):
    seen = set()
    for row in read_csv(data):
        if not all(k in row for k in ("ref", "x", "y", "side", "rotation")):
            raise ValueError("CPL 缺位号、中心坐标、层或角度")
        ref = row["ref"].upper()
        if ref in seen:
            raise ValueError(f"CPL 重复位号 {ref}")
        seen.add(ref)
        side = row["side"].lower().replace("layer", "").strip()
        if side not in ("top", "bottom", "t", "b", "顶层", "底层"):
            raise ValueError("CPL 未知层")
        position = {k: coordinate(row[k]) for k in ("x", "y", "rotation")}
        position["side"] = "Top" if side in ("top", "t", "顶层") else "Bottom"
        yield ref, position


def net_csv(data):
    for row in read_csv(data):
        if "net" not in row:
            raise ValueError("缺网络名")
        if "nodes" in row:
            for node in re.split(r'[,，;；\s]+', row["nodes"]):
                match = re.fullmatch(r'([A-Za-z]+\d+[A-Za-z]*)[.:-](.+)', node)
                if not match:
                    raise ValueError(f"网络节点格式错误 {node}")
                yield match[1], match[2], row["net"]
        elif "pin" in row and "ref" in row:
            yield row["ref"], row["pin"], row["net"]
        else:
            raise ValueError("缺位号与引脚或网络节点")


def enet(data):
    if not isinstance(data, dict) or not isinstance(data.get("components"), dict):
        raise ValueError("需要 EasyEDA Pro .enet components 对象")
    for item in data["components"].values():
        if not isinstance(item, dict) or not isinstance(item.get("props"), dict):
            raise ValueError("无效 enet 元件")
        props = item["props"]
        part = metadata(fields(props))
        if props.get("Footprint") and not props.get("FootprintName"):
            part["footprint"] = props.get("Supplier Footprint", "")
        if not part.get("value") or part["value"].startswith("="):
            part["value"] = props.get("Manufacturer Part") or props.get("DeviceName", "")
        pins = {}
        pin_map = item.get("pinInfoMap", item.get("pins"))
        if not isinstance(pin_map, dict):
            raise ValueError("缺 pinInfoMap 引脚表")
        for number, pin in pin_map.items():
            if not isinstance(pin, dict) or "net" not in pin:
                raise ValueError("enet 引脚缺 net")
            label = str(pin.get("name") or number).upper()
            if label in pins:
                label += "#" + str(number)
            pins[label] = pin["net"]
        yield dict(part, pins=pins)
