#!/usr/bin/env python3
"""Worst-case checks for the resistor-programmed values in hardware/ato. Exits non-zero on a miss."""
from itertools import product
from math import exp, log

from capacitors import check_capacitors

R1_ISET, R2_TS, R3_TS, R8_FB, R9_FB = 510, 7320, 16500, 66.5e3, 16.5e3
NTC_R25, NTC_B = 10e3, 3950
TOL = 0.01
LOAD_W = 2.4  # controller label: 480 mA at 5 V
ok = True


def check(name, lo, hi, want_lo, want_hi, unit):
    global ok
    good = want_lo <= lo and hi <= want_hi
    ok &= good
    print(f"{'PASS' if good else 'FAIL'}  {name}: {lo:.3f} to {hi:.3f} {unit} (limit {want_lo} to {want_hi})")


def corners(*vals):
    return product(*[(v * (1 - TOL), v * (1 + TOL)) for v in vals])


def ntc_temp(r, r25, b):
    return 1 / (1 / 298.15 + log(r / r25) / b) - 273.15


def trip_temp(frac, top, bottom, r25, b):
    """Temperature where TS/LDO equals frac."""
    parallel = top * frac / (1 - frac)
    return ntc_temp(1 / (1 / parallel - 1 / bottom), r25, b)


# TLV62569P, SLVSDG1C pp. 4 and 9, 588–612 mV at 25 °C. Include
# initial tolerance and an extra 65 K of differential resistor drift.
# Yageo RT pp. 2, 6, 8 and Viking ARG pp. 2–3: 0.1%, 25 ppm/K.
delta_fb = 0.001 + 65 * 25e-6
v = [fb * (1 + R8_FB * (1+a) / (R9_FB * (1+b)))
     for fb in (0.588, 0.612) for a,b in product((-delta_fb, delta_fb), repeat=2)]
check("Buck output, 25 C reference limits", min(v), max(v), 2.9, 3.1, "V")
for ref, value in (("R8", R8_FB), ("R9", R9_FB)):
    check(f"{ref} even at 5.5 V, 2x margin", 0, 5.5**2 / (value*(1-delta_fb)) * 1000, 0, 25.7, "mW")

# BQ24250 p. 11 and UNI-ROYAL 0402 pp. 2, 4–5. Include ±65 C at 100 ppm/C.
iset = [r * (1 + drift) for (r,) in corners(R1_ISET) for drift in (-0.0065, 0.0065)]
i = [k / r for k in (232.5, 267.5) for r in iset]
check("R1 power at 0.42 V ISET, 2x margin at 85 C", 0, 1000 * 0.42 ** 2 / min(iset),
      0, 62.5 * (155 - 85) / (155 - 70) / 2, "mW")
check("Charge current", min(i), max(i), 0.3, 1.0, "A")


# Viking-ARG.pdf pp. 2–3. Stack initial error with drift over 25 ±65 C.
def ts_limits(nominal):
    return tuple(nominal * (1 + s * .001) * (1 + s * 65 * 25e-6) for s in (-1, 1))


ts_top, ts_bottom = ts_limits(R2_TS), ts_limits(R3_TS)
for ref, limits in (("R2", ts_top), ("R3", ts_bottom)):
    # Bound either part by full bay voltage, derating 1/16 W to 90 C.
    check(f"{ref} power at 5.5 V, 2x margin at 90 C", 0, 1000 * 5.5 ** 2 / min(limits),
          0, 62.5 * (155 - 90) / (155 - 70) / 2, "mW")

# BQ24250 p. 13, TS thresholds as fractions of LDO. MF52A103F3950 p. 1,
# table 1 and remark: R25 and B25/50 both ±1%. This is a beta-model estimate.
ts_cases = [(a, b, r, beta) for a, b in product(ts_top, ts_bottom)
            for r, beta in corners(NTC_R25, NTC_B)]
cold = [trip_temp(f, *c) for f in (0.596, 0.604) for c in ts_cases]
hot = [trip_temp(f, *c) for f in (0.296, 0.304) for c in ts_cases]
check("Charging stops when cold", min(cold), max(cold), -2, 3, "C")
check("Charging stops when hot", min(hot), max(hot), 44, 50, "C")

# An open NTC must read as a cold fault (>60.4%) and stay under TS-disable (70% min)
o = [100 * b / (a + b) for a, b in product(ts_top, ts_bottom)]
check("TS with NTC open", min(o), max(o), 60.4, 70.0, "% LDO")
# A short through up to 1 ohm of wire must be below the 29.6% hot threshold.
check("TS with NTC short", 0, 100 / (1 + min(ts_top)), 0, 29.6, "% LDO")

# BQ29700 pp. 3, 6, OCD 100 ±15 mV across R11 and the Q1 pair.
# TI SLPS642 p. 3 gives their combined maximum at 2.5 V. Allow 40% hot
# resistance growth, 5 mΩ for copper and zero FET resistance for latest trip.
# Vishay 30100 pp. 1–2, ±1%, ±75 ppm/°C over 25 ±65 °C.
shunt_min = 50 * 0.99 * (1 - 65 * 75e-6)
shunt_max = 50 * 1.01 * (1 + 65 * 75e-6)
sense_max = shunt_max + 9.6 * 1.4 + 5
load = LOAD_W / 0.93 / 3.0
# R14 returns COUT to the filtered sense node. At DC this adds a
# positive offset across R7, including during charging. Bound with BAT
# <=4.35 V, plus 0.15 V for negative PACK- on charge. Allow 2% per resistor.
bias_mv = 4500 * 2.7 * 1.02 / ((820 + 12 + 2.7) * .98)
trip_min, trip_max = (85 - bias_mv) / sense_max, 115 / shunt_min
check("R14 maximum sense offset", 0, bias_mv, 0, 85 - sense_max, "mV")
print(f"INFO  Latest charge overcurrent estimate {(115 + bias_mv) / shunt_min:.3f} A")
check("Discharge trip estimate vs peak load and spec", trip_min, trip_max, max(1.0, 1.1 * load), 2.9, "A")
# Linear power derating from 1 W at 70 °C to zero at 170 °C. Require 2x
# headroom even at the upper trip estimate and 85 °C ambient.
check("R11 continuous power through latest trip", 0, trip_max ** 2 * shunt_max / 1000, 0, 0.85 / 2, "W")
# Just below the 600 mV fast-trip threshold, the slower OCD delay applies
# (BQ29700 pp. 3, 6, 20 ms +20%, plus 1 ms for turnoff). Assume all the
# drop is on R11 and both fuses stay intact. Vishay WSL2512 pulse calculator
# at 85 °C, sub-120 ms regime. See datasheets/extracted-notes.md.
pulse_budget_mj = 12.55 * 0.050 * (350 - 85) / 325 * 1000
# R13 and C11 || C12 || C14 reduce the initial V− step. For a constant fault, bound shunt
# energy vs duration until the fast comparator must have asserted. Use
# left endpoints every 0.1 ms (gain increases monotonically) and allow
# another 0.375 ms plus 1 ms to switch off. For large steps in the slow
# timer region the initial sense voltage already exceeds the OCD threshold.
r7, r13 = 2.7 * 1.02, 12 * 0.98  # kΩ
fraction = r7 / (r7 + r13)
tau_ms = (2.7 + 12) * 1.02 * 3.81


def pulse_mj(t):
    # Even a zero-volt COUT can only reduce the final DC gain by
    # the R7/(R7+R13+R14) term. Initial gain is bounded conservatively too.
    gain = 1 - r7 / (820 * .98 + r13 + r7) - fraction * exp(-t / tau_ms)
    return (0.600 / gain) ** 2 / (shunt_min / 1000) * (t + 0.1 + 0.375 + 1)


near_short_mj = max(pulse_mj(i / 10) for i in range(241))
check("R11 step fault including sense delay, 2x margin", 0, near_short_mj, 0, round(pulse_budget_mj / 2, 1), "mJ")
# Even the initial charging pulse on C7 and C13 sees < 1/2 of the hot continuous
# rating of R6 (UNI-ROYAL pp. 4–5). Include tolerance and TCR.
check("R6 at 4.3 V attachment", 0, 4.3 ** 2 / (2000 * .99 * .9935) * 1000,
      0, round(62.5 * (155 - 85) / (155 - 70) / 2, 2), "mW")
for ref, resistance in (("R7", 2700), ("R12", 1270000), ("R13", 12000), ("R14", 820000),
                        ("R15", 402000), ("R16", 10000000)):
    check(f"{ref} even at full 5.5 V", 0, 5.5 ** 2 / (.975 * resistance) * 1000, 0, 25.7, "mW")
check_capacitors()

# Terminal voltage at cutoff includes both fuse paths, Q1/R11 and their copper,
# BAT-SYS FET, buck high-side and L2. Add the two-layer 40 mΩ routing allowance. Cell resistance is upstream.
path = 0.130 / 2 + sense_max / 1000 + 0.040 + 0.100 + 0.043 + 0.040  # TI p. 5 high-side Ron is typical
check("Output at 2.8 V cell cutoff, peak load", 2.8 - load * path, 2.8, 2.2, 2.8, "V")
check("Current per 1 A fuse at peak load", load / 2, load / 2, 0, 0.75, "A")

# LanTu STC201610 p. 2. Stack the -20% initial tolerance and 30% bias
# drop for a conservative peak screen. Bound RMS by peak for the DC heat
# rating. Core loss and hot DCR still require a temperature test.
min_l_fraction = 0.8 * 0.7
vin, vout = 4.5, 0.6 * (1 + R8_FB/R9_FB)  # highest SYS voltage, nominal AA output
buck = LOAD_W / vout + vout * (1 - vout / vin) / (1e-6 * min_l_fraction * 1.5e6) / 2
check("Buck peak vs DRL limit, 1.5 MHz typical", buck, buck, 0, 2.5, "A")
check("L2 buck peak vs saturation", buck, buck, 0, 4.2, "A")
check("L2 buck peak vs heat rating", buck, buck, 0, 4.1, "A")
# At 5.5 V input, 3.0 V maximizes both average and ripple over 3.0–4.5 V.
chg = 0.5 * 5.5 / 3.0 + 3.0 * (1 - 3.0 / 5.5) / (1e-6 * min_l_fraction * 2.7e6) / 2
check("L1 charger peak vs saturation", chg, chg, 0, 4.2, "A")
check("L1 charger peak vs heat rating", chg, chg, 0, 4.1, "A")

raise SystemExit(0 if ok else 1)
