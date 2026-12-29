# PR1 validation record

**边界声明**：当前 `.eext` 是离线参考适配扩展包，已通过 Node/Python 契约与回环拦截集成测试，尚未在嘉立创 EDA 专业版桌面端实机加载验证，实机导入验证列为后续 PR。

## Scope

- Worktree: local `feat/pr1-basic-lib-eext-and-ui`
- Base: v1 `c30c4de`
- Source protection: v1 status stayed clean throughout. PR1 has no configured remote and was not pushed.
- Runtime dependency policy: Python standard library and browser-native APIs only.

## Automated checks

| Check | Result |
|---|---|
| `python3 -m unittest discover -s tests -q -b` | PASS, 64 tests |
| `python3 -m compileall -q circuitguard mcp_server.py` | PASS |
| `node --check jlc_eext/bridge.js` | PASS |
| `node --check circuitguard/web/app.js` | PASS |
| Secret, email and user-path scan on source files | PASS, no hits |

The Python suite covers all 7 cases, split ENET/BOM/CPL/overlay round trips, catalog provenance and safety boundaries, separate Buck efficiency loss and LDO dropout models, the VDD suffix regression, the `.eext` bridge contract, loopback rejection, CPL unit normalization and end-to-end DFM06/DFM07 findings, MCP newline-delimited JSON-RPC initialize/list/call/error recovery, HTTP endpoints and UI source contracts. The endpoint smoke check returned all 7 examples with expected cost outputs of ¥40, ¥20, ¥40, ¥0, ¥60, ¥40 and ¥20.

A live loopback check also called `reviewCurrentDesign()` against the local HTTP server, received findings and highlighted `J1`, then rejected `https://evil.example/steal` before any request was made.

The independent checkout can reproduce the source checks without a parent-repository script.

```sh
python3 -m unittest discover -s tests -q -b
python3 -m compileall -q circuitguard mcp_server.py
node --check jlc_eext/bridge.js
node --check circuitguard/web/app.js
git diff --check main..HEAD
git diff --name-only main..HEAD | wc -l
sha256sum -c SHA256SUMS.txt
python3 - <<'PY'
import subprocess
terms = ("/" + "Users/", "/" + "home/", "/" + "private/", "BEGIN " + "PRIVATE KEY",
         "AK" + "IA", "AI" + "za", "github_" + "pat", "sk-" + "proj-")
text = subprocess.check_output(["git", "grep", "-n", "-I", "--", ".", ":!*.pyc"], text=True, stderr=subprocess.DEVNULL)
hits = [line for line in text.splitlines() if any(term in line for term in terms)]
raise SystemExit("\n".join(hits) if hits else 0)
PY
```

The last source scan is expected to return no matches. The final `git diff --name-only main..HEAD` count is 44 changed paths.

## Optional checks unavailable in this checkout

- `node tests/browser.cjs` was not run to completion because the checkout does not contain the optional `playwright` module.
- `node tests/mcp-client.cjs` was not run to completion because the optional `@modelcontextprotocol/sdk` module is absent. The in-repo Python MCP process test did run as part of the 64-test suite.

These are environment limitations rather than application failures. The dependency-free static UI contract and loopback HTTP smoke checks remain green.

## Artifacts

- [`PR1_CHANGELOG.md`](PR1_CHANGELOG.md)
- [`jlc_eext/README.md`](jlc_eext/README.md)
- [`examples/06-can-bus/`](examples/06-can-bus/)
- [`examples/07-buck-power/`](examples/07-buck-power/)
- [`SHA256SUMS.txt`](SHA256SUMS.txt)
