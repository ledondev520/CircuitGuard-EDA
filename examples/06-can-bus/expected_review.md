# CircuitGuard-EDA · 06 工业 CAN 总线隔离节点

已提供引脚表 12 / 12 件 · 13 个网络 · 高危 7 · 提醒 5 · 降本 2 · 归并 2

候选换料费节省 ¥40.00 = 2 项 × ¥20.00 / 项。有效料号种类 5 → 3（减少 40.0%）。

离线物料目录 146 条，其中 19 条为本快照已核对记录，127 条仅作人工复核候选，不携带虚构料号。

库别为离线快照，费用按单面单次换料假设，不含物料价差。请核实最新报价、库存及规格。

仅对已给网络、额定值和坐标进行静态初筛。缺失数据不代表通过，不能替代原厂手册和上电验证。

## 1. 高危 · DFM01 · 缺失或无效的立创料号

J1

LCSC Part \# 未填或格式不符

补齐真实 C 编号，核对采购与贴装方式。

```json
{
  "review": [
    "J1"
  ],
  "action": "补齐真实 C 编号，核对采购与贴装方式。"
}
```

## 2. 高危 · DFM01 · 缺失或无效的立创料号

U1

LCSC Part \# 未填或格式不符

补齐真实 C 编号，核对采购与贴装方式。

```json
{
  "review": [
    "U1"
  ],
  "action": "补齐真实 C 编号，核对采购与贴装方式。"
}
```

## 3. 高危 · DFM01 · 缺失或无效的立创料号

U2

LCSC Part \# 未填或格式不符

补齐真实 C 编号，核对采购与贴装方式。

```json
{
  "review": [
    "U2"
  ],
  "action": "补齐真实 C 编号，核对采购与贴装方式。"
}
```

## 4. 高危 · DFM01 · 缺失或无效的立创料号

U4

LCSC Part \# 未填或格式不符

补齐真实 C 编号，核对采购与贴装方式。

```json
{
  "review": [
    "U4"
  ],
  "action": "补齐真实 C 编号，核对采购与贴装方式。"
}
```

## 5. 高危 · DFM01 · 缺失或无效的立创料号

D1

LCSC Part \# 未填或格式不符

补齐真实 C 编号，核对采购与贴装方式。

```json
{
  "review": [
    "D1"
  ],
  "action": "补齐真实 C 编号，核对采购与贴装方式。"
}
```

## 6. 高危 · DFM01 · 缺失或无效的立创料号

R3

LCSC Part \# 未填或格式不符

补齐真实 C 编号，核对采购与贴装方式。

```json
{
  "review": [
    "R3"
  ],
  "action": "补齐真实 C 编号，核对采购与贴装方式。"
}
```

## 7. 高危 · DFM01 · 缺失或无效的立创料号

C3

LCSC Part \# 未填或格式不符

补齐真实 C 编号，核对采购与贴装方式。

```json
{
  "review": [
    "C3"
  ],
  "action": "补齐真实 C 编号，核对采购与贴装方式。"
}
```

## 8. 提醒 · PIN01 · 关键控制脚可能悬空

U4 · ISO\_EN

U4.EN 没有可见驱动或偏置

按芯片启动模式复核内部偏置，为控制脚提供确定的上电状态。

```json
{
  "review": [
    "U4"
  ],
  "action": "按芯片启动模式复核内部偏置，为控制脚提供确定的上电状态。"
}
```

## 9. 提醒 · PWR05 · 输入耐压余量不足

U4 · VBUS

输入 24 V，额定上限 28 V

输入达到额定上限的 80%，复核瞬态与降额。

```json
{
  "review": [
    "U4"
  ],
  "action": "输入达到额定上限的 80%，复核瞬态与降额。"
}
```

## 10. 提醒 · PWR07 · 去耦电容距离偏大

U4 / C2 · ISO\_5V

最近中心距离 13.42 mm &gt; 5 mm

复核电源脚到电容与地过孔的实际回路，中心距离仅供初筛。

```json
{
  "review": [
    "U4",
    "C2"
  ],
  "action": "复核电源脚到电容与地过孔的实际回路，中心距离仅供初筛。"
}
```

## 11. 提醒 · PWR07 · 去耦电容距离偏大

U3 / C2 · ISO\_5V

最近中心距离 22.56 mm &gt; 5 mm

复核电源脚到电容与地过孔的实际回路，中心距离仅供初筛。

```json
{
  "review": [
    "U3",
    "C2"
  ],
  "action": "复核电源脚到电容与地过孔的实际回路，中心距离仅供初筛。"
}
```

## 12. 提醒 · PWR08 · 稳压器估算耗散超预算

U4 · VBUS

4.75 W &gt; 1.0 W

按铜面积、环境温度及热阻复核结温，考虑开关稳压。

```json
{
  "review": [
    "U4"
  ],
  "action": "按铜面积、环境温度及热阻复核结温，考虑开关稳压。"
}
```

## 13. 降本 · BOM01 · 可改用基础库

R1

C98220 → C25804 · 1% 100mW 75V · 可省 ¥20.00

核实当期库别、精度、温漂、功率与库存，确认后再替换。

```json
{
  "from": "C98220",
  "to": "C25804",
  "refs": [
    "R1"
  ],
  "spec": "1% 100mW 75V",
  "fee": 20,
  "engineering_check": {
    "status": "candidate_requires_engineering_review",
    "value_and_package": "pass: same normalized value and package",
    "electrical_margin": "pass: candidate snapshot rating is not below the source row",
    "manufacturing": "review: verify current basic-library status, pad and placement process",
    "safety_boundary": "do not apply to safety, precision, pulse, thermal or certified circuits without datasheet sign-off",
    "evidence": "verified_snapshot rows in docs/SOURCES.md, current listing and datasheet still take precedence"
  }
}
```

## 14. 降本 · BOM01 · 可改用基础库

C1

C77055 → C14663 · 10% X7R 50V · 可省 ¥20.00

核实当期库别、精度、温漂、功率与库存，确认后再替换。

```json
{
  "from": "C77055",
  "to": "C14663",
  "refs": [
    "C1"
  ],
  "spec": "10% X7R 50V",
  "fee": 20,
  "engineering_check": {
    "status": "candidate_requires_engineering_review",
    "value_and_package": "pass: same normalized value and package",
    "electrical_margin": "pass: candidate snapshot rating is not below the source row",
    "manufacturing": "review: verify current basic-library status, pad and placement process",
    "safety_boundary": "do not apply to safety, precision, pulse, thermal or certified circuits without datasheet sign-off",
    "evidence": "verified_snapshot rows in docs/SOURCES.md, current listing and datasheet still take precedence"
  }
}
```

## 15. 归并 · BOM02 · 同值同封装可归并

R1 / R2

同值同封装使用多个料号，仅供复核

逐项比对精度、耐压、材质、功率及认证，不重复计算换料费。

```json
{
  "review": [
    "R1",
    "R2"
  ],
  "action": "逐项比对精度、耐压、材质、功率及认证，不重复计算换料费。"
}
```

## 16. 归并 · BOM02 · 同值同封装可归并

C1 / C2

同值同封装使用多个料号，仅供复核

逐项比对精度、耐压、材质、功率及认证，不重复计算换料费。

```json
{
  "review": [
    "C1",
    "C2"
  ],
  "action": "逐项比对精度、耐压、材质、功率及认证，不重复计算换料费。"
}
```

## BOM 前后对比

有效行 12，变更行 2，料号种类 5 → 3。

- R1 C98220 → C25804 · candidate\_requires\_engineering\_review · do not apply to safety, precision, pulse, thermal or certified circuits without datasheet sign-off

- C1 C77055 → C14663 · candidate\_requires\_engineering\_review · do not apply to safety, precision, pulse, thermal or certified circuits without datasheet sign-off
