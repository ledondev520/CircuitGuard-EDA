# CircuitGuard-EDA · 07 24V→5V/3.3V 异步降压电源板

已提供引脚表 14 / 14 件 · 7 个网络 · 高危 9 · 提醒 5 · 降本 1 · 归并 1

候选换料费节省 ¥20.00 = 1 项 × ¥20.00 / 项。有效料号种类 5 → 4（减少 20.0%）。

离线物料目录 150 条，其中 19 条为本快照已核对记录，131 条仅作人工复核候选，不携带虚构料号。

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

## 4. 高危 · DFM01 · 缺失或无效的立创料号

L1

LCSC Part \# 未填或格式不符

补齐真实 C 编号，核对采购与贴装方式。

```json
{
  "review": [
    "L1"
  ],
  "action": "补齐真实 C 编号，核对采购与贴装方式。"
}
```

## 5. 高危 · DFM01 · 缺失或无效的立创料号

R1

LCSC Part \# 未填或格式不符

补齐真实 C 编号，核对采购与贴装方式。

```json
{
  "review": [
    "R1"
  ],
  "action": "补齐真实 C 编号，核对采购与贴装方式。"
}
```

## 6. 高危 · DFM01 · 缺失或无效的立创料号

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

## 7. 高危 · DFM01 · 缺失或无效的立创料号

C4

LCSC Part \# 未填或格式不符

补齐真实 C 编号，核对采购与贴装方式。

```json
{
  "review": [
    "C4"
  ],
  "action": "补齐真实 C 编号，核对采购与贴装方式。"
}
```

## 8. 高危 · DFM01 · 缺失或无效的立创料号

C5

LCSC Part \# 未填或格式不符

补齐真实 C 编号，核对采购与贴装方式。

```json
{
  "review": [
    "C5"
  ],
  "action": "补齐真实 C 编号，核对采购与贴装方式。"
}
```

## 9. 高危 · DFM01 · 缺失或无效的立创料号

C\_BOOT

LCSC Part \# 未填或格式不符

补齐真实 C 编号，核对采购与贴装方式。

```json
{
  "review": [
    "C_BOOT"
  ],
  "action": "补齐真实 C 编号，核对采购与贴装方式。"
}
```

## 10. 提醒 · PWR02 · 输入缺少防反接证据

J1 · VBUS

未标明防反接，未识别到正向串联二极管

复核接口极性，评估串联肖特基或防反接 MOS 与浪涌保护。

```json
{
  "review": [
    "J1"
  ],
  "action": "复核接口极性，评估串联肖特基或防反接 MOS 与浪涌保护。"
}
```

## 11. 提醒 · PWR07 · 去耦电容距离偏大

U1 / C1 · VBUS

最近中心距离 13.04 mm &gt; 5 mm

复核电源脚到电容与地过孔的实际回路，中心距离仅供初筛。

```json
{
  "review": [
    "U1",
    "C1"
  ],
  "action": "复核电源脚到电容与地过孔的实际回路，中心距离仅供初筛。"
}
```

## 12. 提醒 · PWR07 · 去耦电容距离偏大

U2 / C2 · 5V

最近中心距离 12.17 mm &gt; 5 mm

复核电源脚到电容与地过孔的实际回路，中心距离仅供初筛。

```json
{
  "review": [
    "U2",
    "C2"
  ],
  "action": "复核电源脚到电容与地过孔的实际回路，中心距离仅供初筛。"
}
```

## 13. 提醒 · PWR07 · 去耦电容距离偏大

U2 / C5 · 3V3

最近中心距离 8.60 mm &gt; 5 mm

复核电源脚到电容与地过孔的实际回路，中心距离仅供初筛。

```json
{
  "review": [
    "U2",
    "C5"
  ],
  "action": "复核电源脚到电容与地过孔的实际回路，中心距离仅供初筛。"
}
```

## 14. 提醒 · PWR08 · 稳压器估算耗散超预算

U1 · VBUS

按 η=0.88 估算开关损耗 0.545 W &gt; 0.45 W

按铜面积、环境温度及热阻复核结温，考虑开关稳压。

```json
{
  "review": [
    "U1"
  ],
  "action": "按铜面积、环境温度及热阻复核结温，考虑开关稳压。"
}
```

## 15. 降本 · BOM01 · 可改用基础库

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

有效行 14，变更行 1，料号种类 5 → 4。

- C1 C77055 → C14663 · candidate\_requires\_engineering\_review · do not apply to safety, precision, pulse, thermal or certified circuits without datasheet sign-off
