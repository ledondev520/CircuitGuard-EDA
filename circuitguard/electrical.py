"""Small deterministic electrical calculations used by PR3 checks.

The helpers intentionally return plain numbers so a finding can carry both the
formula and the values used.  They are static design estimates, not a claim of
bench measurement.
"""

from __future__ import annotations

import math


def rc_rise_time_ns(resistance_ohm: float, capacitance_pf: float, factor: float = 0.8473) -> float:
    """I²C 30--70% RC rise time in ns for a first-order pull-up network.

    ``0.8473`` is ``ln(0.7 / 0.3)`` from the NXP UM10204 I²C 30--70%
    threshold definition.  A 10--90% first-order estimate uses ``ln(9)``
    (approximately ``2.2``), as used by :func:`uart_rise_time_ns`.
    """
    return factor * resistance_ohm * capacitance_pf * 1e-3


def uart_rise_time_ns(series_ohm: float, capacitance_pf: float) -> float:
    """10--90% estimate for a UART edge treated as a 2.2RC step."""
    return 2.2 * series_ohm * capacitance_pf * 1e-3


def rs485_bias(vcc_v: float, high_ohm: float, termination_ohm: float, low_ohm: float) -> dict:
    """Idle bias current, voltage and all three resistor powers.

    The calculation models one 120 Ω termination in series with the high and
    low bias resistors.  A two-ended bus presents two 120 Ω terminators in
    parallel, or 60 Ω at the idle-bias node, and must be passed as the
    equivalent ``termination_ohm`` by the caller.

    Invalid or non-positive resistance values return a structured warning so a
    malformed contract cannot turn into a ``ZeroDivisionError``.
    """
    values = {
        "vcc_v": vcc_v,
        "bias_high_ohm": high_ohm,
        "termination_ohm": termination_ohm,
        "bias_low_ohm": low_ohm,
    }
    if any(not isinstance(value, (int, float)) or not math.isfinite(value) for value in values.values()):
        return {"valid": False, "warning": "RS485 电阻或 VCC 不是数值", "values": values}
    if any(value <= 0 for value in (high_ohm, termination_ohm, low_ohm)):
        return {"valid": False, "warning": "Rhigh、Rterm、Rlow 必须为正值", "values": values}
    total_ohm = high_ohm + termination_ohm + low_ohm
    if total_ohm <= 0:
        return {"valid": False, "warning": "Rhigh + Rterm + Rlow 必须大于 0", "values": values}
    current_a = vcc_v / total_ohm
    current_sq = current_a * current_a
    return {
        "valid": True,
        "total_ohm": total_ohm,
        "current_a": current_a,
        "current_ma": current_a * 1000.0,
        "idle_diff_v": current_a * termination_ohm,
        "bias_power_w": current_sq * high_ohm,
        "termination_power_w": current_sq * termination_ohm,
        "low_bias_power_w": current_sq * low_ohm,
    }


def ldo_loss_w(vin_v: float, vout_v: float, current_a: float) -> float:
    return max(0.0, (vin_v - vout_v) * current_a)


def buck_loss_w(vout_v: float, current_a: float, efficiency: float) -> float:
    return max(0.0, vout_v * current_a * (1.0 / efficiency - 1.0))


def junction_temp_c(ambient_c: float, loss_w: float, r_theta_ja_c_w: float) -> float:
    return ambient_c + loss_w * r_theta_ja_c_w


def within(value: float, target: float, tolerance_pct: float) -> bool:
    return abs(value - target) <= abs(target) * tolerance_pct / 100.0
