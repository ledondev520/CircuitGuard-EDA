# CircuitGuard-EDA `.eext` 骨架

**边界声明**：当前 `.eext` 是离线参考适配扩展包，已通过 Node/Python 契约与回环拦截集成测试，尚未在嘉立创 EDA 专业版桌面端实机加载验证，实机导入验证列为后续 PR。

此目录按嘉立创 EDA 专业版扩展清单结构提供 `uuid`、`engines.eda`、`entry` 和 `headerMenus`。`uuid` 留空，导入 SDK 构建或上架前由官方流程生成或回填。`bridge.js` 为原生 ES Module，不依赖 npm 包或远端脚本。

## 导入与运行

1. 以 `jlc_eext/` 为扩展根目录导入专业版扩展管理器，入口为 `bridge.js`。首次正式导入前按 SDK 流程生成 UUID。
2. 先在本机启动 `python3 -m circuitguard.server`。
3. 通过扩展命令调用宿主适配器的 `getCurrentDocument()`。适配器返回 `schematic`、`bom`、`cpl` 和可选 `rails`，桥接层会合并位号、引脚网络与坐标。
4. `reviewCurrentDesign()` 默认 POST 到 `127.0.0.1` 或 `localhost` 的 CircuitGuard HTTP 接口，收到结果后调用 `highlightDesignators()` 回显所有发现位号。运行时会拒绝所有非 HTTP 回环地址，包括 `https://evil.example`。允许的目标仅是 `http://127.0.0.1:*`、`http://localhost:*` 和 `http://[::1]:*`。
5. 若宿主提供本机 MCP HTTP 代理，可传 `{transport: "mcp", endpoint: "http://127.0.0.1:8765/mcp"}`，桥接会按 JSON-RPC `tools/call` 调用 `audit_schematic`。仓库自带的 `mcp_server.py` 仍是 stdio 进程，扩展不会自行启动它。

宿主 API 在不同版本可能使用不同命名，扩展把差异压缩在适配器内。桥接层支持 `selection.select(refs)` 和 `select(refs)` 作为高亮回退。CPL 的 `Layer` 与 `Rotation` 会保留到 `position.side` 与 `position.rotation`，存在 CPL 时会把 `board.has_cpl` 设为 `true`。BOM 空字段不会覆盖原理图已有值。

## 离线打包

```sh
cd jlc_eext
python3 validate_bundle.py --output ../circuitguard-eda-pr2.eext
python3 validate_bundle.py --check-archive ../circuitguard-eda-pr2.eext
```

`validate_bundle.py` 只做离线清单、入口、文件路径、大小、ZIP 成员和回环地址校验。它不会伪造嘉立创 EDA 的宿主 API 结果，也不宣称已在专业版桌面端实机导入。当前实机导入状态仍是待验证。压缩包只包含本目录的五个声明文件。导入前应在目标 EDA 版本的扩展管理器中检查 `extension.json`、菜单注册和本机回环白名单。任何真实工程仍应保存原始 `.enet`、BOM、CPL 和审查回执。
