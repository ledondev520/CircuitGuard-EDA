# CircuitGuard-EDA PR3 validation record

## Scope and boundary

- This is an independent local PR3b repository seeded from the PR2b tree. The PR3 directory and main repository were not edited.
- Public `main` was queried read-only at the documented commit. This batch has no remote, no push and no pull request.
- The `.eext` adapter is contract-checked and ZIP-checked locally. It was not loaded in the 嘉立创 EDA Pro desktop application, so desktop import is explicitly unverified.
- The twelve examples are offline static design fixtures. The three PR3 fixtures include positive inputs and single-field negative mutations. They are not fabrication, power-on, EMC or procurement approval evidence.

## Automated checks

| Check | Result |
|---|---|
| `python3 -m unittest discover -s tests -q -b` | PASS, 108 tests |
| `python3 -m compileall -q circuitguard mcp_server.py jlc_eext/validate_bundle.py work/build_pr3_assets.py` | PASS |
| `node --check jlc_eext/bridge.js` | PASS |
| `node --check circuitguard/web/app.js` | PASS |
| `node --check tests/browser.cjs` | PASS |
| `node --check tests/mcp-client.cjs` | PASS |
| `python3 jlc_eext/validate_bundle.py --output artifacts/circuitguard-eda-pr3.eext` | PASS |
| `python3 jlc_eext/validate_bundle.py --check-archive artifacts/circuitguard-eda-pr3.eext` | PASS |
| `git diff --check 869dc1f..HEAD` | PASS, exit 0 |
| `sha256sum -c SHA256SUMS.txt` | PASS, self-excluding manifest |
| Git author/committer scan | PASS, canonical CircuitGuard-EDA identity only |
| PII/path/secret scan | PASS, no personal paths, credentials or real email addresses |
| `chrome-headless` workbench at 1440×900 and 390×844 | PASS, 12 examples, 42 rules, no page error. At 390×844 document `scrollWidth=390` and every case button keeps full text in a horizontal scroller. At 1440×900 document `scrollWidth=1440`. Detailed screenshots remain outside the code submission. |

## PR3 evidence

- `tests/test_pr3_electrical.py` checks the formulas directly, positive no-new-rule cases, ENET/BOM/CPL round trips, exact fault designators, formula values, thermal junction temperature and fixture receipts.
- `examples/10-usbc-ethernet/fault_check.json` records VBUS `V_RWM` failure, ESD `V_C` failure and USB2 impedance failure.
- `examples/11-rs485-industrial/fault_check.json` records RS485 idle-bias failure, UART RC edge failure and 120 Ω impedance failure.
- `examples/12-ethernet-thermal/fault_check.json` records Buck `Tj` failure, Ethernet ESD distance failure, 100 Ω impedance failure and the TVS clamp-versus-downstream-voltage failure.
- `artifacts/pr3-fault-preview.html` and `artifacts/pr3-fault-preview.png` demonstrate the expandable RS485 electrical calculation block. Temporary headless DOM and screenshots are kept outside the code submission.

## Reproduction

```sh
python3 -m unittest discover -s tests -q -b
python3 -m compileall -q circuitguard mcp_server.py jlc_eext/validate_bundle.py work/build_pr3_assets.py
node --check jlc_eext/bridge.js
node --check circuitguard/web/app.js
python3 jlc_eext/validate_bundle.py --output artifacts/circuitguard-eda-pr3.eext
python3 jlc_eext/validate_bundle.py --check-archive artifacts/circuitguard-eda-pr3.eext
sha256sum -c SHA256SUMS.txt
git diff --check 869dc1f..HEAD
```

The final artifact is local-only. No email, submission or remote Git operation was sent.
