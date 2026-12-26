# 可追溯依据 / Engineering references

本页记录离线规则的核对入口，工具运行不访问这些地址。产品、分库、可贴性和报价均会变化。下单前请以所用站点和产线实际报价为准。国际站目录与国内库别可能不同。

## Interfaces

- [嘉立创 EDA 专业版网表导出](https://prodocs.lceda.cn/cn/pcb/export-netlist/) · [ENET v2 field definitions](https://github.com/easyeda/easyeda-netlist-format/blob/main/easyeda-pro-netlist-format-en.md)
- [BOM and placement file preparation](https://jlcpcb.com/help/article/how-to-generate-the-bom-and-centroid-file-from-kicad)
- [MCP tools, 2025-11-25](https://modelcontextprotocol.io/specification/2025-11-25/server/tools) · [stdio](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports)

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

案例为原创简化电路，刻意放入故障。逻辑引脚和坐标用于演示，不提供制造图或认证测试。尤其 PD 案例用 20 V 场景做超压反例，不能据此给连接器或板件施加该电压。手册、负载与工艺优先于示例阈值。
