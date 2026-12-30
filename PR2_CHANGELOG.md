# CircuitGuard-EDA PR2b changelog

## 交付边界

本目录是从 `batch_20261230_circuitguard_pr2` 复制出的独立本地仓库。基准目录保持只读，当前仓库未配置远端、未推送、未发送邮件或提交嘉立创 EDA。所有案例仍是离线静态审图夹具，未打板、未上电、未做 EMC，也未声称桌面端导入成功。

## r250 阻塞核销

- `08-rs485-modbus` 的 D2 改为 `SS34 / C8678`，额定 3 A / 40 V，输入路径固定为 `J1.+ -> VIN_RAW -> D2.A -> D2.K -> VBUS`，没有 `J1.+ -> VBUS` 旁路。
- U3 改为 5 V `MAX485ESA` 并供电于 `ISO_5V`。U4 改为 `ISO7731DW` 宽体 SOIC-16W 三通道隔离器，TXD、DE_RE 从 MCU 侧到隔离侧，RXD 从隔离侧回 MCU 侧，DE/RE 使用 `DE_RE_ISO` 同一确定网络。
- RS485 偏置复算计入 120 Ω 终端，`5/(680+120+680) = 3.378 mA`，空闲压差约 `0.405 V`。终端电阻使用 `R1206-1/2W`，额定 0.5 W。
- `09-esp32s3-usb-pd` 的 AP2112K-3.3 EN 改接 `SYS_5V`。Q1/Q2 按交叉耦合拓扑布线，Q1/Q2 基极分别经 R3/R4 的 10 kΩ 串联电阻接 DTR/RTS，Q1/Q2 发射极接 RTS/DTR，集电极接 `ESP_EN`/`GPIO0`。
- CH340C 的 TXD/RXD 交叉连接到 ESP32-S3 的 U0RXD/U0TXD。USB_DP/USB_DM 严格经过 R5/R6 22 Ω 后接 `ESP_USB_DP`/`ESP_USB_DM`。
- CH224K 封装改为 `ESSOP-10`，CFG1/CFG2 各有明确 100 kΩ 下拉并声明 9 V 目标。TPS62160 封装改为 `WSON-8`。
- C1 改为 1 µF，R1=10 kΩ，复位延时 τ=10 ms。U4 改为 `ESP32-S3-WROOM-1U`，移除冲突的单节点 PCB 天线 `RF_CHIP/R7/A1`。

## 派生资产与回归

两个案例均重建 `board.json`、`board.enet`、`netlist.enet`、`bom.csv`、`cpl.csv`、`fault_check.json`、`expected_review.md` 和 `report.html`。新增回归覆盖防反接串联、5 V 收发器与三通道隔离、偏置电流、LDO EN 防死锁、自动下载交叉耦合基极限流、UART 交叉、USB 串阻、封装与 CFG 下拉、复位 τ、外置天线冲突清理和 Git 历史作者隐私。

未核验的采购料号继续留空并由 DFM01 提醒，`C8678` 仅用于已指定的 SS34。所有工程数字仍需对照最终芯片数据手册、PCB 走线与实测。
