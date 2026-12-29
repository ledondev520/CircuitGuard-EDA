# CircuitGuard-EDA `.eext` 骨架

此目录是嘉立创 EDA 专业版的离线扩展骨架。`extension.json` 声明命令和仅限本机的网络白名单，`bridge.js` 不依赖 npm 包或远端脚本。

## 导入与运行

1. 以 `jlc_eext/` 为扩展根目录导入专业版扩展管理器，入口为 `bridge.js`。
2. 先在本机启动 `python3 -m circuitguard.server`。
3. 通过扩展命令调用宿主适配器的 `getCurrentDocument()`。适配器返回 `schematic`、`bom`、`cpl` 和可选 `rails`，桥接层会合并位号、引脚网络与坐标。
4. `reviewCurrentDesign()` 默认 POST 到 `127.0.0.1` 或 `localhost` 的 CircuitGuard HTTP 接口，收到结果后调用 `highlightDesignators()` 回显所有发现位号。若宿主提供本机 MCP HTTP 代理，可传 `{transport: "mcp", endpoint: "http://127.0.0.1:8765/mcp"}`，桥接会按 JSON-RPC `tools/call` 调用 `audit_schematic`。仓库自带的 `mcp_server.py` 仍是 stdio 进程，扩展不会自行启动它。

宿主 API 在不同版本可能使用不同命名，扩展把差异压缩在适配器内。桥接层支持 `selection.select(refs)` 和 `select(refs)` 作为高亮回退。MCP stdio 仍由仓库根目录的 `mcp_server.py` 提供，扩展运行时不启动子进程。

## 离线打包

```sh
cd jlc_eext
zip -X -r ../circuitguard-eda-pr1.eext extension.json bridge.js bridge.d.ts README.md
unzip -t ../circuitguard-eda-pr1.eext
```

压缩包只包含本目录文件。导入前应在目标 EDA 版本的扩展管理器中检查 `manifestVersion`、权限和本机回环白名单。任何真实工程仍应保存原始 `.enet`、BOM、CPL 和审查回执。
