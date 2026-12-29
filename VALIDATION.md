# PR1 validation record

## Scope

- Worktree: local `feat/pr1-basic-lib-eext-and-ui`
- Base: v1 `c30c4de`
- Source protection: v1 status stayed clean throughout. PR1 has no configured remote and was not pushed.
- Runtime dependency policy: Python standard library and browser-native APIs only.

## Automated checks

| Check | Result |
|---|---|
| `python3 -m unittest discover -s tests -q -b` | PASS, 57 tests |
| `python3 -m compileall -q circuitguard mcp_server.py` | PASS |
| `node --check jlc_eext/bridge.js` | PASS |
| `node --check circuitguard/web/app.js` | PASS |
| `python3 deploy/repo-gate PR1 --changed-only` | PASS, 30 paths, 0 findings |
| Secret, email and user-path scan on source files | PASS, no hits |

The Python suite covers all 7 cases, split ENET/BOM/CPL round trips, catalog provenance and safety boundaries, the VDD suffix regression, the `.eext` bridge contract, MCP newline-delimited JSON-RPC initialize/list/call/error recovery, HTTP endpoints and UI source contracts. The endpoint smoke check returned all 7 examples with expected cost outputs of ¥40, ¥20, ¥40, ¥0, ¥60, ¥40 and ¥60.

## Optional checks unavailable in this checkout

- `node tests/browser.cjs` was not run to completion because the checkout does not contain the optional `playwright` module.
- `node tests/mcp-client.cjs` was not run to completion because the optional `@modelcontextprotocol/sdk` module is absent. The in-repo Python MCP process test did run as part of the 57-test suite.

These are environment limitations rather than application failures. The dependency-free static UI contract and loopback HTTP smoke checks remain green.

## Artifacts

- [`PR1_CHANGELOG.md`](PR1_CHANGELOG.md)
- [`jlc_eext/README.md`](jlc_eext/README.md)
- [`examples/06-can-bus/`](examples/06-can-bus/)
- [`examples/07-buck-power/`](examples/07-buck-power/)
- [`SHA256SUMS.txt`](SHA256SUMS.txt)
