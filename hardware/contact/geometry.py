"""
Contact board geometry in mm, shared by build_contact.py and ../../case/build_case.py.

Case frame: y towards the triggers, z into the controller, origin midway between the two cells.
Contacts are named by position, not by signal: A is the AA contact on the trigger side, 1 to 4 run
from the trigger side to the grip side, B is the other AA contact. The wires decide which is which.
"""

# MEASURE: placeholders scaled from the photo of Microsoft's 1556 pack board. Set MEASURED once replaced
MEASURED = False
AA_Y, AA_Z = 7.55, 0.0          # AA contacts: distance from the centre line, height
PIN_PITCH, PIN_Y, PIN_Z = 1.6, 0.0, 4.85  # 4 small pins: pitch, centre of the row, height of the pin tips

AA_PAD = (5.3, 5.8)             # y, z
PIN_PAD = (1.1, 2.2)            # y, z
PIN_VIA = 0.3                   # via centre from the pad's lower end: the pins slide on from the other end

T, R = 0.8, 0.5                 # board thickness, corner radius
EDGE = 0.25                     # copper to board edge
BODY = (10.5, -5.8, 3.2)        # half width, z range
TAB = (4.2, round(PIN_Z + PIN_PAD[1] / 2 + EDGE, 3))  # half width, top: carries the 4 pins
TAB_MAX = 6.4                   # above this the carrier has no room for the ramp in front of the tab
SLOT = (1.25, 2.3, 3.45)        # half width, z range: the keeper's tongue passes through

WIRE_Y, WIRE_PAD = 0.8, (1.2, 0.95)
WIRE_Z = {"2": -2.45, "3": -2.45, "1": -3.7, "4": -3.7, "A": -4.95, "B": -4.95}
WINDOW = (1.6, -5.65, -1.8)     # hole in the carrier behind the wire pads: half width, z range


def contacts():
    """name: (y, z, width, height) of each contact pad on the controller side."""
    out = {"A": (AA_Y, AA_Z, *AA_PAD), "B": (-AA_Y, AA_Z, *AA_PAD)}
    w, h = PIN_PAD
    for i in range(4):
        y = PIN_Y + (1.5 - i) * PIN_PITCH
        low = PIN_Z - h / 2
        if abs(y) - w / 2 < SLOT[0] + EDGE:
            low = max(low, SLOT[2] + EDGE)  # shorten the pads that face the slot
        high = PIN_Z + h / 2
        out[str(i + 1)] = (y, round((low + high) / 2, 3), w, round(high - low, 3))
    return out


def wires():
    """name: (y, z, width, height) of each wire pad on the cell side."""
    return {n: (WIRE_Y if n in "A12" else -WIRE_Y, z, *WIRE_PAD) for n, z in WIRE_Z.items()}


def check():
    """Contacts must stay on the board and clear of the slot after new measurements go in."""
    assert TAB[1] <= TAB_MAX, f"pins too deep: the tab ends at {TAB[1]}, leaving no room for its ramp"
    assert PIN_Z >= SLOT[2] + EDGE + PIN_VIA + 0.35, f"pins too shallow: at {PIN_Z} they would rest on the vias"
    e = EDGE - 1e-6
    for n, (y, z, w, h) in contacts().items():
        half, top = BODY[0] if n in "AB" else TAB[0], BODY[2] if n in "AB" else TAB[1]
        y0, y1, z0, z1 = y - w / 2, y + w / 2, z - h / 2, z + h / 2
        assert max(-y0, y1) <= half - e and z0 >= BODY[1] + e and z1 <= top - e, f"contact {n} runs off the board"
        assert y0 > SLOT[0] + e or y1 < -SLOT[0] - e or z0 > SLOT[2] + e or z1 < SLOT[1] - e, f"contact {n} hits the slot"


check()
