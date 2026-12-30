"""DC-bias estimates for the charger input, system rail and buck output.

See datasheets/capacitor-bias.md for the curve readings and their limitations.
C1/C5/C7/C8/C9/C13 are ±20% X5R. C11, C12 and C14 have ±10% tolerance. Apply the negative tolerance and temperature
allowances to the typical biased capacitance, then round down for SPICE.
"""
from math import floor
from typing import NamedTuple


class Capacitor(NamedTuple):
    nominal_uf: float
    rating_v: float
    bias_v: float
    loss_pct: float

    tolerance: float = 0.20

    @property
    def effective_uf(self):
        return self.nominal_uf * (1 - self.loss_pct / 100) * (1 - self.tolerance) * 0.85


# Loss from the supplier's DC bias graph, rounded up to 0.01 percentage point.
C1 = Capacitor(10, 25, 5.5, 57.04)       # CL10A106MA8NRNC
C5 = Capacitor(100, 10, 4.5, 65.00)      # GRM31CR61A107MEA8L
C8 = Capacitor(22, 25, 4.5, 46.52)       # CL21A226MAQNNNE
C9 = Capacitor(22, 25, 3.019, 28.39)    # CL21A226MAQNNNE, rounded-up divider set point
C7 = C9._replace(bias_v=4.5, loss_pct=46.52)
C11 = Capacitor(1, 25, 4.5, 40.10, 0.10)  # CL05A105KA5NQNC
C9_HIGH = C9._replace(bias_v=3.1, loss_pct=29.54)

CBAT_UF = floor(C7.effective_uf * 10) / 10
CIN_UF = floor(C1.effective_uf * 10) / 10
CSYS_UF = floor(C5.effective_uf + C8.effective_uf)
COUT_UF = floor(min(C9.effective_uf, C9_HIGH.effective_uf) * 2) / 2


def check_capacitors():
    """Check each local bypass independently, even where the rail is shared."""
    # BQ24250 p. 7 requires >2 µF at IN and >20 µF locally at SYS.
    # TLV62569P pp. 9–10, Table 4. Screen C8 for 4.7 µF and C9 for 10 µF.
    for ref, cap, minimum, strict in (
        ("C1 IN", C1, 2, True),
        ("C5 SYS", C5, 20, True),
        ("C7 BAT filter", C7, 8, False),
        ("C8 VIN", C8, 4.7, False),
        ("C9 OUT", C9, 10, False),
        ("C11 sense filter", C11, 0.45, False),
        ("C12 sense filter", C11, 0.45, False),
        ("C13 BAT filter", C7, 8, False),
        ("C14 sense filter", C11, 0.45, False),
        ("C9 OUT high", C9_HIGH, 10, False),
    ):
        voltage_ok = 0 < 1.5 * cap.bias_v <= cap.rating_v
        bias_ok = 0 <= cap.loss_pct < 100
        low = cap.effective_uf
        size_ok = low > minimum if strict else low >= minimum
        good = voltage_ok and bias_ok and size_ok
        print(f"{'PASS' if good else 'FAIL'}  {ref} at {cap.bias_v:g} V, "
              f"{cap.rating_v:g} V rating (need >= {1.5 * cap.bias_v:g} V), "
              f"{cap.loss_pct:.2f}% bias loss, estimated {low:.3f} uF "
              f"(need {'>' if strict else '>='} {minimum} uF)")
        if not good:
            raise ValueError(f"{ref} fails the capacitor check")


if __name__ == "__main__":
    check_capacitors()
