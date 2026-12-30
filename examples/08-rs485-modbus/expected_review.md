# CircuitGuard-EDA · 08 工业隔离 RS485 Modbus 节点（TVS/偏置/终端）

> 本案例是离线静态审图夹具，未打板、未上电、未做 EMC，也未在嘉立创 EDA 专业版桌面端实机导入。

## 预期工程复核

- **input_derating**：`"VBUS=24V < 0.8×36V=28.8V, 33V TVS standoff leaves normal 9V margin"`
- **buck_feedback**：`{"formula":"Vout=Vref×(1+Rtop/Rbot)","vref_v":1.221,"rtop_ohm":30900,"rbot_ohm":10000,"calculated_v":4.99389,"target_v":5.0}`
- **buck_loss**：`{"formula":"P_loss=Pout×(1/η−1)","pout_w":1.75,"efficiency":0.9,"calculated_w":0.194444,"thermal_limit_w":1.0}`
- **bias_network**：`{"formula":"I_bias=5V/(680Ω+680Ω)","current_ma":3.67647,"each_resistor_w":0.0092,"rating_w":0.125}`
- **termination**：`{"formula":"I_term=5V/120Ω; P=V²/R","current_ma":41.6667,"power_w":0.208333,"rating_w":0.25}`
- **isolation**：`{"u2_isolation_kv":3,"u4_isolation_kv":5,"review":"Confirm creepage, clearance and safety certification against the final enclosure."}`

## 静态审图发现

- 共 19 项，其中高危 15、提醒 0、降本 2、归并 2。
- DFM01 仅表示该位号仍需在下单前填入并核对真实 LCSC 编号，不等同于电气不安全。
- 所有 Vref、耐压降额和损耗数字均按上方公式复算，仍须对照最终芯片数据手册、PCB 走线和实测。
