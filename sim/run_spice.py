#!/usr/bin/env python3
"""
ngspice benches for the pack. Prints PASS/FAIL against SPEC.md and exits non-zero on a miss.

Usage: run_spice.py          all benches, including six converter transients
       run_spice.py quick    skip the slow buck runs

Buck: TI's unmodified TLV62569P transient model (SLVMC19B), SS=0.
  Measurements start after the modeled enable delay and typical 900 µs soft-start period.
  The model does not predict pin leakage, idle current or temperature effects.
Protection: behavioural BQ29700 and fuse built from datasheet limits, not vendor models.
"""
import hashlib
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from capacitors import CIN_UF, COUT_UF, CSYS_UF
from protection import check_protection, protection_jobs

HERE = Path(__file__).resolve().parent
WORK = Path(tempfile.mkdtemp(prefix="xbox-pack-spice-"))
(WORK / ".spiceinit").write_text("set ngbehavior=psa\nset ng_nomodcheck\n")
MODEL = HERE / "models/TLV62569P_TRANS.LIB"
MODEL_SHA256 = "9e32c6ca7a433cf09e997a7065f8b57b1d7a5e2aa316caf32e38567b50a09a62"
ok = True


def run(name, deck, timeout):
    (WORK / f"{name}.cir").write_text(deck)
    try:
        p = subprocess.run(["ngspice", "-b", f"{name}.cir"], cwd=WORK, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"error": f"no result in {timeout} s"}
    log = p.stdout + p.stderr
    (WORK / f"{name}.log").write_text(log)
    if "too small" in log or "aborted" in log:
        return {"error": "solver aborted"}
    return {m[1]: float(m[2]) for m in re.finditer(r"^(m_\w+)\s*=\s*([-+\d.eE]+)", log, re.M)}


def check(name, results, key, lo, hi, unit, scale=1.0):
    global ok
    if key not in results:
        ok = False
        print(f"FAIL  {name}: {results.get('error', 'not measured')}")
        return
    v = results[key] * scale
    good = lo <= v <= hi
    ok &= good
    print(f"{'PASS' if good else 'FAIL'}  {name}: {v:.4g} {unit} (limit {lo} to {hi})")


def buck(vbat, sensitivity=False):
    # SLVMC19B models both MOSFETs with 10 mΩ Ron. At 100% duty the
    # additional 90 mΩ represents SLVSDG1C p. 5 typical high-side Ron.
    # In switching operation this also adds 90 mΩ in the low-side phase,
    # so treat it as a sensitivity test, not an exact transistor model.
    inductor = "Rextra sw sw2 90m\nL1 sw2 l2 1u" if sensitivity else "L1 sw l2 1u"
    # Two parallel 153 mΩ cell/tab/fuse branches, 50 mΩ shunt, hot Q1
    # pair up to 13.44 mΩ, BAT-SYS 40 mΩ and allowance for interconnect.
    # Add 40 mΩ for the longer two-layer pours to the 190 mΩ source model.
    # SLVSDG1C pp. 3–6, 9. EN tied high, 0.6 V reference, no Cff.
    # SLVMC19B subcircuit order: EN FB GND PG SW VIN. STC201610-1R0MT
    # (STC201610 p. 2) has 43 mΩ maximum DCR at 25 °C.
    return f"""* TLV62569P at VBAT={vbat}
.include "{MODEL}"
Vb vb 0 PWL(0 0 1u {vbat})
Rb vb vin 0.230
Csys vin 0 {CSYS_UF}u
X1 vin fb 0 pg sw vin TLV62569P_TRANS PARAMS: SS=0
* Open PG pin. Rpg gives the simulation node a DC path only.
Rpg pg 0 1meg
{inductor}
Rl l2 out 43m
Co co 0 {COUT_UF}u
Resr out co 3m
* PTVS5V5D1BL Table 6: zero-bias maximum, negligible vs output capacitor
Cd2 out 0 84p
R1 out fb 66.5k
R2 fb 0 16.5k
* Enable plus soft start, then the original load sequence offset by 1250 us.
Iload out 0 PWL(0 0 1450u 0 1451u 0.1 1650u 0.1 1651u 0.8 1720u 0.8 1721u 0.1)
.options method=gear maxord=2 reltol=2e-2 abstol=1e-5 vntol=2e-3 itl4=500 trtol=20 cshunt=1e-12
.save v(out) i(L1)
.tran 10n 1770u 0 10n
.control
run
meas tran m_light avg v(out) from=1610u to=1649u
meas tran m_full avg v(out) from=1680u to=1719u
meas tran m_dip min v(out) from=1650u to=1680u
meas tran m_peak max v(out) from=1720u to=1769u
meas tran m_ripple pp v(out) from=1690u to=1719u
meas tran m_ipk max i(L1) from=1680u to=1719u
.endc
.end
"""


def hotplug(vin, l, r, cctrl):
    # PTVS5V5D1BL p. 4 Table 6, bidirectional. Conservative high-side
    # extrapolation from 7.6 V max breakdown, 12.2 V at 35 A. This envelope
    # screens pin voltage, not IEC compliance or maximum diode current.
    return f"""* 5V attach

V1 src 0 PWL(0 0 100n {vin})
R1 src a {r}
L1 a ctl {l}
Cc cc 0 {cctrl}
Rcc ctl cc 10m
R2 ctl pin 50m
L2 pin in 10n
C1 c1x 0 {CIN_UF}u
Rc1 in c1x 5m
Btv in 0 I='(max(0,V(in)-7.6)+min(0,V(in)+7.6))/0.132'
Cd1 in 0 84p
Rload in 0 10
.tran 1n 60u 0 2n
.control
run
meas tran m_vpk max v(in)
meas tran m_vend find v(in) at=60u
.endc
.end
"""


THERMISTOR = """* TS pin against cell temperature, 1 s = 1 C from -20 C
V1 ldo 0 1
R2 ldo ts 7.32k
R3 ts 0 16.5k
Vt t 0 PWL(0 -20 100 80)
Rn ts 0 R='10k*exp(3950*(1/(V(t)+273.15)-1/298.15))'
R4 ldo open 7.32k
R5 open 0 16.5k
.tran 10m 100 0 10m
.control
run
meas tran m_cold find v(t) when v(ts)=0.60
meas tran m_cool find v(t) when v(ts)=0.565
meas tran m_warm find v(t) when v(ts)=0.383
meas tran m_hot find v(t) when v(ts)=0.30
meas tran m_open avg v(open)
.endc
.end
"""

quick = sys.argv[1:] == ["quick"]
jobs = {}
variants = {} if quick else {"buck": "Buck", "buck_90m": "Buck with 90 mΩ extra series resistance"}
if not quick:
    if not MODEL.is_file() or hashlib.sha256(MODEL.read_bytes()).hexdigest() != MODEL_SHA256:
        raise SystemExit("Missing or changed TI SLVMC19B model. See sim/models/TLV62569P.md.")
    for prefix in variants:
        for v in (3.0, 3.7, 4.2):
            jobs[f"{prefix}_{v}"] = (buck(v, sensitivity=prefix == "buck_90m"), 3600)
jobs.update(protection_jobs())
jobs["usb_attach"] = (hotplug(5.25, "0.8u", "0.25", "1u"), 60)
jobs["pack_insert"] = (hotplug(5.25, "50n", "0.1", "1n"), 60)
jobs["ts"] = (THERMISTOR, 60)
with ThreadPoolExecutor(4) as pool:
    r = dict(zip(jobs, pool.map(lambda n: run(n, *jobs[n]), jobs)))

for prefix, label in variants.items():
    for v in ("3.7", "4.2"):
        b = r[f"{prefix}_{v}"]
        check(f"{label} at {v} V, 0.1 A", b, "m_light", 2.93, 3.10, "V")
        check(f"{label} at {v} V, 0.8 A", b, "m_full", 2.93, 3.10, "V")
        check(f"{label} at {v} V, 0.1 to 0.8 A dip", b, "m_dip", 2.70, 3.10, "V")
        check(f"{label} at {v} V, 0.8 to 0.1 A overshoot", b, "m_peak", 2.93, 3.30, "V")
        check(f"{label} at {v} V, ripple", b, "m_ripple", 0, 50, "mV", 1e3)
        check(f"{label} at {v} V, inductor peak", b, "m_ipk", 0, 2.50, "A")
    check(f"{label} at 3.0 V (dropout), 0.8 A", r[f"{prefix}_3.0"], "m_full", 2.55, 3.05, "V")

check_protection(r, check)
check("USB plugged in with pack fitted, 5 V pin peak", r["usb_attach"], "m_vpk", 4.9, 10.5, "V")
check("Pack inserted with USB live, 5 V pin peak", r["pack_insert"], "m_vpk", 4.9, 10.5, "V")
t = r["ts"]
check("Charging stops below", t, "m_cold", -2, 3, "C")
check("Charging stops above", t, "m_hot", 44, 50, "C")
check("Open thermistor", t, "m_open", 60.4, 70, "% LDO", 100)
print(f"INFO  Half charge current below {t.get('m_cool', 0):.1f} C, reduced voltage above {t.get('m_warm', 0):.1f} C")
print(f"decks and logs: {WORK}")
sys.exit(0 if ok else 1)
