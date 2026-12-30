# CircuitGuard-EDA · 09 ESP32-S3 USB-C PD 诱骗与自动下载（串阻 / 交叉耦合 / IPEX 模组）

> 本案例是离线静态审图夹具，未打板、未上电、未做 EMC，也未在嘉立创 EDA 专业版桌面端实机导入。

## 本轮硬件核销

- U3 AP2112K-3.3 的 EN 接 `SYS_5V`，不再从自身 `3V3` 输出自举。
- Q1/Q2 按交叉耦合拓扑布线，Q1/Q2 基极分别经 R3/R4 10 kΩ 串联限流。U5 TXD/RXD 与 U4 U0RXD/U0TXD 交叉连接。
- USB_DP/USB_DM 必须分别经过 R5/R6 22 Ω 才到 ESP_USB_DP/ESP_USB_DM。
- CH224K 使用 `ESSOP-10`，CFG1/CFG2 各有明确 100 kΩ 下拉并声明 9 V 目标。TPS62160 使用 `WSON-8`。
- C1 为 1 µF，配 R1=10 kΩ 得 τ=10 ms。U4 为 `ESP32-S3-WROOM-1U`，已移除冲突的单节点 PCB 天线。

## 工程复核
- **pd_input**：`{"normal_v":9.0,"controller_max_v":24.0,"derating_ratio":0.375,"status":"pass under 24V absolute maximum; confirm negotiated PDO and VBUS transient clamp"}`
- **buck_feedback**：`{"formula":"Vout=Vref×(1+Rtop/Rbot)","vref_v":0.8,"rtop_ohm":52300,"rbot_ohm":10000,"calculated_v":4.984,"target_v":5.0}`
- **buck_loss**：`{"formula":"P_loss=Pout×(1/η−1)","pout_w":3.25,"efficiency":0.92,"calculated_w":0.282609,"thermal_limit_w":0.5}`
- **ldo_loss**：`{"formula":"P_loss=(Vin−Vout)×I","vin_v":5.0,"vout_v":3.3,"current_a":0.18,"calculated_w":0.306,"thermal_limit_w":0.4}`
- **usb_pd**：`{"cc":"CH224K handles CC1/CC2; no blind external Rd","esd":"USBLC6-2SC6 on connector side before the series resistors","target_v":9.0,"cfg1_cfg2":"CFG1_9V and CFG2_9V each have an explicit 100k pulldown to GND","controller_package":"ESSOP-10","configuration_status":"9V target declared, verify the final CH224K datasheet profile before release"}`
- **auto_download**：`{"en_pullup_ohm":10000,"boot_pullup_ohm":10000,"transistors":["Q1","Q2"],"base_series_resistors":{"Q1":"R3=10k from DTR to Q1.B","Q2":"R4=10k from RTS to Q2.B"},"connections":["Q1.E -> RTS, Q1.B <- R3 <- DTR, Q1.C -> ESP_EN","Q2.E -> DTR, Q2.B <- R4 <- RTS, Q2.C -> GPIO0"],"uart":"U5.TXD -> U4.U0RXD (UART_RX); U5.RXD -> U4.U0TXD (UART_TX)","review":"交叉耦合按官方自动下载拓扑表达，仍需按选定驱动器极性做板级实测。"}`
- **rf_keepout**：`{"module":"ESP32-S3-WROOM-1U","interface":"IPEX","status":"pass: no conflicting single-node PCB antenna RF_CHIP/R7/A1 remains","review":"确认 IPEX 同轴、匹配网络、屏蔽件和外壳净空，做整机 OTA/EMC 复核"}`
- **reset_delay**：`{"r1_ohm":10000,"c1_uF":1.0,"tau_ms":10.0,"minimum_c1_uF":1.0,"minimum_tau_ms":5.0,"formula":"τ=R1×C1=10kΩ×1µF=10ms","status":"pass"}`

## 静态审图发现
- 共 25 项，其中高危 21、提醒 0、降本 2、归并 2。
- 缺失 LCSC 料号仍表示下单前需要人工核对，不能把离线夹具当作已采购证明。
- 所有 Vref、耐压降额、损耗和时序数字均按当前字段复算，仍须对照最终芯片数据手册、PCB 走线和实测。
