# 工程数据与接线约定 / Board interchange

以 [JSON Schema 2020-12](board.schema.json) 为简化工程的作者规范。独立工程至少一个器件，补充文件可只含供电参数。程序对合并后的必要字段做运行时校验，无需安装 Schema 解析器。额外属性不提供检查保证。请只传与审查有关的数据。

The schema describes an original JSON design or a metadata overlay. A standalone design must resolve to 1–5,000 components. Inline JSON examples below also work as the **board** argument. All numbers are finite, magnitudes at most 10⁸. Supply ratings are user inputs, never inferred from a product name.

```json
{
  "title": "CC test",
  "rails": {"VBUS": 5, "3V3": 3.3, "GND": 0},
  "fee": 20,
  "components": [
    {"ref":"J1","kind":"usbc","role":"sink","value":"TYPE-C 16PIN","footprint":"USB-C-16","lcsc":"C2765186",
     "pins":{"VBUS":"VBUS","GND":"GND","CC1":"A","CC2":"B"}},
    {"ref":"R1","value":"5.1k","footprint":"R0603","lcsc":"C23186",
     "pins":{"1":"A","2":"GND"},"position":{"x":12,"y":3,"side":"Top","rotation":90}}
  ]
}
```

## 字段 / Fields

| 名称 | 值、单位与语义 / Meaning |
|---|---|
| `title` | 工程名，单行，最多 160 字符。Single line project name. |
| `rails` | 网络名到电压 V 的映射。Case-sensitive. Explicit entries override GND/AGND/DGND/VSS/PGND/0 and names like +5V, 3V3. 未知电压不参与定量判断。 |
| `fee` | 单订单每款扩展料的换料费，人民币，非负且最多两位小数。Defaults to 20, explicit tool fee wins. |
| `components[].ref` | 必填且不重复，字母开头，最多 40 字符。References and pin names normalize to uppercase. |
| `kind` | resistor / capacitor / ceramic / polar / electrolytic / tantalum / diode / crystal / mcu / ldo / buck / isolated_power / dc_input / usbc / pd / interface / connector / tvs / other。可根据 R、C、D、X、Y 及常见型号推断。Explicit kind is preferable. |
| `value` | 字符串，如 4K7、5.1kΩ、0R、100nF、0.1µF。Case matters for M vs m. Use plain nominal values, omit extra specs here. |
| `footprint`, `lcsc`, `library` | 实物封装、商城 C 编号、可选库别。For passive candidates use imperial 0402 / 0603, with optional R or C prefix. Supply Basic Part / Extended Part or 基础库 / 扩展库. |
| `pins` | 引脚名到网络名的对象，空字符串表示明确未连接。Empty map means no wiring evidence. Use VDD / VSS / 3V3 / VCC / IOVDD, EN / NRST / BOOT0 / CHIP_PU, SDA / SCL, IN / OUT or VIN / VOUT, CC1 / CC2 or A5 / B5. For polarized capacitors use + and − (ASCII hyphen), diode A / K, DC inlet + or VIN. Duplicate ENET labels gain a #number suffix. |
| `position` | x、y 为毫米，side 为 Top/Bottom，rotation 为度数。CPL takes precedence. 距离只比较中心平面坐标。 |
| `role`, `internal_rd` | USB-C 默认 sink，支持 pd_sink、source、drp。Declare integrated Rd only with datasheet evidence. A PD chip must have kind pd and named CC pins. |
| `protected`, `internal_pullups` | 已人工确认输入防反接或总线内置上拉的布尔声明。Suppress only the corresponding absence warning. |
| `rated_v`, `io_max` | 元件额定电压与该器件总线脚允许的最高电平，V。For capacitors the stress is the absolute terminal difference. |
| `max_v`, `recommended_max_v`, `absolute_max_v`, `nominal_v`, `dropout` | LDO 或 Buck 的输入边界、目标输出和 LDO 所需压差，V。Buck 不使用 dropout。Set worst-case values for the intended load and temperature. Known output rail overrides nominal_v. |
| `current_a`, `thermal_limit_w`, `eta` | 负载 A、允许耗散 W 和 Buck 效率假设。LDO loss = (Vin − Vout) × I，Buck loss = Vout × I × (1 / eta − 1)。 |
| `load_pf`, `stray_pf` | 晶振标称负载与估计杂散电容，pF。Use two signal nets and shunt capacitors. |
| `pin_count`, `pad_count`, `expected_pad`, `pad` | 前两项为用相同计数约定核出的引脚数和焊盘数，后两项为期望与实际焊盘模式标识。Compare declared metadata only. Include exposed pads consistently. |
| `vref_v`, `feedback_high_ohm`, `feedback_low_ohm` | Buck 反馈基准和上、下分压电阻，按手册计算目标输出。 |
| `vrwm_v`, `vc_v`, `clamp_v` | TVS / ESD 的反向工作电压与钳位电压，V。`V_RWM` 必须覆盖正常信号，`V_C` 必须低于下游绝对最大值。 |
| `ambient_c`, `r_theta_ja_c_w`, `tj_max_c` | 稳压器最坏环境温度、封装结到环境热阻和最大结温。引擎按 `Tj = Ta + P_loss × RθJA` 计算，数值缺失不会被当成通过。 |
| `differential_pairs` | 高速差分对契约数组。每项用 `p_net`、`n_net`、`target_ohm`、`tolerance_pct` 和导出或场求解得到的 `measured_ohm`，并声明 `return_path`、回流距离。它是阻抗/回流证据，不是 PCB 几何求解器。 |
| `esd_contracts` | 接口保护契约。用 `connector_ref`、`protector_ref`、`protected_nets`、`normal_v`、`downstream_abs_max_v`、`distance_mm` 和 `max_distance_mm` 检查器件覆盖、有效参考地、钳位窗口与入口位置。连接器和保护器件都有有效 CPL 坐标时会复算欧氏距离并核对手填距离。 |
| `bus_contracts` | I²C、UART、RS485 的最坏工况契约。I²C 使用 `cap_pf` 与 `max_rise_time_ns`，UART 使用 `series_ref`/`series_ohm`、`cap_pf`，RS485 使用偏置/终端引用、电源、空闲差分下限和电阻功率额定值。 |
| `usb_vbus_contract` | USB-C VBUS 浪涌契约。用 `connector_ref`、`tvs_ref`、`normal_v` 和 `downstream_abs_max_v` 指定窗口，器件本身提供 `vrwm_v`、`vc_v`。 |
| `engineering.surge_contract` | 直流输入 TVS 与下游器件的显式耐压契约。`vc_v` 必须不超过 `downstream_abs_max_v`，否则触发 `PWR04`。 |
| `has_cpl`, `cpl_refs`, `cpl_orphans` | 桥接或 board overlay 透传 CPL 位号时使用。`cpl_refs` 是坐标表中的全部位号，`cpl_orphans` 是其中工程不存在的位号。它们用于分别触发 DFM06 与 DFM07。 |
| `dnp`, `locked` | 布尔值，均默认 false。DNP removes the part from fitted circuitry, pricing and CSV. Locked prevents SKU replacement across the entire group. |

## 导出文件 / Exports

- **EasyEDA Pro** 从原理图导出 `.enet`，传入对象 `components[id].props` 与 `pinInfoMap[number].{name,net}`。优先 FootprintName，Footprint 可能是 UUID。读取 Supplier Part、JLCPCB Part Class 等。Add into BOM=no 视为不贴，特殊虚拟符号请人工核准。当前不读取设计规则、差分对、封装几何、工程压缩包或图像。
- **BOM CSV** 支持 `Designator,Comment,Footprint,LCSC Part #,Quantity`，也支持位号、器件名、封装、立创商城编号、数量等。合并位号用双引号包裹，如 `"R1,R2"`，提供数量时须等于位号个数。每行均为单板，范围式位号需展开。缺封装或料号保留并告警。DNP=yes 或 Mount=no 排除。
- **CPL CSV** 支持 `Designator,Mid X,Mid Y,Layer,Rotation` 和位号、中心X、中心Y、层、角度。默认 mm，数值可带 mm 或 mil。Layer 支持 Top / Bottom / T / B / 顶层 / 底层。坐标文件必须搭配工程或 BOM。
- **Net CSV** 支持 `Net,Designator,Pin` 或 `网络名称,网络节点`，节点如 `"J1.CC1,R1.1"`。Numeric pins give connectivity only. Map functional names before checking supply and bus semantics.
- CSV uses UTF-8 (BOM optional) or GB18030, comma, tab or semicolon. Convert XLSX to CSV. The web API accepts at most 4 MiB **after JSON encoding**. The CLI supports larger files.
- Merge by reference in the order ENET → BOM → board → pin CSV → CPL. Board metadata overrides imported properties. Conflicting explicit pin connections and ENET/BOM part numbers are rejected. CSV duplicates are rejected for BOM and CPL. Keep all exports on one revision.

## 规则边界 / Coverage limits

USB01–06 检查受电母座外部 Rd、两路隔离、控制器接线以及 VBUS 的 TVS `V_RWM`/`V_C` 窗口。`0.8473` 是 NXP UM10204 的 I²C 30%–70% 阈值系数，10%–90% 一阶估算使用 `2.2`。BUS01–06 检查上拉和已知耐压、RS485 `I = V/(Rhigh+Rterm+Rlow)` 与 `V_AB = I×Rterm`、三只电阻的 `I²R` 功耗、UART `t_r ≈ 2.2×Rseries×Cline`。RS485 双端 120 Ω 终端并联成 60 Ω，契约应传入等效终端值。DIFF01–02 检查差分目标阻抗窗口和连续回流证据。ESD01–03 检查接口覆盖、有效参考地、钳位电压和 CPL 实距。THERM01 按 `Tj = Ta + P_loss×RθJA` 复核稳压器结温，关键参数缺失会明确报错。PWR01–09 检查直连、反接、压差、输入上限及 80% 余量线、100 nF 旁路、5 mm 中心距离、耗散预算和显式浪涌钳位耐压契约。PIN01 查控制脚。CAP01–03 查极性、1.5 倍裕度与超额定。DFM01–08 查料号、封装、小阻容、焊盘、负载偏差大于 1 pF、CPL 双向差集与目录冲突。BOM01–02 分别给换料和归并建议。

The heuristics are adjustable engineering review assumptions. The engine cannot infer MCU pin multiplexing, voltage tolerance, all external bias paths, acceptable reverse current, internal package connections, transient peaks or actual layout geometry. No findings does not certify a circuit. For large designs the map shows at most 18 parts, selected references first. Centers are projected and separated for readability. The finding list and reports use the full input.

## Output and API

GET `/api/examples`, `/api/rules`. POST JSON to `/api/audit` or `/api/export/md`, `/api/export/html`, `/api/export/csv`. Use `{"example":"01-esp32"}` or a combination of `board`, `enet` objects and `bom_csv`, `netlist_csv`, `cpl_csv` strings. An optional top-level `fee` overrides either mode. No paths or URLs.

审查返回规范化 board、网络数 nets、提供引脚表件数 wired、分类计数 counts、findings 与 cost。每项发现提供 code、level、title、refs、net、evidence、fix 和 patch，涉及定量规则时还提供 `calculation` 公式和输入值。patch 是供 Agent 解释的 JSON 建议或人工复核事项，不是可直接写进 EDA 的指令。费用结果包括 catalog_matches、swaps、merge、fee、saved、before、after、reduction_pct。Invalid inputs return an error. The server does not persist an upload.
