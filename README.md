# CircuitGuard-EDA

**#嘉立创EDA AI生态热身赛** · 工具生态 / Agent MCP & Skill · MIT · Python 3.10+

PR3 在 PR2b 基础上加入 USB-C VBUS TVS 电压窗口、高速差分阻抗/回流、ESD 钳位、I²C/UART/RS485 时序和偏置、LDO/Buck 结温公式，并配有三个工业级离线夹具和可展开公式的报告页。完整中文/英文说明见 [`PR3_CHANGELOG.md`](PR3_CHANGELOG.md)。

[English](#english) · [输入格式](docs/SCHEMA.md) · [器件与费用依据](docs/SOURCES.md) · [三分钟分镜](DEMO_SCRIPT.md) · [Agent Skill](skills/circuitguard-eda/SKILL.md)

板子一面能取电、翻面却不行，先查两路 CC。I²C 能扫描到设备，仍要核对上拉电压。CircuitGuard 从嘉立创 EDA 专业版导出数据追到位号、引脚和网络，用同一套 42 条规则给出证据、修复建议、候选换料清单和 BOM 前后校核。Web、命令行、MCP 与 `.eext` 桥接均在本机运行，无运行时第三方依赖，无需模型、API 密钥或网络。

## 一分钟试用

在仓库根目录运行。打开终端打印的 [本机工作台](http://127.0.0.1:8765/)，结束时按 Ctrl+C。端口冲突可加 `--port 8877`。

```sh
python3 -m circuitguard.server
```

1. 点选 ESP32-S3 的第一条高危，示意图定位 J1，右侧变更建议给出 CC2 经 5.1 kΩ 到地。切到 PD 诱骗板对比控制器漏接。
2. 切到 RS485，点「预计节省」。三款扩展料分别定位 R1、R3、C1。默认假设每款 20 元，候选节省 60 元，10 种有效料号可合为 7 种。
3. 选择「导出结果」，下载 Markdown、单文件 HTML 或 UTF-8 BOM CSV。候选 CSV 会应用通过对照的三类替代，保留其他有效贴装行。先审查缺失字段、设计限制和实时报价。导出不会改原稿或发起下单。

### 用自己的工程

在 EDA 导出专业版 `.enet`、BOM 与坐标 CSV。点「导入工程」选择文件，额定值用可选 JSON 补充。只有 BOM 时仅检查物料。无额定值时跳过对应电压判断。纯数字引脚需补功能名。支持中文和英文列名，详情见[字段说明](docs/SCHEMA.md)与 [JSON Schema](docs/board.schema.json)。

下面三次调用可复现「漏接 CC2 → 补电阻但漏坐标 → 同步坐标」全过程。第一步也可把 `--enet examples/import/power.enet` 换成 `--netlist examples/import/nets.csv`。示例网表按公开格式手工编写。

```sh
python3 -m circuitguard --enet examples/import/power.enet --bom examples/import/bom.csv --cpl examples/import/cpl.csv
python3 -m circuitguard --enet examples/import/power.enet --bom examples/import/bom.csv --cpl examples/import/cpl.csv --board examples/import/fix.json
python3 -m circuitguard --enet examples/import/power.enet --bom examples/import/bom.csv --cpl examples/import/cpl-fixed.csv --board examples/import/fix.json
```

### 十二个可运行案例

案例是包含刻意故障的原创电路子系统。真实器件、逻辑引脚与供电条件用于软件测试，未打板通电。请勿按示例直接生产。

| 案例 ID | 检查重点 | 假设换料费可省 | 有效料号 |
|---|---|---:|---:|
| [01-esp32](examples/01-esp32.json) | USB-C 单侧缺 Rd，去耦距离与耐压 | ¥40 | 9 → 7 |
| [02-stm32](examples/02-stm32.json) | 反接、LDO 压差、缺旁路、散热焊盘 | ¥20 | 5 → 5 |
| [03-rp2040](examples/03-rp2040.json) | SDA 过压、SCL 未上拉、晶振负载 | ¥40 | 6 → 4 |
| [04-pd](examples/04-pd.json) | CC 漏接控制器、20 V 反例、稳压器耗散 | ¥0 | 5 → 5 |
| [05-rs485](examples/05-rs485.json) | 焊盘错配、耐压余量与三款归并 | ¥60 | 10 → 7 |
| [06-can-bus](examples/06-can-bus.json) | 24V 输入、隔离电源、CAN TVS 与终端 | ¥40 | 6 → 4 |
| [07-buck-power](examples/07-buck-power.json) | 24V→5V/3.3V 降压、耐压与反馈网络 | ¥20 | 5 → 4 |
| [08-rs485-modbus](examples/08-rs485-modbus/) | 隔离 RS485 Modbus、TVS、偏置与 120 Ω 终端 | ¥40 | 6 → 4 |
| [09-esp32s3-usb-pd](examples/09-esp32s3-usb-pd/) | USB-C PD 诱骗、ESP32-S3 自动下载、RF 净空 | ¥40 | 5 → 3 |
| [10-usbc-ethernet](examples/10-usbc-ethernet/) | USB-C VBUS TVS、USB2 ESD、90 Ω 差分与回流 | ¥0 | 9 → 9 |
| [11-rs485-industrial](examples/11-rs485-industrial/) | RS485 偏置/终端、UART 边沿、ESD 与 120 Ω 差分 | ¥0 | 9 → 9 |
| [12-ethernet-thermal](examples/12-ethernet-thermal/) | 以太网 ESD、100 Ω 差分、Buck/LDO 结温和 BOM | ¥20 | 13 → 12 |

```sh
python3 -m circuitguard --example 03-rp2040 --format json
python3 -m circuitguard --example 05-rs485 --fee 15.50 --format html > review.html
python3 -m circuitguard --example 05-rs485 --format csv > candidate.csv
python3 -m circuitguard --example 06-can-bus --format md > can-review.md
python3 -m circuitguard --example 07-buck-power --format md > buck-review.md
```

每个新增案例的 [工程资产目录](examples/06-can-bus/)、[工程资产目录](examples/07-buck-power/)、[工程资产目录](examples/08-rs485-modbus/) 和 [工程资产目录](examples/09-esp32s3-usb-pd/) 均包含 `.enet`、BOM、CPL、故障检查和预期换料报告。它们是离线演示和自动化回归输入，未经过打板、上电或 EMC 认证。

### 离线物料目录与局限

- 纯换料费预估 = 整单可完全替换的不同扩展料号数 × 每款单价。默认采用[历史调价公告](https://www.jlc.com/portal/factoryVisitDetails/36905)的 20 元演算。输入当期实际单价，库存、料差、双面、优惠与附加费另算。料种缩减率按有效 C 编号去重计算。
- 目录包含 150 条工程筛选记录，其中 19 条是本快照已核对的嘉立创条目，131 条是没有虚构 LCSC C 编号的人工复核候选。仅三组阻容允许计价。相同来源料号任一位置锁定、值或封装不符、耐压要求超限、分库冲突，均保留原料。CH340C/N、稳压器、接口、ESD/TVS、肖特基/快恢复二极管和 MOS/BJT 扩展料仅作对照，详见[原始资料](docs/SOURCES.md)与[目录代码](circuitguard/catalog.py)。
- 每项可替换记录会带出值、封装、额定值、库别与工艺复核说明。候选没有当前价格、库存或自动替换资格，禁止把模板筛选当作真实下单清单。
- 规则检查已给接线和参数。中心距不代表真实去耦回路，焊盘核对依赖用户给出的数量和标识。图中最多显示 18 件，优先关联位号并为可读性错开标签。未知条件须回到原理图、数据手册和产线复核。输出的 JSON 表达建议，不自动改线。
- 服务只绑定 IPv4 回环地址，不留上传文件。外部 Agent 可能把上下文发往其服务端，私有工程请使用本机命令行或经授权的离线客户端。

## MCP & Skill

从任意目录运行 `python3 <checkout>/mcp_server.py`。下面是通用 stdio 配置片段。把路径改成检出目录绝对路径，桌面客户端如找不到 Python 可将 command 改成解释器绝对路径。

```json
{
  "mcpServers": {
    "circuitguard-eda": {
      "command": "python3",
      "args": ["<checkout>/mcp_server.py"]
    }
  }
}
```

For a TOML-based MCP client such as Codex, use the equivalent entry below.

```toml
[mcp_servers.circuitguard-eda]
command = "python3"
args = ["<checkout>/mcp_server.py"]
```

复制 `skills/circuitguard-eda/` 整个目录到客户端技能目录，如项目的 `.claude/skills/` 或 `.agents/skills/`，再加载技能。Skill 提供审查流程，MCP 或本地 CLI 执行计算。试问「用 CircuitGuard-EDA 审查 03-rp2040，说明 SDA 和 SCL 各自的风险，生成 Markdown。」无需把文件路径交给工具。

| Tool | Arguments | Response |
|---|---|---|
| `list_rules` | `{}` | Check IDs, severity, names, repair guidance |
| `audit_schematic` | `{"example":"01-esp32"}` | Board, net coverage, findings, cost |
| `optimize_jlcpcb_bom` | `{"example":"05-rs485","fee":20}` | Catalog, substitutions, distinct SKUs, CNY |
| `check_usbc_power_tree` | `{"example":"04-pd"}` | USB, supply, capacitor findings |
| `generate_review_report` | `{"example":"03-rp2040","format":"md"}` | Text in md, html or csv |

The four design tools also accept inline `board`, `enet`, `bom_csv`, `netlist_csv` and `cpl_csv` in place of `example`. They reject file paths and URLs as design selectors. The stdio server uses newline-delimited JSON-RPC 2.0 and negotiates MCP through 2025-11-25.

### 嘉立创 EDA 专业版扩展

`jlc_eext/` 提供 `extension.json`、无依赖 `bridge.js`、TypeScript 契约和离线打包说明。扩展适配器读取当前原理图、BOM、CPL 后 POST 到本机 `/api/audit`，再调用宿主的位号高亮 API。运行时只接受 `127.0.0.1`、`localhost` 或 `[::1]` 的 HTTP 回环地址。它不会启动子进程、上传远程服务或修改原理图。详见 [`jlc_eext/README.md`](jlc_eext/README.md)。

## English

**CircuitGuard-EDA** is an offline preflight assistant for EasyEDA Pro and JLCPCB assembly. It inspects net connectivity, supply margins, placement data, high-speed interface contracts and parts lists. The agent explains evidence and proposes changes. All 42 checks and fee calculations run deterministically in Python. No external packages, keys, browser extensions or cloud services are required at runtime. The workbench and finding text are in Simplified Chinese.

### Run and import

1. From the checkout, run `python3 -m circuitguard.server` with Python 3.10 or newer. Open [the local desk](http://127.0.0.1:8765/) and select a board. Use `--port 8877` if needed. Press Ctrl+C to stop.
2. Select a finding to highlight its designators, read the observed net or voltage and copy the suggested JSON. The drawing is illustrative. It uses projected part centers or an automatic arrangement, showing up to 18 parts at once. All parts are reviewed.
3. Use **导入工程** to combine an EasyEDA Pro v2 ENET, BOM, pin list and centroid CSV. Add a board JSON overlay for logic pin names, power roles, ratings and manufacturing constraints. See the [schema and API](docs/SCHEMA.md). BOM alone cannot establish electrical connectivity.
4. Choose **导出结果** for Markdown, portable HTML or a candidate BOM CSV. The HTML is a single offline file with a clickable highlight list, copy-by-designator controls and a JLC SMT substitution pitfall table. Use the CLI examples above for automation. Default output is Markdown. A completed audit can contain errors, so inspect the JSON findings instead of relying on the exit status. For agent integration, use the shared MCP settings above and copy the complete skill directory into the client's project skills directory.

### Reproduce the engineering checks

Run `python3 -m circuitguard --example 01-esp32`. Repeat with `02-stm32` for reverse polarity, dropout, missing bypass and thermal-pad count, `03-rp2040` for I²C and crystal loading, `04-pd` for a missing PD controller connection and overvoltage, `05-rs485` for footprint and feeder optimization, `06-can-bus` for an isolated CAN node, `07-buck-power` for a 24V asynchronous buck, `08-rs485-modbus` for isolated RS485 protection, `09-esp32s3-usb-pd` for PD negotiation and RF keepout, `10-usbc-ethernet` for USB2 TVS and 90 Ω differential evidence, `11-rs485-industrial` for bias/termination and UART edge budgets, and `12-ethernet-thermal` for 100 Ω Ethernet pairs and junction temperature. The twelve offline circuit subsets use real component families where the snapshot is documented and mark all other parts for manual lookup. They have not been fabricated or bench tested. The import kit reproduces a missing second Rd, a stale centroid list after repair and then a corrected list.

The twelve projected savings are CNY 40, 20, 40, 0, 60, 40, 20, 40, 40, 0, 0 and 20 under a historical CNY 20 per unique fully replaced extended SKU. Pass `--fee` to match a quote. One-for-one substitutions may save a setup fee without reducing SKU count. The [offline catalog](docs/SOURCES.md) permits only three passive replacement pairs. Locked, unmatched or conflicting groups stay unchanged. No claim is made about current inventory, cross-market library membership, unit prices, coupons or multiple setups. Verify each candidate before ordering.

Missing electrical data is not a pass. Treat thresholds as review heuristics. Verify datasheets, footprints, clearances, thermal behavior and measurements before manufacturing. The local server does not store uploads. External model clients may transmit context. Keep private projects on authorized offline systems.

### Verification / 验证

```sh
python3 -m unittest discover -s tests -v
```

The standard library suite exercises both success and failure paths, all rules, twelve split-export round trips, a real stdio process, the `.eext` bridge contract and every web endpoint. Optional development checks use Node.js with Playwright and a Chromium binary, or the MCP TypeScript SDK v1. Run the browser test while the local server is up. Set `PORT`, `NODE_PATH` or `CHROMIUM_PATH` if your development environment needs them.

```sh
node tests/browser.cjs reports
node tests/mcp-client.cjs
```

The browser test switches all boards, opens findings, checks downloads and re-imports the repair kit at 1440×900 and 390×844. It blocks unexpected network destinations and fails on console errors, page exceptions or horizontal overflow.

[MIT License](LICENSE) · Independent project, no vendor affiliation.
