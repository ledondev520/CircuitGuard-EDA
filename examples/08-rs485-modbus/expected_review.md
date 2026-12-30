# CircuitGuard-EDA · 08 工业隔离 RS485 Modbus 节点（SS34 防反接 / 5V 收发器 / 三通道隔离）

> 本案例是离线静态审图夹具，未打板、未上电、未做 EMC，也未在嘉立创 EDA 专业版桌面端实机导入。

## 本轮硬件核销

- D2 使用 `SS34 / C8678`，串联路径为 `J1.+ -> VIN_RAW -> D2.A -> D2.K -> VBUS`，不存在输入到 VBUS 的旁路。
- U3 使用 5V `MAX485ESA`，U4 使用 3 通道 `ISO7731DW`。TXD、DE_RE 同侧送往隔离侧，RXD 从隔离侧回 MCU 侧。
- DE/RE 共用 `DE_RE_ISO`，没有悬空的 `DE_ISO` 或 `RE_ISO` 单节点。
- 偏置电流计入 120Ω 终端，`5/(680+120+680)=3.378 mA`，空闲压差约 `0.405 V`。终端电阻为 `R1206-1/2W`，额定功率 0.5 W。

## 工程复核
- **input_derating**：`"VBUS=24V < 0.8×36V=28.8V, 33V TVS standoff leaves normal 9V margin"`
- **buck_feedback**：`{"formula":"Vout=Vref×(1+Rtop/Rbot)","vref_v":1.221,"rtop_ohm":30900,"rbot_ohm":10000,"calculated_v":4.99389,"target_v":5.0}`
- **buck_loss**：`{"formula":"P_loss=Pout×(1/η−1)","pout_w":1.75,"efficiency":0.9,"calculated_w":0.194444,"thermal_limit_w":1.0}`
- **bias_network**：`{"formula":"I_bias=5V/(680Ω+120Ω+680Ω)","current_ma":3.378378,"idle_differential_v":0.405405,"pull_resistor_power_w":0.00776114,"termination_power_w":0.00136961,"resistor_rating_w":0.125,"review":"偏置电流计入 120Ω 终端，仍需按总线最坏状态复核。","idle_diff_v":0.405405,"each_resistor_w":0.00776114,"rating_w":0.125}`
- **termination**：`{"formula":"I_term=5V/(680Ω+120Ω+680Ω); V_AB=I_term×120Ω","current_ma":3.378378,"idle_differential_v":0.405405,"power_w":0.00136961,"rating_w":0.5,"footprint":"R1206-1/2W","idle_diff_v":0.405405}`
- **isolation**：`{"u2_isolation_kv":3,"u4_isolation_kv":5,"review":"Confirm creepage, clearance and safety certification against the final enclosure.","channels":{"ch1":"TXD -> TXD_ISO","ch2":"DE_RE -> DE_RE_ISO","ch3":"RXD_ISO -> RXD"},"u3_supply":"ISO_5V = 5V, MAX485ESA","u4_part":"ISO7731DW, 3-channel, 5kVrms, SOIC-16W"}`

## 静态审图发现
- 共 19 项，其中高危 15、提醒 0、降本 2、归并 2。
- 缺失 LCSC 料号仍表示下单前需要人工核对，不能把离线夹具当作已采购证明。
- 所有 Vref、耐压降额、损耗和时序数字均按当前字段复算，仍须对照最终芯片数据手册、PCB 走线和实测。
