"""The five side-effect-free tool handlers, independent of JSON-RPC."""
from .rules import RULES, audit
from .examples import FILES, example
from .reports import report

TOOLS = {
    "audit_schematic": "审查网表、BOM 和 CPL，返回逐项证据、位号及修复建议。",
    "optimize_jlcpcb_bom": "按不同扩展库料号计算可节省换料费和料种缩减率。",
    "check_usbc_power_tree": "查看 USB-C CC、供电、稳压器和电容风险。",
    "generate_review_report": "生成 Markdown、HTML 审图报告或候选优化 BOM CSV 文本。",
    "list_rules": "列出检查项目、级别与修复说明。",
}


def schema(name):
    props = {
        "example": {"type": "string", "enum": list(FILES)},
        "board": {"type": "object", "description": "title, rails (net:V), components [{ref,kind,value,footprint,lcsc,pins:{pin:net}}]"},
        "enet": {"type": "object", "description": "EasyEDA Pro v2 .enet JSON 对象"},
        **{field: {"type": "string", "description": "原始 CSV 全文，不接受文件路径"}
           for field in ("bom_csv", "cpl_csv", "netlist_csv")},
        "fee": {"type": "number", "minimum": 0, "description": "人民币元/款，最多两位小数"},
    }
    if name == "generate_review_report":
        props["format"] = {"type": "string", "enum": ["md","html","csv"], "default":"md"}
    return {"type": "object", "properties": {} if name == "list_rules" else props,
            "additionalProperties": False}


def review(arguments):
    args = arguments.copy()
    if "example" in args:
        key = args.pop("example")
        if args.keys() - {"fee"}:
            raise ValueError("示例不能混合外部工程")
        args["board"] = example(key)
    return audit(args)


def invoke(name, arguments):
    if not isinstance(arguments, dict) or arguments.keys() - schema(name)["properties"].keys():
        raise ValueError("工具参数不符")
    args = arguments.copy()
    if name == "list_rules":
        return {"rules": [dict(code=k,level=v[0],title=v[1],fix=v[2]) for k,v in RULES.items()]}
    fmt = args.pop("format", "md")
    result = review(args)
    if name == "audit_schematic":
        return result
    if name == "optimize_jlcpcb_bom":
        return result["cost"]
    if name == "generate_review_report":
        return {"format": fmt, "text": report(result, fmt)}
    if name == "check_usbc_power_tree":
        return {"rails": result["board"]["rails"], "wired": result["wired"],
                "findings": [f for f in result["findings"] if f["code"].startswith(("USB","PWR","CAP"))]}
    raise ValueError("未知工具")
