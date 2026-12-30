# CircuitGuard-EDA · 09 ESP32-S3 USB-C PD 诱骗与自动下载（RF 净空）

> 本案例是离线静态审图夹具，未打板、未上电、未做 EMC，也未在嘉立创 EDA 专业版桌面端实机导入。

## 预期工程复核

- **pd_input**：`{"normal_v":9.0,"controller_max_v":24.0,"derating_ratio":0.375,"status":"pass under 24V absolute maximum; confirm negotiated PDO and VBUS transient clamp"}`
- **buck_feedback**：`{"formula":"Vout=Vref×(1+Rtop/Rbot)","vref_v":0.8,"rtop_ohm":52300,"rbot_ohm":10000,"calculated_v":4.984,"target_v":5.0}`
- **buck_loss**：`{"formula":"P_loss=Pout×(1/η−1)","pout_w":3.25,"efficiency":0.92,"calculated_w":0.282609,"thermal_limit_w":0.5}`
- **ldo_loss**：`{"formula":"P_loss=(Vin−Vout)×I","vin_v":5.0,"vout_v":3.3,"current_a":0.18,"calculated_w":0.306,"thermal_limit_w":0.4}`
- **usb_pd**：`{"cc":"CH224K handles CC1/CC2; no blind external Rd","esd":"USBLC6-2SC6 on connector side before the series resistors"}`
- **auto_download**：`{"en_pullup_ohm":10000,"boot_pullup_ohm":10000,"transistors":["Q1","Q2"],"review":"Confirm DTR/RTS polarity against the selected USB-UART driver."}`
- **rf_keepout**：`{"clearance_mm":15,"keepout_mm":15,"status":"pass in layout preflight; verify copper, vias, battery and enclosure clearance in PCB editor"}`

## 静态审图发现

- 共 23 项，其中高危 19、提醒 0、降本 2、归并 2。
- DFM01 仅表示该位号仍需在下单前填入并核对真实 LCSC 编号，不等同于电气不安全。
- 所有 Vref、耐压降额和损耗数字均按上方公式复算，仍须对照最终芯片数据手册、PCB 走线和实测。
