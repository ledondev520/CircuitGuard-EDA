# CircuitGuard-EDA PR3 changelog

## 中文变更摘要

PR3 从 PR2b 的 USB-C、RS485、CAN、Buck 和 BOM 静态检查继续深入到接口电气证据。新增 11 条按契约启用的规则，覆盖 USB-C VBUS TVS 的 `V_RWM`/`V_C` 窗口、高速 USB2/以太网/RS485 差分阻抗与连续回流、ESD 阵列覆盖/钳位/入口距离、I²C RC 上升时间、RS485 偏置与 120 Ω 终端功耗、UART 串阻边沿和 LDO/Buck 的 `Tj = Ta + P_loss × RθJA`。

新增三个工业夹具。

- `10-usbc-ethernet` 包含 USB-C 两路 5.1 kΩ Rd、22 Ω USB2 串阻、USBLC6-2SC6 数据 ESD 和 VBUS TVS，验证 90 Ω 差分与回流距离。
- `11-rs485-industrial` 包含 3.3 V `MAX3485ESA`、680 Ω/680 Ω 偏置、120 Ω 终端、非对称 SM712 和 UART 33 Ω 串阻，验证空闲差分电压、三只电阻功耗和 2.2RC 边沿。
- `12-ethernet-thermal` 包含 60 V `TPS54360`、90 °C/W 中等铜箔假设的 AMS1117、LAN8720、PHY 侧/网线侧有区分的 RJ45 MagJack、RJ45 ESD 和两组 100 Ω 差分对，验证最坏结温与显式 TVS 下游耐压契约。

每个夹具均有 `board.json`、EasyEDA Pro `.enet`、BOM CSV、CPL CSV、`netlist.enet`、正例声明、三种单字段故障注入和带位号/公式/修复动作的 `fault_check.json`。这些输入是离线静态夹具，未宣称已打板、上电、做 EMC 或完成嘉立创 EDA 桌面端导入。

## English change summary

PR3 adds deterministic, evidence-backed interface and thermal checks to the PR2b baseline. New checks cover USB-C VBUS TVS operating and clamp windows, USB2/Ethernet/RS485 differential impedance and return-path evidence, ESD coverage and connector distance, I²C and UART edge budgets, RS485 bias/termination current and resistor power, and junction temperature from package thermal resistance. Findings carry the formula and the input values used for the estimate.

Three reproducible industrial fixtures include positive designs plus single-field injected faults. The offline report adds severity filters, expandable calculation blocks, designator focus and BOM substitution boundaries. The `.eext` bundle now contains a stable UUID and local SVG icon, validates the manifest, icon, ZIP paths and loopback-only bridge, and remains an offline reference adapter.

## Engineering equations and boundaries

| Check | Equation | Boundary |
|---|---|---|
| USB VBUS TVS | `V_RWM ≥ VBUS_normal`, `V_C ≤ downstream_abs_max` | Values come from the submitted device metadata and must be checked against the chosen datasheet and surge waveform. |
| I²C rise time | `t_r = 0.8473 × Rp × Cbus` | NXP UM10204 30–70% threshold estimate in ns. A 10–90% first-order estimate uses 2.2. It does not model pin current, nonlinear capacitance or a measured edge. |
| UART edge | `t_r ≈ 2.2 × Rseries × Cline` | Edge-budget heuristic for the stated line capacitance. |
| RS485 idle bias | `I = V/(Rhigh + Rterm + Rlow)`, `V_AB = I × Rterm`, `P = I²R` | Includes the declared termination and checks high, low and termination resistor power. One 120 Ω end is different from a two-ended bus's 60 Ω parallel equivalent. |
| LDO thermal | `P_loss = (Vin − Vout) × I`, `Tj = Ta + P_loss × RθJA` | Worst-case estimate using declared ambient, current and package thermal resistance. |
| Buck thermal | `P_loss = Pout × (1/η − 1)`, `Tj = Ta + P_loss × RθJA` | Efficiency is an input assumption and must be verified across load and temperature. |

## AI disclosure and release boundary

AI assistance was used to draft code, fixtures, documentation and test mutations. The release does not claim that an AI model measured a board, verified a current JLCPCB price or inventory, opened the 嘉立创 EDA desktop application, fabricated hardware, or sent a submission. All pass/fail results in this directory come from deterministic local Python/Node/headless Chromium runs. Procurement candidates remain manual-review suggestions.

## Local-only status

This batch was created in an independent local repository. No remote was configured, no push was attempted, no PR was opened, and no email or external submission was sent.
