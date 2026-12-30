# PR2b validation record

## Scope and boundary

- Worktree: independent local repository `batch_20261230_circuitguard_pr2b`, copied from the PR2 baseline.
- Source protection: `batch_20261230_circuitguard_pr2` was not edited. The new repository has no configured remote and no push was attempted.
- Privacy: every reachable Git commit is rewritten to `CircuitGuard-EDA <noreply@circuitguard.invalid>` for both author and committer. No personal path, credential, email or external submission is included in the deliverable.
- Runtime boundary: Python standard library and browser-native APIs only. The `.eext` package remains an offline reference adapter and has not been loaded in the 嘉立创 EDA professional desktop application.

## Automated checks

| Check | Result |
|---|---|
| `python3 -m unittest discover -s tests -q -b` | PASS, 95 tests |
| `python3 -m compileall -q circuitguard mcp_server.py jlc_eext/validate_bundle.py` | PASS |
| `node --check jlc_eext/bridge.js` | PASS |
| `node --check circuitguard/web/app.js` | PASS |
| `node --check tests/browser.cjs` | PASS |
| `node --check tests/mcp-client.cjs` | PASS |
| `python3 jlc_eext/validate_bundle.py --output /tmp/circuitguard-eda-pr2b.eext` | PASS |
| `python3 jlc_eext/validate_bundle.py --check-archive /tmp/circuitguard-eda-pr2b.eext` | PASS |
| `git diff --check` | PASS |
| `sha256sum -c SHA256SUMS.txt` | PASS, self-excluding manifest |
| Git author/committer scan | PASS, one canonical CircuitGuard-EDA identity |
| PII/path/secret scan | PASS, no personal paths, credentials or real email addresses |

The Python suite covers all 9 examples, ENET/BOM/CPL round trips, electrical boundary formulas, the updated RS485 bias and termination calculation, the LDO enable rail, automatic-download cross-coupling and UART cross wiring, USB series resistors, package and CFG checks, reset delay, external-antenna cleanup, interactive HTML reports, the `.eext` validator, MCP process, loopback endpoints, UI source contracts and Git identity privacy.

The two industrial cases intentionally leave unverified LCSC fields blank. DFM01 remains a procurement metadata reminder. The Vref, voltage derating, bias/termination power and timing values are deterministic fixture calculations, not bench measurements or manufacturing approval.

## Reproduction

```sh
python3 -m unittest discover -s tests -q -b
python3 -m compileall -q circuitguard mcp_server.py jlc_eext/validate_bundle.py
for file in jlc_eext/bridge.js circuitguard/web/app.js tests/browser.cjs tests/mcp-client.cjs; do node --check "$file"; done
python3 jlc_eext/validate_bundle.py --output /tmp/circuitguard-eda-pr2b.eext
python3 jlc_eext/validate_bundle.py --check-archive /tmp/circuitguard-eda-pr2b.eext
git diff --check
sha256sum -c SHA256SUMS.txt
git log --format='%an <%ae> | %cn <%ce>'
```

The final artifact is local-only. No email, submission or remote Git operation was sent.
