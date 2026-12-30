# CircuitGuard-EDA 11-rs485-industrial

该夹具是离线静态工程演示，PR3 电气契约正例不应产生新增 USB/ESD/差分/总线/热规则。
未在 docs/SOURCES.md 核验的料号保持空白，预期由 DFM01 提醒人工补齐：J1, U2, R1, R2, R3, R4, D1。
故障注入由 tests/test_pr3_electrical.py 复制并修改单个字段复现，采购料号与数据手册仍需投产前复核。
