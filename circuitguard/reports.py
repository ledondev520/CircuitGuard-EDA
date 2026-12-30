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
        for index, (heading, refs, evidence, fix, patch) in enumerate(items(result)):
            lines.extend(["## " + md(heading), md(refs), md(evidence), md(fix),
                          "```json\n" + patch.replace("```", "\\u0060"*3) + "\n```"])
            calculation = result["findings"][index].get("calculation")
            if calculation:
                lines.extend(["### 电气计算", "```json\n" + json.dumps(calculation, ensure_ascii=False, indent=2) + "\n```"])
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
    comparison = bom_comparison(result["board"], result["cost"])
    changed = [item for item in comparison["items"] if item["changed"]]
    # The report is deliberately self-contained.  The table is a review aid for
    # JLC SMT substitutions, not a live catalog or an ordering instruction.
    pitfalls = [
        ("基础库换料", "值、封装、精度、耐压和温漂必须逐项相同", "以当前器件手册和立创物料页复核"),
        ("功率与脉冲", "电阻功率、浪涌、脉冲负载和温升不能只看阻值", "对照最坏工况和铜箔散热后再放行"),
        ("TVS / ESD", "钳位电压、工作电压、方向和寄生参数会影响接口", "核对接口标准、峰值和布局回路"),
        ("隔离与安规", "隔离器、电源模块的爬电距离和认证不能由同封装替代", "按最终板框、污染等级和认证要求复核"),
        ("CPL / 贴装", "换料后封装、极性、层别、角度和坐标仍要一致", "重新导入 CPL 并做首件检查"),
    ]
    lines = ['<!doctype html><html lang="zh-CN"><meta charset="utf-8">',
             '<meta name="viewport" content="width=device-width,initial-scale=1">',
             '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; script-src \'unsafe-inline\'; connect-src \'none\'">',
             f"<title>{esc(title)}</title>",
             "<style>body{font:16px/1.65 system-ui;max-width:900px;margin:auto;padding:4%;"
             "overflow-wrap:anywhere;color:#163630}h1{border-bottom:4px solid #b17c35}h2{font-size:1.2em}"
             "article{border-top:1px solid #9bbcb3;break-inside:avoid;padding:12px 0}"
             "article.focused{background:#fff5c7;box-shadow:0 0 0 4px #e0a21a;padding:12px}"
             "pre{white-space:pre-wrap;padding:16px;background:#eff6f3;overflow:auto}"
             "button{font:inherit;border:1px solid #56877d;border-radius:5px;background:#f7fbf9;"
             "color:#163630;padding:6px 10px;margin:3px;cursor:pointer}button:hover,button:focus{background:#dcefe8}"
             ".quick-list,.severity-filter{display:flex;flex-wrap:wrap;gap:4px}.ref-chip{font-family:ui-monospace,monospace}"
             ".severity-filter{margin:8px 0 4px}.severity-filter button{font-size:.9em}.finding-card[hidden],.focus-button[hidden]{display:none}"
             ".calculation{border:1px solid #9bbcb3;padding:6px 10px;margin:8px 0}.calculation summary{cursor:pointer;font-weight:600}"
             "table{border-collapse:collapse;width:100%;margin:10px 0}th,td{border:1px solid #9bbcb3;"
             "padding:7px;vertical-align:top;text-align:left}th{background:#eff6f3}.muted{color:#526b66}"
             "@media(max-width:600px){body{padding:16px}table{font-size:14px}button{width:100%;text-align:left}}"
             "</style>", f"<body><h1>{esc(title)}</h1>"]
    lines.extend("<p>" + esc(s) + "</p>" for s in summary(result))
    lines.append('<section id="highlight-list"><h2>一键高亮清单</h2>'
                 '<p class="muted">点击条目可定位并高亮本报告中的对应审图卡片。复制按钮只复制位号，不会修改工程。</p>'
                 '<div class="severity-filter" role="group" aria-label="严重级别筛选">'
                 '<button type="button" data-level="all">全部</button>'
                 '<button type="button" data-level="error">高危</button>'
                 '<button type="button" data-level="warning">提醒</button>'
                 '<button type="button" data-level="saving">降本</button>'
                 '<button type="button" data-level="info">归并</button></div>'
                 '<div class="quick-list">' + ''.join(
                     f'<button type="button" class="focus-button" data-level="{esc(f["level"])}" data-target="finding-{i}">{esc(f["code"])} · {esc(", ".join(f["refs"]))}</button>'
                     for i, f in enumerate(result["findings"], 1)) +
                 '<button type="button" id="clear-focus">清除高亮</button></div></section>')
    for i, (heading, refs, evidence, fix, patch) in enumerate(items(result), 1):
        ref_values = result["findings"][i-1]["refs"]
        ref_attr = esc(" ".join(ref_values), quote=True)
        finding = result["findings"][i-1]
        calc = finding.get("calculation")
        calc_html = (f'<details class="calculation"><summary>展开电气计算公式</summary><pre>{esc(json.dumps(calc, ensure_ascii=False, indent=2))}</pre></details>'
                     if calc else '')
        lines.append(f'<article id="finding-{i}" class="finding-card" data-level="{esc(finding["level"])}" data-refs="{ref_attr}"><h2>{esc(heading)}</h2>'
                     f'<b>{esc(refs)}</b> <button type="button" class="copy-refs" data-refs="{ref_attr}">复制位号</button><p>{esc(evidence)}</p>'
                     f"<p>{esc(fix)}</p>{calc_html}<pre>{esc(patch)}</pre></article>")
    lines.append('<section id="bom-suggestions"><h2>BOM 前后对比与优化建议</h2><p class="muted">候选替换沿用离线目录边界，必须人工核对当期库别、封装、额定值、库存和工艺。</p><ul>' + "".join(
        f"<li>{esc(item['ref'])} {esc(item['before_lcsc'])} → {esc(item['after_lcsc'])} · "
        f"{esc(item['engineering_check'].get('status', 'unchanged'))} · "
        f"{esc(item['engineering_check'].get('safety_boundary', item['engineering_check'].get('reason', '')))}</li>"
        for item in changed
    ) + "</ul></section>")
    lines.append('<h2>立创 SMT 换料避坑对照表</h2><p class="muted">以下内容是离线审图提示。它不会读取实时库存、价格或官方替代关系。</p>'
                 '<table><thead><tr><th>场景</th><th>常见坑</th><th>放行前核对</th></tr></thead><tbody>' +
                 ''.join(f'<tr><td>{esc(a)}</td><td>{esc(b)}</td><td>{esc(c)}</td></tr>' for a,b,c in pitfalls) +
                 '</tbody></table>')
    lines.append("<script type=\"text/javascript\">(function(){"
                 "const buttons=[...document.querySelectorAll('.focus-button')];const cards=[...document.querySelectorAll('.finding-card')];"
                 "document.querySelectorAll('.severity-filter button').forEach(b=>b.addEventListener('click',()=>{const level=b.dataset.level;"
                 "buttons.forEach(x=>x.hidden=level!=='all'&&x.dataset.level!==level);cards.forEach(x=>x.hidden=level!=='all'&&x.dataset.level!==level);}));"
                 "buttons.forEach(b=>b.addEventListener('click',()=>{"
                 "cards.forEach(c=>c.classList.remove('focused'));const t=document.getElementById(b.dataset.target);"
                 "if(t){t.classList.add('focused');t.scrollIntoView({behavior:'smooth',block:'center'});}}));"
                 "const clear=document.getElementById('clear-focus');if(clear)clear.addEventListener('click',()=>cards.forEach(c=>c.classList.remove('focused')));"
                 "document.querySelectorAll('.copy-refs').forEach(b=>b.addEventListener('click',async()=>{"
                 "const text=b.dataset.refs||'';try{await navigator.clipboard.writeText(text);b.textContent='已复制';}"
                 "catch(e){b.textContent='请手动复制';}}));})();</script>")
    return "\n".join(lines) + "</body></html>"
