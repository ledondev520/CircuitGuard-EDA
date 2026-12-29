# CircuitGuard-EDA PR1 changelog

Branch `feat/pr1-basic-lib-eext-and-ui` is a local-only upgrade based on v1 commit `c30c4de`. The v1 checkout remains untouched and no remote push was attempted.

## 物料与换料引擎

- 离线目录从 19 条快照记录扩为 146 条工程筛选记录，包含 0402/0603/0805 阻容、ESD/TVS、肖特基/快恢复二极管、AMS1117/ME6211/RT9013/AP2112、USB-C/I²C/CAN/RS485、N-MOS/P-MOS/BJT 等族。
- 19 条记录来自仓库已有来源链接。127 条扩展候选不填未经核验的 LCSC C 编号，不填价格和库存，不具备自动换料资格。
- 保留并强化原有 3 组阻容自动替换。每个替换返回值与封装、额定值、生产库别、手册和安全边界复核说明。
- 新增 `bom_comparison()` 与报告中的 BOM 前后对比，逐行给出变更状态和工程校核边界。

## EDA 生态桥接

- 新增 `jlc_eext/extension.json`、`bridge.js`、`bridge.d.ts` 和离线打包说明。
- 桥接层合并当前原理图、BOM、CPL 的位号、引脚网络和坐标，POST 到本机 CircuitGuard HTTP 服务，再将所有发现位号交给宿主高亮 API。
- 默认网络白名单仅允许本机回环地址。桥接层没有 npm 运行时依赖，不启动子进程，不访问远端服务。

## 新案例

- 新增 `06-can-bus` 工业 CAN 总线隔离节点，包含 24V 输入、隔离电源、CAN TVS、终端和复核缺口。
- 新增 `07-buck-power` 24V→5V/3.3V 同步降压板，包含输入浪涌、反馈/使能电阻、耐压降额和热校核缺口。
- 两个案例均附根工程 JSON、`.enet`、BOM、CPL、`fault_check.json` 和 `expected_review.md`，总案例数从 5 增至 7。

## 规则与 UI

- 删除规则代码中不可达的 `VDD#` 前缀分支，保留数字后缀归一化并新增回归单测。
- 器件标签从固定 6 字符改为按型号宽度自适应，`MAX3485ESA` 完整展示。
- 网络示意图给位号标签增加不透明背景，避免 390px 移动布局中 CH224K 等连线穿过文字。
- 建议变更 JSON 增加展开/收起、`aria-expanded` 和独立复制按钮，保留自动换行与键盘焦点。
- 移动输入控件字号提升到 16px 并启用 `touch-action: manipulation`。
