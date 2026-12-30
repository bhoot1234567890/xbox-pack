"""Fault screens for the cell-side protector, with CELL_N as the SPICE reference.

These are behavioural models. Check BAT-to-V− until the BQ29700 timer expires
against the 1.5 V operating limit in SLUSBU9I p. 5. Latch behaviour after
the FET opens is assumed. Verify actual gate drive, supply sag, trip and recovery
on a current-limited cell simulator before relying on these results.
"""

from capacitors import CBAT_UF, COUT_UF

# Fit to MDD B5817WS p. 1, 450 mV at 1 A and 750 mV at 3 A (maxima).
# N is assumed. Dynamic resistance and cold/hot behaviour need measurement.
DIODE = ".model assist D(Is=10.525u N=1.07 Rs=.1349 Cjo=110p BV=20)"


def _branch(n, resistance, melt, voltage):
    # JFC0402-1100FS p. 2: 130 mΩ typical, time-current curve at low current,
    # typical 0.040 A²s melting integral at high current. No cooling or arc model.
    # The opening conductance decays over ~1 us instead of switching an ideal
    # inductor instantaneously. In stress tests the fuse is forced to stay intact.
    current = f"abs(I(Vf{n}))"
    rate = (f"{current}>=10 ? {current}^2/0.040 : "
            f"pwl({current}, 0,0, 1.25,0, 1.6,0.01, 2.7,1, 3.5,10, 6,100, 10,2500)")
    return f"""Vcell{n} cell{n} 0 {voltage}
Rcell{n} cell{n} tab{n} {resistance}m
Ltab{n} tab{n} f{n} 20n
Rf{n} f{n} out{n} R='0.13/max(1e-7,1-V(open{n}))'
Vf{n} out{n} vbat 0
Bh{n} 0 h{n} I='{rate}'
Ch{n} h{n} 0 1
Bo{n} 0 open{n} I='V(h{n})>1 ? {int(melt)}*5m*(1-V(open{n})) : 0'
Co{n} open{n} 0 1n
.ic V(h{n})=0 V(open{n})=0
"""


def _deck(*, overload=False, melt=True, cells=(23, 23), voltage=4.2, ohms=None, c11=1.35,
          hot_fet=False, charge=False, c7=None, sink=8):
    # 18 mΩ cell + 5 mΩ tabs per leg unless varied. C6 approximates the
    # DC-biased battery bypass. Ramp short conductance over 1 us. The overload
    # sink backs off as voltage falls, so it cannot drive a disconnected pack.
    if charge:
        # Deliberately bypass the normal 0.49 A charge limit for a fault test.
        # The 4.2 V Thevenin source drives ~3.3 A into two 3.7 V cells.
        load = """Vload go 0 PWL(0 0 1m 0 1.01m 1)
Vcharger source pn 4.2
Rchg source vbat R='1/(1e-8+50*V(go))'"""
        step, stop, start = "5u", "40m", "1m"
        overload = True
    elif ohms is not None:
        load = f"""Vload go 0 PWL(0 0 1m 0 1.01m 1)
Rload vbat pn R='1/(1e-8+V(go)/{ohms})'"""
        step, stop, start = "1u", "80m", "1m"
        overload = True
    elif overload:
        load = """Vload go 0 PWL(0 0 1m 0 1.01m 1)
Bload vbat pn I='(0.8+2.5*V(go))*tanh(V(vbat,pn)/0.5)'"""
        step, stop, start = "5u", "40m", "1m"
    else:
        load = """Vfault go 0 PWL(0 0 50u 0 51u 1)
Rfault vbat pn R='1/(1e-8+200*V(go))'"""
        step, stop, start = "0.2u", "3m", "50u"

    if ohms is not None and c7 == 60.8:
        # Continue beyond the early step to catch slow recovery overshoot.
        stop = "300m"
    # BQ29700 pp. 3–6: nominal OCD, nominal SCC or longest SCC timer and
    # highest 25 °C threshold with both fuses intact. Thevenin approximations
    # from the 30 µA static VOH and VOL limits, not specified switching times.
    scc, delay = (0.5, 250) if melt else (0.6, 375)
    # OCC is negative. COUT low is referenced to V− (SLUSBU9I pp. 12,
    # 17), while DOUT low is referenced to VSS. Account for the R12 delay.
    if charge:
        threshold, timer = "V(vm)<-0.115", 0.0096
        driver = """Rgd bat gd 13.33k
Rgc vm cout R='V(trip)>0.5 ? 16.67k : 1e12'
Rhigh bat cout R='V(trip)>0.5 ? 1e12 : 13.33k'"""
    else:
        threshold, timer = "V(vm)>0.100", 0.024 if ohms is not None else 0.020
        driver = """Rgd 0 gd R='V(trip)>0.5 ? 16.67k : 1e12'
Rhigh bat gd R='V(trip)>0.5 ? 1e12 : 13.33k'
Rgc bat cout 13.33k"""
    # The same C7/C9/C13 part at <=3.1 V. Increase all four channel series
    # terms for a separate 13.44 mΩ pair sensitivity at Vgs=2.5 V.
    if c7 is None:
        c7 = 2 * (COUT_UF if voltage <= 3.1 else CBAT_UF)
    rs = 2.555 if hot_fet else 0.87
    # CSD87313DMS pp. 3–5: fit each channel to half of 6.7/4.6 mΩ typical
    # at 2.5/4.5 V. Effective high-current VTO from Fig. 7, not threshold at
    # 250 µA. Constant gate caps approximate 28 nC, incl. 6 nC Miller charge.
    # A separate diode represents reverse conduction as the supply collapses.
    return f"""* BQ29700, CSD87313DMS, WSL2512R0500FEA
{_branch(1, cells[0], melt, voltage)}{_branch(2, cells[1], melt, voltage)}
C6 vbat pn 3u
{load}
R6 vbat bat 2k
Vd3 vbat da 0
D3 da bat assist
{DIODE}
C7 bat 0 {c7/2}u
C13 bat 0 {c7/2}u
Iq bat 0 8u
R7 pn vm 2.7k
Rin vm 0 100meg
* SLUSBU9I pp. 5, 16-17: active after discharge OC/SCC only.
Bpull vm 0 I='V(trip)>0.5 ? {0 if charge else sink}u*tanh(V(vm)/0.1) : 0'
R13 vm vf 12k
C11 vf 0 {c11/3}u
C12 vf 0 {c11/3}u
C14 vf 0 {c11/3}u
Bt1 0 tocd I='{threshold} ? {1e-6/timer} : -V(tocd)*1m'
Ct1 tocd 0 1u
Bt2 0 tscd I='V(vm)>{scc} ? {1/delay} : -V(tscd)*1m'
Ct2 tscd 0 1u
Bl 0 trip I='V(tocd)>1 || V(tscd)>1 ? 1m*(1-V(trip)) : 0'
Cl trip 0 1n
.ic V(tocd)=0 V(tscd)=0 V(trip)=0
{driver}
R12 cout gc 1.27meg
R14 cout vf 820k
R15 gd 0 402k
R16 gd bat 10meg
.model fet NMOS(LEVEL=1 VTO=1.54 KP=670 RS={rs}m RD={rs}m)
.model body D(IS=1e-9 N=1.15 RS=5m BV=30)
M1 mid gd s1 s1 fet W=1u L=1u
M2 mid gc s2 s2 fet W=1u L=1u
D1 s1 mid body
D2 s2 mid body
Cgs1 gd s1 4.9n
Cgs2 gc s2 4.9n
Cgd1 gd mid 0.4n
Cgd2 gc mid 0.4n
Vq s1 0 0
Vsh pn rs 0
R11 rs s2 50m
.temp 25
.options method=gear maxord=2 reltol=1e-4 itl4=300
.tran {step} {stop} 0 {step}
.control
run
let iq = abs(i(Vq))
let vqpair = abs(v(s2,s1))
let pr = i(Vsh) * v(rs,s2)
let i1 = abs(i(Vf1))
let i2 = abs(i(Vf2))
let vm_bat = v(vm,bat)
let pretrip = (v(trip)<0.5)*v(bat,vm) + 10*(1-(v(trip)<0.5))
let release = (v(trip)>0.8)*(iq<0.01)*v(bat,vm)
meas tran m_release max release
meas tran m_operating min pretrip
meas tran m_dout_min min v(gd)
meas tran m_recharge max i(Vd3)
let cout_bat = v(cout,bat)
let dout_bat = v(gd,bat)
let qpower = iq * vqpair
let vgsmax = max(abs(v(gd,s1)), abs(v(gc,s2)))
meas tran m_vgsmax max vgsmax
meas tran m_vm max vm_bat
meas tran m_cout max cout_bat
meas tran m_dout max dout_bat
meas tran m_qpeak max qpower
meas tran m_qenergy integ qpower
meas tran m_cell1 max i1
meas tran m_cell2 max i2
meas tran m_peak max iq
meas tran m_voltage max vqpair
meas tran m_end find iq at={stop}
meas tran m_heat1 max v(h1)
meas tran m_heat2 max v(h2)
meas tran m_energy integ pr from={start} to={stop}
meas tran m_off trig v(go) val=0.001 rise=1 targ iq val=0.01 fall=last
{_events(overload, melt)}
.endc
.end
"""


def _events(overload, melt):
    trip = "meas tran m_trip trig v(go) val=0.001 rise=1 targ v(trip) val=0.5 rise=1"
    if overload:
        return trip
    if melt:
        return """meas tran m_open1 trig v(go) val=0.001 rise=1 targ v(open1) val=0.5 rise=1
meas tran m_open2 trig v(go) val=0.001 rise=1 targ v(open2) val=0.5 rise=1"""
    return trip + """
let vgs1 = v(gd,s1)
let vgs2 = v(gc,s2)
let bat_vm = v(bat,vm)
meas tran m_headroom min bat_vm from=50u to=426u
meas tran m_bat find v(bat) at=424u
meas tran m_vgs1 find vgs1 at=424u
meas tran m_vgs2 find vgs2 at=424u"""


def _attachment():
    # First fused tab before connecting the second cell. Isolate C7 + C13 to
    # stress D3. Precharge both caps. Actual source impedance varies.
    return f"""* First cell attachment, maximum C7 + C13
Vs s 0 PWL(0 0 .1u 0 .11u 4.3)
Rtab s tab .153
Ltab tab vb 20n
R6 vb bat 2k
Vd3 vb dp 0
D3 dp bat assist
{DIODE}
C7 bat 0 30.4u
C13 bat 0 30.4u
Rload bat 0 120k
.options method=gear reltol=1e-5
.tran .5n 40u
.control
run
let sq=i(Vs)*i(Vs)
meas tran m_peak max i(Vd3)
meas tran m_melt integ sq
.endc
.end
"""


# Force both fuses intact even if the typical melting integral is exceeded.
# The 66 and 82 mΩ points approach the fast/slow comparator boundary.
EDGE_FAULTS = {
    f"partial_{a}_{b}_{load}_{int(cb * 10)}_{int(cs * 100)}":
        dict(cells=(a, b), ohms=load / 1000, c7=cb, c11=cs)
    for a, b, load, cb, cs in (
        [(a, b, load, 21, 1.35) for a, b in ((23, 100), (55, 55)) for load in (90, 100)]
        + [(100, 100, load, cb, cs) for load in (90, 100)
           for cb in (21, 60.8) for cs in (1.35, 3.81)]
        + [(100, 100, 66, 21, 3.81), (100, 100, 82, 21, 1.35)]
    )
}


def protection_jobs():
    return {
        **{name: (_deck(melt=False, voltage=2.75, **params), 100)
           for name, params in EDGE_FAULTS.items()},
        "first_tab": (_attachment(), 60),
        "short": (_deck(), 100),
        "short_intact": (_deck(melt=False), 100),
        "short_unequal": (_deck(melt=False, cells=(23, 100)), 100),
        "short_cutoff": (_deck(melt=False, voltage=2.8), 100),
        "short_hot": (_deck(melt=False, voltage=2.8, hot_fet=True, c11=3.81), 100),
        "short_release": (_deck(melt=False, voltage=4.3, c7=60.8, c11=3.81, sink=24), 100),
        "overload": (_deck(overload=True), 100),
        "charge_fault": (_deck(charge=True, voltage=3.7, c11=3.81), 100),
        "partial": (_deck(melt=False, ohms=0.394), 100),
        "partial_low": (_deck(melt=False, voltage=2.8, ohms=0.142), 100),
        "partial_120": (_deck(melt=False, voltage=2.8, ohms=0.120, c11=3.81), 100),
        "partial_uv": (_deck(melt=False, voltage=2.75, ohms=0.108, c11=3.81), 100),
        "partial_held": (_deck(melt=False, voltage=2.75, ohms=0.120, c7=60.8), 100),
        "partial_recovery": (_deck(melt=False, voltage=2.8, ohms=0.142, c7=60.8), 100),
        "partial_pair": (_deck(melt=False, cells=(55, 55), voltage=2.75, ohms=0.1, c11=3.81), 100),
        "partial_skew": (_deck(melt=False, cells=(23, 100), voltage=2.75, ohms=0.1, c11=3.81), 100),
        "partial_pair_max": (_deck(melt=False, cells=(55, 55), voltage=2.75, ohms=0.1, c7=60.8), 100),
        "partial_skew_max": (_deck(melt=False, cells=(23, 100), voltage=2.75, ohms=0.1, c7=60.8), 100),
        "partial_slow": (_deck(melt=False, ohms=0.24, c11=3.81), 100),
    }


def check_protection(results, check):
    # TI Fig. 11, p. 5: screen the 1 ms single-pulse thermal/current envelope
    # at 25 °C conservatively at 60 A, <=5 V. Not the p. 1 120 A/300 us rating.
    # Different copper, temperature, inductive spikes and repeated faults need
    # hardware verification. Vishay Power Metal Strip calculator: WSL2512,
    # 0.050 Ω at 85 °C, 511.65 mJ below 120 ms. Require a factor of two.
    shunt_limit_mj = round(1000 * 12.55 * 0.050 * (350 - 85) / 325 / 2, 1)
    shorts = ("short", "short_intact", "short_unequal", "short_cutoff", "short_hot", "short_release")
    partials = ("partial_pair", "partial_skew", "partial_pair_max", "partial_skew_max",
                "partial", "partial_low", "partial_slow", "partial_recovery",
                "partial_120", "partial_uv", "partial_held", *EDGE_FAULTS)
    check("D3 first-tab surge at 25 C", results["first_tab"], "m_peak", 0, 25, "A")
    check("First-tab fuse integral vs typical melting", results["first_tab"], "m_melt", 0, .040, "A²s")
    for name in shorts + partials + ("overload", "charge_fault"):
        check(f"{name} Q1 absolute gate bias", results[name], "m_vgsmax", 0, 10, "V")
        check(f"{name} DOUT minimum vs VSS", results[name], "m_dout_min", 0, 4.3, "V")
        check(f"{name} D3 single rebound", results[name], "m_recharge", 0, 25, "A")
        if name not in ("short", "charge_fault"):
            # Ignore the pre-trip supply collapse once both fuses melt.
            check(f"{name} BAT to V− until trip", results[name], "m_operating", 1.5, 4.3, "V")
            check(f"{name} BAT to V− once disconnected, fault held", results[name], "m_release", 0, .999, "V")
        for pin in ("vm", "cout", "dout"):
            check(f"{name} {pin} peak relative to BAT", results[name], "m_" + pin, -25, 0, "V")
    for name in partials:
        s = results[name]
        check(f"{name} trip with maximum OCD timer", s, "m_trip", 0.375, 24.2, "ms", 1e3)
        check(f"{name} current ends", s, "m_end", 0, 0.01, "A")
        check(f"{name} R11 energy", s, "m_energy", 0, shunt_limit_mj, "mJ", 1e3)
    for name in shorts:
        s = results[name]
        for n in (1, 2):
            check(f"{name} F{n} interrupt rating", s, f"m_cell{n}", 0, 35, "A")
        check(f"{name} Q1 peak", s, "m_peak", 1, 60, "A")
        print(f"INFO  {name} Q1 dissipation {s.get('m_qpeak', 0):.2f} W peak, "
              f"{s.get('m_qenergy', 0)*1e3:.2f} mJ")
        check(f"{name} Q1 source-to-source voltage", s, "m_voltage", 0, 5, "V")
        check(f"{name} Q1 time to <10 mA", s, "m_off", 0, 1000, "us", 1e6)
        check(f"{name} Q1 current ends", s, "m_end", 0, 0.01, "A")
        check(f"{name} R11 pulse energy", s, "m_energy", 0, shunt_limit_mj, "mJ", 1e3)
        if name == "short":
            for n in (1, 2):
                check(f"Nominal F{n} opening delay", s, f"m_open{n}", 0, 1000, "us", 1e6)
        else:
            check(f"{name} SCC timer and latch", s, "m_trip", 375, 378, "us", 1e6)
            check(f"{name} minimum BAT to V− during detection", s, "m_headroom", 1.5, 4.3, "V")
            if all(key in s for key in ("m_bat", "m_vgs1", "m_vgs2", "m_headroom")):
                print(f"INFO  {name} before assumed trip, BAT {s['m_bat']:.2f} V, "
                      f"Vgs {s['m_vgs1']:.2f}/{s['m_vgs2']:.2f} V, minimum BAT to V− {s['m_headroom']:.2f} V. "
                      "Verify undervoltage behaviour on the bench.")
    ch = results["charge_fault"]
    check("Excess charging current", ch, "m_peak", 3, 3.6, "A")
    check("Charge fault, maximum OCC timer", ch, "m_trip", 9.59, 9.7, "ms", 1e3)
    check("Charge fault current ends", ch, "m_end", 0, 0.01, "A")
    check("Charge fault time to <10 mA", ch, "m_off", 9.59, 16, "ms", 1e3)
    if "m_off" in ch and "m_trip" in ch:
        print(f"INFO  Charge gate turnoff after COUT command {(ch['m_off']-ch['m_trip'])*1000:.3f} ms")
    o = results["overload"]
    check("3.3 A overload trip delay", o, "m_trip", 16, 24.1, "ms", 1e3)
    check("3.3 A overload current ends", o, "m_end", 0, 0.01, "A")
    check("3.3 A overload R11 pulse energy", o, "m_energy", 0, shunt_limit_mj, "mJ", 1e3)
    for n in (1, 2):
        check(f"3.3 A overload F{n} life used", o, f"m_heat{n}", 0, 20, "%", 100)
