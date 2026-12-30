# CircuitGuard-EDA PR2 changelog

**边界声明**：这是从 PR1 基线复制出的离线增量包。新目录使用本地分支 `feat/pr2-pro-workflow-and-ee-hardening`，未配置远端，也没有推送 GitHub。两块新案例、报告和扩展包均是静态离线验证，嘉立创 EDA 专业版桌面端实机导入仍待验证。

## 终审备注清零

- `examples/06-can-bus/fault_check.json` 与 `examples/07-buck-power/fault_check.json` 的 DFM01 汇总均移除已核对料号 `D2`，不再把 SS34/C8678 误列为缺失料号。

## 新增工业案例

- `08-rs485-modbus` 提供 24 V 输入、TPS5430 异步降压、隔离电源、MAX3485、ISO7721、SM712、偏置电阻和 120 Ω 终端。工程附有 Vref 反馈、Buck 损耗、偏置电流/功耗、终端功耗和隔离耐压复算记录。
- `09-esp32s3-usb-pd` 提供 CH224K 双 CC PD 诱骗、TPS62160 5 V 降压、AP2112K-3.3、ESP32-S3、CH340C 自动下载、DTR/RTS 三极管回路、USB ESD、USB 串联电阻和 2.4 GHz 天线净空。工程附有 PD 输入降额、两级电源损耗、自动下载和 RF 净空复核记录。
- 两块新板都带根 JSON、`.enet`、BOM、CPL、`fault_check.json` 和 `expected_review.md`。真实 LCSC 编号未核对的器件保持空白并由 DFM01 明示，不虚构采购数据。

## 规则、报告与扩展流

- 新增 RF01 天线净空规则，默认要求 `keepout_mm` 与 `clearance_mm` 均至少 15 mm。
- 扩展数字字段支持功率额定值、工作电流、TVS 耐压、净空和隔离耐压，输入仍执行有限值校验。
- HTML 报告升级为单文件离线审图页，包含一键高亮清单、复制位号按钮、审图卡片定位和立创 SMT 换料避坑对照表。报告无外部脚本、图片或网络连接。
- 新增 `jlc_eext/validate_bundle.py`，可在本机校验扩展清单、入口、回环地址、文件大小、ZIP 成员和路径安全，并生成 `.eext`。脚本明确把桌面端导入标记为待验证，不模拟宿主成功。

## 回归与交付

- 回归单测覆盖 9 个案例的拆分导出一致性、新案例电气公式和边界、USB-PD CC 处理、RF 净空、报告交互、隐私转义、`.eext` 打包复开和故障清单一致性。
- 本地语义化提交只包含 PR2 工程内容，不包含审核代号、凭据、PII 或远端地址。
