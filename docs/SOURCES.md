# 可追溯依据 / Engineering references

本页记录离线规则的核对入口，工具运行不访问这些地址。产品、分库、可贴性和报价均会变化。下单前请以所用站点和产线实际报价为准。国际站目录与国内库别可能不同。

## Interfaces

- [嘉立创 EDA 专业版网表导出](https://prodocs.lceda.cn/cn/pcb/export-netlist/) · [ENET v2 field definitions](https://github.com/easyeda/easyeda-netlist-format/blob/main/easyeda-pro-netlist-format-en.md)
- [BOM and placement file preparation](https://jlcpcb.com/help/article/how-to-generate-the-bom-and-centroid-file-from-kicad)
- [MCP tools, 2025-11-25](https://modelcontextprotocol.io/specification/2025-11-25/server/tools) · [stdio](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports)
- [嘉立创 EDA 专业版扩展配置文件](https://prodocs.lceda.cn/cn/api/guide/extension-json.html) · [扩展开发入门](https://prodocs.lceda.cn/cn/api/guide/how-to-start.html)

## 费用与器件 / Pricing and catalog

[嘉立创经济型 SMT 历史调价公告](https://www.jlc.com/portal/factoryVisitDetails/36905) 提供 20 元/款的演算起点。[贴装能力说明](https://www.jlc.com/portal/server_guide_26.html) 供工艺核对。模型以单面、一次上机、不用券、无重复装料为前提。默认价不承诺现在可用，指定实际单价优先。换料数按整单中可全部替换的独立来源料号去重。只归并不另计费。料种变化按有效 C 编号去重，排除不贴件与无效编号。节省额不含器件价差、板数、钢网、起步费、损耗、运费和税费。

Offline JLCPCB listings inspected for this snapshot are linked below. Only the following three pairs generate priced candidates. Compare both datasheets and process requirements. Do not substitute safety-critical or qualified parts without approval.

| Extended source | Basic candidate | Common screening conditions |
|---|---|---|
| [C98220](https://jlcpcb.com/partdetail/C98220) | [C25804](https://jlcpcb.com/partdetail/C25804) | 0603 · 10 kΩ · 1% · 100 mW · 75 V |
| [C99782](https://jlcpcb.com/partdetail/Yageo-RC0603FR074K7L/C99782) | [C23162](https://jlcpcb.com/partdetail/C23162) | 0603 · 4.7 kΩ · 1% · 100 mW · 75 V |
| [C77055](https://jlcpcb.com/partdetail/MurataElectronics-GRM188R71H104KA93D/C77055) | [C14663](https://jlcpcb.com/partdetail/C14663) | 0603 · 100 nF · 10% · X7R · 50 V |

Other catalog records for identification only, no automatic IC or diode substitution.

- 0402 basic · [10 kΩ](https://jlcpcb.com/partdetail/C25744), [100 Ω](https://jlcpcb.com/partdetail/C25076), [100 nF](https://jlcpcb.com/partdetail/C1525), [10 nF](https://jlcpcb.com/partdetail/C15195)
- 0603 basic · [5.1 kΩ](https://jlcpcb.com/partdetail/0603WAF5101T5E/C23186), [330 Ω](https://jlcpcb.com/partdetail/C23138), [220 Ω](https://jlcpcb.com/partdetail/C22962)
- Basic · [AMS1117-3.3](https://jlcpcb.com/partdetail/C6186), [SS34](https://jlcpcb.com/partdetail/C8678), [2N7002](https://jlcpcb.com/partdetail/2N7002/C8545)
- Extended · [CH340C](https://jlcpcb.com/partdetail/WCH_Jiangsu_Qin_Heng-CH340C/C84681), [CH340N](https://jlcpcb.com/partdetail/wch_jiangsu_Qin_heng-CH340N/C2977777), [1N5819](https://jlcpcb.com/partdetail/Changzhou_StarseaElec-1N5819/C84620). These UART packages differ. DO-41 is through-hole.

## 电气与案例 / Circuits

- [TI Type-C CC controller selection](https://www.ti.com/lit/an/sdaa284/sdaa284.pdf) · [NXP I²C UM10204](https://www.nxp.com/docs/en/user-guide/UM10204.pdf) · [ST AN2867 crystal load](https://www.st.com/content/ccc/resource/technical/document/application_note/c6/eb/5e/11/e3/69/43/eb/CD00221665.pdf/files/CD00221665.pdf/jcr%3Acontent/translations/en.CD00221665.pdf)
- [ESP32-S3](https://jlcpcb.com/partdetail/3198296-ESP32_S3_WROOM_1N8/C2913198) · [Type-C socket](https://jlcpcb.com/partdetail/C2765186) · [STM32](https://jlcpcb.com/partdetail/C8734) · [DRV8833](https://jlcpcb.com/partdetail/TexasInstruments-DRV8833PWPR/C50506)
- [RP2040](https://jlcpcb.com/partdetail/RaspberryPi-Raspberry_PiRP2040/C2040) · [BME280](https://jlcpcb.com/partdetail/C92489) · [CH224K](https://jlcpcb.com/partdetail/CH224K/C970725) · [MAX3485ESA](https://jlcpcb.com/partdetail/TECHPUBLIC-MAX3485ESA/C7603385)
- [ST USBLC6-2SC6 datasheet](https://www.st.com/resource/en/datasheet/usblc6-2sc6y.pdf) · `V_RM = 5.25 V`, `V_CL = 12 V @ 1 A` and `17 V @ 5 A` under IEC 8/20 µs conditions. The PR3 fixture records these values and leaves its LCSC field blank because no verified local listing is part of this snapshot.
- [ST USBLC6-4SC6 product page](https://www.st.com/en/protections-and-emi-filters/usblc6-4sc6.html) · four-line low-capacitance ESD array in SOT-23-6. The Ethernet fixture uses it as a topology placeholder and requires final pin-map and clamp verification against the selected datasheet.
- [Semtech SM712](https://www.semtech.com/products/circuit-protection/esd-protection/sm712) · asymmetric RS-485 working window `-7/+12 V`; the fixture records the corresponding `-12/+19 V` clamp window and keeps the LCSC field blank pending a verified listing.
- [TI TPS54360 datasheet](https://www.ti.com/lit/ds/symlink/tps54360.pdf) · 4.5–60 V operating input, 65 V absolute maximum and 0.8 V feedback reference. The 24 V thermal fixture uses 52.3 kΩ / 10 kΩ for about 4.98 V, pairs it with a 60 V downstream contract and a 63 V input capacitor, with unverified procurement fields left blank.

### PR1 工业电源与隔离拓扑

- [TI TPS5430 datasheet](https://www.ti.com/lit/ds/symlink/tps5430.pdf) 作为 24V→5V 异步 Buck 的依据，器件推荐输入范围为 5.5–36V，反馈参考为 1.221V。示例按 `R上=30.9kΩ`、`R下=10kΩ` 计算 `1.221 × (1 + 30.9/10) = 4.99389V`，偏差约 -0.12%，在 5V 目标 ±2% 内。实际设计仍需按容差、纹波、布局、热和负载瞬态复核。
- [NXP TJA1050 datasheet](https://www.nxp.com/docs/en/data-sheet/TJA1050.pdf) 作为 5V CAN 收发器和 SO8 引脚依据，示例将 VCC/GND、TXD/RXD、CANH/CANL 归入隔离侧电源域。
- [Mornsun B0505S-1WR3 datasheet](https://radiodetali.com/media/val/DC-DC/B-S-1W.pdf) 与 [嘉立创条目 C7465178](https://jlcpcb.com/partdetail/B0505S-1WR3/C7465178) 作为 5V→5V、1W、隔离模块依据。示例保留 `5V/GND` 与 `ISO_5V/ISO_GND` 的域边界，未宣称具体库存。
- [Semtech SM712](https://www.semtech.com/products/circuit-protection/esd-protection/sm712) 作为差分总线 TVS 选型参考。示例 D1 使用 3 脚 `SOT-23-3` 封装，以 `CANH`、`CANL` 和 `ISO_GND` 建模，不能替代实际封装引脚和 EMC 复核。

案例为原创简化电路，刻意放入故障。逻辑引脚和坐标用于演示，不提供制造图或认证测试。尤其 PD 案例用 20 V 场景做超压反例，不能据此给连接器或板件施加该电压。手册、负载与工艺优先于示例阈值。

## PR1 目录边界

`circuitguard/catalog.py` 维护 150 条结构化筛选记录。19 条 `verified_snapshot` 记录只复述本文件已有的离线链接与参数摘要，3 条阻容来源记录有 `target`，才允许进入自动换料成本计算。其余 131 条 `manual_review` 记录覆盖 0402/0603/0805 阻容、ESD/TVS、肖特基/快恢复二极管、AMS1117/ME6211/RT9013/AP2112、USB-C/I²C/CAN/RS485、N-MOS/P-MOS/BJT 等工程族。候选记录不填 C 编号、不填价格、不宣称库存，也不会被优化器自动替换。

每条记录包含 `parameter_basis` 与 `safety_boundary`。这两项是人工复核清单，要求重新检查耐压、功率、封装、温度、有效电容、引脚兼容性、共模范围、ESD 等级和生产工艺。它们不能替代当前嘉立创商城条目、制造商数据手册、认证要求或上电测量。

## PR1 案例资产

- [`examples/06-can-bus/`](../examples/06-can-bus/) 是 24V 输入、隔离 5V/3.3V、CAN TVS 和终端节点的离线资产，含 `board.enet`、`bom.csv`、`cpl.csv`、`fault_check.json` 和 `expected_review.md`。
- [`examples/07-buck-power/`](../examples/07-buck-power/) 是 24V→5V/3.3V 异步降压板的离线资产，含同样五类文件。
- 两个案例的器件候选未核验的行保持空 LCSC 字段，故障检查把它们列为投产前必须回填的项。报告中的 ¥40/¥20 只按每个完全替换扩展料号 ¥20 的历史演算，不代表当前报价。
