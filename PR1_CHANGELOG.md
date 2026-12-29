# CircuitGuard-EDA PR1 changelog

**边界声明**：当前 `.eext` 是离线参考适配扩展包，已通过 Node/Python 契约与回环拦截集成测试，尚未在嘉立创 EDA 专业版桌面端实机加载验证，实机导入验证列为后续 PR。

Branch `feat/pr1-basic-lib-eext-and-ui` is a local-only upgrade based on v1 commit `c30c4de`. The v1 checkout remains untouched and no remote push was attempted.

## 物料与换料引擎

- 离线目录从 19 条快照记录扩为 150 条工程筛选记录，包含 0402/0603/0805 阻容、ESD/TVS、肖特基/快恢复二极管、AMS1117/ME6211/RT9013/AP2112、USB-C/I²C/CAN/RS485、N-MOS/P-MOS/BJT 等族。
- 19 条记录来自仓库已有来源链接。131 条扩展候选不填未经核验的 LCSC C 编号，不填价格和库存，不具备自动换料资格。
- 保留并强化原有 3 组阻容自动替换。每个替换返回值与封装、额定值、生产库别、手册和安全边界复核说明。
- 新增 `bom_comparison()` 与报告中的 BOM 前后对比，逐行给出变更状态和工程校核边界。

## EDA 生态桥接

- 新增 `jlc_eext/extension.json`、`bridge.js`、`bridge.d.ts` 和离线打包说明。
- 桥接层合并当前原理图、BOM、CPL 的位号、引脚网络和坐标，POST 到本机 CircuitGuard HTTP 服务，再将所有发现位号交给宿主高亮 API。
- 默认网络白名单仅允许本机回环地址。桥接层没有 npm 运行时依赖，不启动子进程，不访问远端服务。

## 新案例

- 新增 `06-can-bus` 工业 CAN 总线隔离节点，包含 24V 输入、隔离电源、CAN TVS、终端和复核缺口。
- 新增 `07-buck-power` 24V→5V/3.3V 异步降压板，包含输入浪涌、反馈/使能电阻、耐压降额、续流肖特基、自举电容和热校核缺口。
- 两个案例均附根工程 JSON、`.enet`、BOM、CPL、`fault_check.json` 和 `expected_review.md`，总案例数从 5 增至 7。

## 规则与 UI

- 删除规则代码中不可达的 `VDD#` 前缀分支，保留数字后缀归一化并新增回归单测。
- 器件标签从固定 6 字符改为按型号宽度自适应，`MAX3485ESA` 完整展示。
- 网络示意图给位号标签增加不透明背景，避免 390px 移动布局中 CH224K 等连线穿过文字。
- 建议变更 JSON 增加展开/收起、`aria-expanded` 和独立复制按钮，保留自动换行与键盘焦点。
- 移动输入控件字号提升到 16px 并启用 `touch-action: manipulation`。

## Final hardware and bridge repair increment

- Buck 与 LDO 分开计算。Buck 使用 `Pout × (1/η − 1)`，示例明确 `η=0.88` 和热预算，不再套用 LDO dropout 公式。
- 两套工业板改用 TPS5430DDAR 36V 输入异步级，06 增加 B0505S-1WR3 隔离电源、TJA1050T、独立 CAN 端子和 ISO 电源域，07 修正 TVS 极性、SW→L1→5V 回路、1.221V Vref 与 30.9k/10k 反馈和 EN 安全。
- `.eext` manifest 改为嘉立创扩展结构，补 `uuid`、`engines.eda`、`entry` 和 `headerMenus`。运行时严格拦截非 HTTP 回环地址，保留 CPL 层和角度并避免空 BOM 字段覆盖原理图。
- VDD1/VDD2 与 VDD# 后缀规则补齐，VDD_ENABLE/VDD_SENSE/VDD_FB/VDD_SW/VDD_FLAG 排除。`bom_comparison()` 接受 raw board，7 个案例都做 JSON 与 ENET/BOM/CPL/overlay findings 一致性回归。
