"""Portable offline review artifacts. Escape all imported fields."""
import html
import json
import re
from .bom_optimizer import bom_comparison, csv_bom

LEVEL = {"error": "高危", "warning": "提醒", "saving": "降本", "info": "归并"}


def summary(result):
    c, b, n = result["cost"], result["board"], result["counts"]
    return [
        f"已提供引脚表 {result['wired']} / {len(b['components'])} 件 · {result['nets']} 个网络 · "
        f"高危 {n['error']} · 提醒 {n['warning']} · 降本 {n['saving']} · 归并 {n['info']}",
        f"候选换料费节省 ¥{c['saved']:.2f} = {len(c['swaps'])} 项 × ¥{c['fee']:.2f} / 项。"
        f"有效料号种类 {c['before']} → {c['after']}（减少 {c['reduction_pct']}%）。",
        f"离线物料目录 {c['catalog']['total']} 条，其中 {c['catalog']['verified_snapshot']} 条为本快照已核对记录，"
        f"{c['catalog']['manual_review_candidates']} 条仅作人工复核候选，不携带虚构料号。",
        "库别为离线快照，费用按单面单次换料假设，不含物料价差。请核实最新报价、库存及规格。",
        "仅对已给网络、额定值和坐标进行静态初筛。缺失数据不代表通过，不能替代原厂手册和上电验证。"
    ]


def items(result):
    for i, f in enumerate(result["findings"], 1):
        yield (f"{i}. {LEVEL[f['level']]} · {f['code']} · {f['title']}",
               " / ".join(f["refs"]) + (" · " + f["net"] if f["net"] else ""),
               f["evidence"], f["fix"], json.dumps(f["patch"], ensure_ascii=False, indent=2))


def report(result, fmt):
    title = "CircuitGuard-EDA · " + result["board"]["title"]
    if fmt == "csv":
        return csv_bom(result["board"], result["cost"])
    if fmt == "md":
        def md(s):
            return re.sub(r'([\\`*_[\]()|!#])', r'\\\1', html.escape(s, quote=False))
        lines = ["# " + md(title), *map(md, summary(result))]
        for heading, refs, evidence, fix, patch in items(result):
            lines.extend(["## " + md(heading), md(refs), md(evidence), md(fix),
                          "```json\n" + patch.replace("```", "\\u0060"*3) + "\n```"])
        comparison = bom_comparison(result["board"], result["cost"])
        lines.extend(["## BOM 前后对比", md(
            f"有效行 {comparison['summary']['active_lines']}，变更行 {comparison['summary']['changed_lines']}，"
            f"料号种类 {comparison['summary']['source_skus']} → {comparison['summary']['result_skus']}。" )])
        for item in comparison["items"]:
            if not item["changed"]:
                continue
            check = item["engineering_check"]
            lines.append(md(f"- {item['ref']} {item['before_lcsc']} → {item['after_lcsc']} · "
                            f"{check.get('status', '')} · {check.get('safety_boundary', '')}"))
        return "\n\n".join(lines) + "\n"
    if fmt != "html":
        raise ValueError("报告格式需为 md、html 或 csv")
    esc = html.escape
    lines = ['<!doctype html><html lang="zh-CN"><meta charset="utf-8">',
             '<meta name="viewport" content="width=device-width,initial-scale=1">',
             '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'">',
             f"<title>{esc(title)}</title>",
             "<style>body{font:16px/1.65 system-ui;max-width:900px;margin:auto;padding:4%;"
             "overflow-wrap:anywhere;color:#163630}h1{border-bottom:4px solid #b17c35}h2{font-size:1.2em}"
             "article{border-top:1px solid #9bbcb3;break-inside:avoid}pre{white-space:pre-wrap;"
             "padding:16px;background:#eff6f3}</style>", f"<body><h1>{esc(title)}</h1>"]
    lines.extend("<p>" + esc(s) + "</p>" for s in summary(result))
    for heading, refs, evidence, fix, patch in items(result):
        lines.append(f"<article><h2>{esc(heading)}</h2><b>{esc(refs)}</b><p>{esc(evidence)}</p>"
                     f"<p>{esc(fix)}</p><pre>{esc(patch)}</pre></article>")
    comparison = bom_comparison(result["board"], result["cost"])
    lines.append("<h2>BOM 前后对比</h2><ul>" + "".join(
        f"<li>{esc(item['ref'])} {esc(item['before_lcsc'])} → {esc(item['after_lcsc'])} · "
        f"{esc(item['engineering_check'].get('status', 'unchanged'))} · "
        f"{esc(item['engineering_check'].get('safety_boundary', item['engineering_check'].get('reason', '')))}</li>"
        for item in comparison["items"] if item["changed"]
    ) + "</ul>")
    return "\n".join(lines) + "</body></html>"
