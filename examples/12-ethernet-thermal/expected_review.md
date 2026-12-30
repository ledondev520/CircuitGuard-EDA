# CircuitGuard-EDA 12-ethernet-thermal

该夹具是离线静态工程演示，PR3 电气契约正例不应产生新增 USB/ESD/差分/总线/热规则。
未在 docs/SOURCES.md 核验的料号保持空白，预期由 DFM01 提醒人工补齐：J1, J2, U1, U3, D1, D2, L1, R1, C1。
故障注入由 tests/test_pr3_electrical.py 复制并修改单个字段复现，采购料号与数据手册仍需投产前复核。
