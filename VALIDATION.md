# PR2 validation record

## Scope and boundary

- Worktree: local `feat/pr2-pro-workflow-and-ee-hardening` based on the PR1 checkout.
- Source protection: the PR1 checkout was left clean. PR2 has no configured remote and no push was attempted.
- Runtime dependency policy: Python standard library and browser-native APIs only. The `.eext` package remains an offline reference adapter and has not been loaded in the 嘉立创 EDA professional desktop application.

## Automated checks

| Check | Result |
|---|---|
| `python3 -m unittest discover -s tests -q -b` | PASS, 87 tests |
| `python3 -m compileall -q circuitguard mcp_server.py jlc_eext/validate_bundle.py` | PASS |
| `node --check jlc_eext/bridge.js` | PASS |
| `node --check circuitguard/web/app.js` | PASS |
| `node --check tests/browser.cjs` | PASS |
| `node --check tests/mcp-client.cjs` | PASS |
| `python3 jlc_eext/validate_bundle.py --output /tmp/circuitguard-eda-pr2.eext` | PASS, 5 safe members |
| `python3 jlc_eext/validate_bundle.py --check-archive /tmp/circuitguard-eda-pr2.eext` | PASS, desktop import remains unverified |
| `git diff --check` | PASS |
| `sha256sum -c SHA256SUMS.txt` | PASS, see the self-excluding manifest |
| Source privacy/path scan | PASS, no user paths, secrets or email addresses. Existing public documentation links remain unchanged |

The Python suite covers all 9 examples, ENET/BOM/CPL round trips, the 31-rule registry, electrical boundary formulas, the RF keepout boundary, the interactive HTML report contract, the `.eext` bundle validator, the MCP process, loopback HTTP endpoints and UI source contracts. Optional Playwright and TypeScript MCP client runs remain environment-dependent and are not used as evidence of desktop EDA import.

The two new cases intentionally leave unverified LCSC fields blank. Their DFM01 findings are procurement metadata reminders. The Vref, voltage derating, bias/termination power and regulator loss values are deterministic fixture calculations, not bench measurements or manufacturing approval.

## Reproduction

```sh
python3 -m unittest discover -s tests -q -b
python3 -m compileall -q circuitguard mcp_server.py jlc_eext/validate_bundle.py
node --check jlc_eext/bridge.js
node --check circuitguard/web/app.js
node --check tests/browser.cjs
node --check tests/mcp-client.cjs
python3 jlc_eext/validate_bundle.py --output /tmp/circuitguard-eda-pr2.eext
python3 jlc_eext/validate_bundle.py --check-archive /tmp/circuitguard-eda-pr2.eext
git diff --check
sha256sum -c SHA256SUMS.txt
```

The final artifact is local-only. No email, submission or remote Git operation was sent.
