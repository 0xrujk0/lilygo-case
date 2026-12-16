"""LILYGO Screen-4.7-S3 V2.4 Basic | PDF/DXF registration, inset battery well, mm. Python 3.12, build123d 0.13.
Run: python case.py [--out export] [--check] [--views]
Datum: rear view, USB left, controls uppermost. X from USB, d = -Y from controls.
Z=0 is the component-side FR4 surface, +Z towards the battery.
"""

import argparse
import math
from dataclasses import dataclass
from itertools import combinations, pairwise
from pathlib import Path

import build123d as bd
import numpy as np

# Measured hardware, including the sleeve and both terminals.
PROFILE = "P10 - Screen-4.7-S3 V2.4 Basic / DXF template and actual cell"
CELL_LENGTH = 70.00
CELL_DIAMETER = 19.00
CONTACT_SLOT_CLEARANCE = 0.35  # half the total thickness allowance in edge guides
CONTACT_EDGE_CLEARANCE = 0.35  # each end of the 12 mm edge
CONTACT_GUIDE_FRONT = 0.12  # part of the thickness allowance on the cell side
CONTACT_BACK_PLAY = 0.04  # stop behind the loaded plate, between the two guides
CONTACT_MOUTH_FLARE, CONTACT_MOUTH_HEIGHT = 0.20, 1.70
CONTACT_WINDOW_WIDTH, CONTACT_WINDOW_DEPTH = 5.80, 2.45  # open U, including the cap
TAB_FACE_CLEARANCE, TAB_EDGE_CLEARANCE = 0.55, 0.35
BUTTON_REST_GAP = 0.22  # nose to switch at the outward stop
BUTTON_GUIDE_CLEARANCE = 0.18  # per side in X/Z
LID_SIDE_CLEARANCE = 0.25  # per flank, horizontal
LID_HEIGHT_CLEARANCE = 0.22  # vertical clearance at the bottom shoulder
WIRE_DIAMETER = 1.40
RIBBON_WIDTH, RIBBON_THICKNESS = 8.0, 0.30
INSERT_EXTRA_COMPRESSION = 0.80
INSERT_ANGLE = 21.0
PLUS_PLATE_THICKNESS, MINUS_PLATE_THICKNESS = 0.40, 0.40  # sheet only, without lances
PLUS_BASE_WIDTH, PLUS_BASE_HEIGHT, PLUS_TOTAL_FREE = 11.0, 12.0, 1.50
MINUS_BASE_WIDTH, MINUS_BASE_HEIGHT, MINUS_TOTAL_FREE = 11.0, 12.0, 11.00
MINUS_TOTAL_WORKING, MINUS_TOTAL_MINIMUM = 6.40, 4.40  # trial, back of plate to tip
TAIL_WIDTH, TAIL_LENGTH = 2.90, 6.80  # from photo scale; both tabs remain straight
EAR_PROJECTION, EAR_SPAN = 0.70, 2.20  # trial, from flat face and along the edge
HEADER_HEIGHT = 15.0  # measured from component face; stays in place
# First page of the battery measuring sheet PDF. A proposed XY area, not a height map.
ZONE_X0, ZONE_X1 = 43.00, 115.00
ZONE_D0, ZONE_D1 = 20.00, 40.00
MEASURED_STRIP_LENGTH = (
    79.00  # earlier caliper measurement; its endpoints were not surveyed
)
OUTSIDE_STEP, STEP_WALL = 1.25, 1.50
WELL_END_MARGIN, WELL_END_WALL = 7.15, 1.70
SEAT_DEPTH, CONTACT_SCREW_U, CONTACT_FEED_U = 5.10, 3.04, 4.80
CONTACT_SCREW_EDGE_INSET = 0.60
JST_PLUG_HEIGHT = 7.40  # provisional envelope of installed plug and first wire bend
LOW_COMPONENT_HEIGHT, WELL_BOTTOM_GAP = 3.25, 1.25
WELL_FLOOR_THICKNESS, JST_AIR_GAP = 2.00, 1.10
CELL_BOTTOM_CLEARANCE = 1.65
REAR_SKIN = 2.80


@dataclass(frozen=True)
class Contact:
    width: float
    height: float
    thickness: float
    free: float  # base front to tip, unloaded
    working: float  # base front to tip with cell seated
    minimum: float  # shortest permitted working projection
    nose_radius: float  # rounded contact crown radius
    foot_radius: float  # base radius of dome/spring envelope
    tab_width: float
    tab_drop: float  # after quarter-turn, tail length along the long side of the cell pocket
    tab_offset_z: float = 0
    crown_offset_y: float = 0.70  # provisional crown relative to installed plate centre
    crown_offset_z: float = 0


POSITIVE = Contact(
    PLUS_BASE_WIDTH,
    PLUS_BASE_HEIGHT,
    PLUS_PLATE_THICKNESS,
    PLUS_TOTAL_FREE - PLUS_PLATE_THICKNESS,
    PLUS_TOTAL_FREE - PLUS_PLATE_THICKNESS,
    PLUS_TOTAL_FREE - PLUS_PLATE_THICKNESS,
    1.0,
    3.55,
    TAIL_WIDTH,
    TAIL_LENGTH,
)
NEGATIVE = Contact(
    MINUS_BASE_WIDTH,
    MINUS_BASE_HEIGHT,
    MINUS_PLATE_THICKNESS,
    MINUS_TOTAL_FREE - MINUS_PLATE_THICKNESS,
    MINUS_TOTAL_WORKING - MINUS_PLATE_THICKNESS,
    MINUS_TOTAL_MINIMUM - MINUS_PLATE_THICKNESS,
    1.35,
    4.00,
    TAIL_WIDTH,
    TAIL_LENGTH,
)

PCB_LENGTH, PCB_WIDTH, PCB_THICKNESS = 118.12, 63.12, 1.60
PCB_MEASURED_LENGTH = (
    118.40  # owner's caliper. End stops accommodate both board lengths.
)
# Visible holes estimated from IMG_1138 projected onto the nominal PCB, in mm.
# They are illustrative. The four case screws lie outside the board.
PCB_HOLES = (
    (114.0, 4.47, 3.60),
    (106.4, 4.63, 3.60),
    (113.6, 48.02, 3.60),
    (106.7, 47.94, 3.60),
    (5.2, 12.70, 3.60),
    (5.3, 4.55, 3.60),
    (5.1, 58.73, 3.60),
)
NOTCH_X0, NOTCH_X1, NOTCH_DEPTH = 8.36, 28.40, 7.25  # antenna-side FR4 cut-out
# h = bare panel + adhesive + optional cover. Set using the actual installed panel.
GLASS_LENGTH, GLASS_WIDTH = 113.90, 62.50
P3_GLASS_X = 2.10
PANEL_DATUM_LENGTH = max(PCB_LENGTH, PCB_MEASURED_LENGTH)
GLASS_X, GLASS_D = PANEL_DATUM_LENGTH - P3_GLASS_X - GLASS_LENGTH, (PCB_WIDTH - GLASS_WIDTH) / 2
ASSEMBLY_TO_GLASS_FACE, PANEL_THICKNESS = 3.00, 0.872
ADHESIVE_THICKNESS = ASSEMBLY_TO_GLASS_FACE - PCB_THICKNESS - PANEL_THICKNESS
ACTIVE_LENGTH, ACTIVE_WIDTH = 103.68, 58.32  # ED047TC1
ACTIVE_X, ACTIVE_D = (
    PANEL_DATUM_LENGTH - (P3_GLASS_X + 1.95 + ACTIVE_LENGTH),
    GLASS_D + 2.10,
)  # confirm from the actual first pixel

# Mirrored optical mask. All three other edges follow the same profile.
PCB_LIFT = 1.00  # relative to the front face, toward the rear
LONG_EDGE_INSET = 1.00  # inward from each of the two long window edges
P3_WINDOW_MARGIN = 1.10
USB_BEZEL_INSET = 3.00  # extend the mirrored mask inward on the USB side only
WINDOW_END_CLEARANCE = 0.20  # retain at least 0.90 mm beside the M3 blind pilot
WINDOW_GPIO_CLEARANCE, WINDOW_KEY_CLEARANCE = 0.50, 0.55
P3_WINDOW_FLARE = 0.74
GLASS_AIR_GAP = 0.65 + PCB_LIFT
# Swept boxes around folded cables, in assembly coordinates (x0,x1,y0,y1,z0,z1).
FLEX_ENVELOPES = (
    (PCB_LENGTH - 12, PCB_LENGTH + 1.55, -49.0, -18.0, -2.62, 2.5),
    (-1.25, 18.0, -18.0, -9.5, -2.55, 2.3),
)
FRONT_SPLIT_HEIGHT = 7.0  # mechanical case joint, independent of the tall header
# Four bare FR4 patches needed at the two short edges. d from the control edge.
LAND_DEPTH, LAND_SPAN = 1.10, 5.00
LAND_D = (5.5, PCB_WIDTH - 5.5)
PCB_AXIAL_FLOAT, PCB_END_PLAY, PCB_SIDE_PLAY = 0.16, 0.45, 0.10
USB_D, USB_SOCKET_WIDTH = (
    23.79,
    8.64,
)  # PDF and DXF mouth axis and nominal metal outline
USB_PROJECTION, USB_SOCKET_HEIGHT = 2.00, 9.00  # owner's metal envelope
USB_LOW_Z = 1.65  # alternate low cable axis; Z is unspecified in both PDFs
USB_Z = USB_SOCKET_HEIGHT / 2  # upper alignment included in the case opening
USB_PLUG_WIDTH, USB_PLUG_HEIGHT, USB_METAL_LENGTH = (
    13.4,
    9.0,
    6.4,
)  # cable body envelope
SD_X, SD_Z = 60.0, 1.12
SD_DXF_REFERENCE_X = (
    61.65  # footprint origin; extra case opening checked to this position
)
SD_SEATED, SD_PRESSED, SD_EJECTED = 0.40, -0.70, 3.8  # signed edge projection
SD_SOCKET_WIDTH = 15.0


@dataclass(frozen=True)
class Key:
    name: str
    x: float  # centre of actuator, from USB edge
    z: float  # above component face
    tip_y: float  # outward projection at rest
    click: float  # from first contact to electrical click
    work: float  # travel allowed by printed stop after first contact
    limit: float  # largest permitted switch travel
    proud: float  # pad projection from case side
    nose_width: float = 1.65
    nose_height: float = 1.18


# Plan positions from the TS_019B footprint references. Z, tip, stroke need measurement.
KEYS = (
    Key("RST", 30.89, 1.20, 0.25, 0.15, 0.24, 0.40, 0.60),
    Key("BOOT_IO0", 40.20, 1.20, 0.04, 0.15, 0.24, 0.40, 0.95),
    Key("IO21", 48.56, 1.20, 0.05, 0.15, 0.24, 0.40, 0.95),
)

# PRINT / HARDWARE. Socket floor and screw seats set the clamp stack mechanically.
WALL = 2.20
DECK_THICKNESS = 2.30
FRONT_SKIN = 1.40
LAND_CLEARANCE = 0.20
CASE_SCREW_LENGTH, CASE_PILOT, CASE_CLEAR = 12.0, 2.50, 3.35  # M3 coarse thread
CASE_AXIS_OUTBOARD = 2.35
CASE_ACCESS, CASE_HEAD_DIAMETER, CASE_HEAD_HEIGHT = 6.40, 5.80, 3.00
CONTACT_SCREW_LENGTH, CONTACT_PILOT, CONTACT_CLEAR = 6.0, 1.65, 2.25  # ST2
HEAD_RECESS = 0.50
KEY_HALF_H = 1.25
COLLAR_Y0, COLLAR_Y1 = 2.80, 4.00
KEY_WIDTH, COLLAR_WIDTH = 5.50, 7.08
LEAF_T, LEAF_H = 0.83, 1.35
LATCH_DEFLECTION = 1.50
LATCH_LENGTH, LATCH_T = 17.0, 1.3
LID_THICKNESS = 2.40
EPS = 0.035

# Derived dimensions
L, W = PCB_LENGTH, PCB_WIDTH
FIT_LENGTH = max(PCB_LENGTH, PCB_MEASURED_LENGTH)
GLASS_BACK = -PCB_THICKNESS - ADHESIVE_THICKNESS
GLASS_FRONT = GLASS_BACK - PANEL_THICKNESS
POCKET_Z = GLASS_FRONT - GLASS_AIR_GAP
FRONT_Z = POCKET_Z - FRONT_SKIN
DECK = FRONT_SPLIT_HEIGHT - PCB_LIFT  # model datum follows the component face of the PCB
MOUNT_TOP = DECK + DECK_THICKNESS
FLOOR_BOTTOM = LOW_COMPONENT_HEIGHT + WELL_BOTTOM_GAP
FLOOR = FLOOR_BOTTOM + WELL_FLOOR_THICKNESS
XL, XR, YB, YT = -6.40, FIT_LENGTH + 6.40, -W - 2.40, 5.70
SPLIT = min(k.z + KEY_HALF_H + BUTTON_GUIDE_CLEARANCE for k in KEYS)
COMB_X0, COMB_X1 = KEYS[0].x - 7.85, KEYS[-1].x + 3.95
WELL_CENTER_X, WELL_CENTER_D = (ZONE_X0 + ZONE_X1) / 2, (ZONE_D0 + ZONE_D1) / 2
CY = -WELL_CENTER_D
R = CELL_DIAMETER / 2
CZ = FLOOR + CELL_BOTTOM_CLEARANCE + R
# The PDF centre locates the battery itself. The two unequal contact stacks sit on its ends.
CELL_X0, CELL_X1 = WELL_CENTER_X - CELL_LENGTH / 2, WELL_CENTER_X + CELL_LENGTH / 2
NX, PX = CELL_X0 - NEGATIVE.working, CELL_X1 + POSITIVE.working
PLATE_GAP = PX - NX
BX0, BX1 = NX - WELL_END_MARGIN, PX + WELL_END_MARGIN
RAISED_BOTTOM, RAISED_FLOOR = FLOOR_BOTTOM + OUTSIDE_STEP, FLOOR + OUTSIDE_STEP
WIRE_LANE_BASE = max(RAISED_BOTTOM, JST_PLUG_HEIGHT + JST_AIR_GAP)
B = max(R + 2.20, POSITIVE.width / 2 + 2.40, NEGATIVE.width / 2 + 2.40)
OUT_B = B + 3.75
LID_Z = CZ + R + max(0.85, 2 * RIBBON_THICKNESS + 0.25)
TOP = LID_Z + LID_THICKNESS
STOP = BX1 - 2.50
LID_LEFT, LID_RIGHT = XL + 0.20, STOP
CARTRIDGE_TOP = TOP - 4.65
WELL_SCREW_SEAT = TOP - 1.65
JST_X0, JST_X1 = 28.8, 41.0
JST_D0, JST_D1 = 0.29 * W, 0.515 * W
JST_SIDE_GAP, JST_STEP_WALL = 0.85, 1.15
RELIEF_X1, RELIEF_D1 = JST_X1 + JST_SIDE_GAP, JST_D1 + JST_SIDE_GAP
HEADER_X0, HEADER_X1 = 40.4, 104.2
HEADER_D0, HEADER_D1 = W * 0.860, W - 0.20
TOOTH_END = LID_RIGHT - 2.00
TOOTH_START = TOOTH_END - 5.0
TOOTH_MID = (TOOTH_END + TOOTH_START) / 2
SERVICE_SHIFT = TOOTH_MID - (BX0 + 0.60)
FRAME_COLOR, TRAY_COLOR, LID_COLOR = "#294952", "#385d63", "#cedad3"
KEY_COLOR, CLIP_COLOR = "#e8aa57", "#72948b"


def box(x0, x1, y0, y1, z0, z1):
    if min(x1 - x0, y1 - y0, z1 - z0) <= 0:
        raise ValueError(f"Invalid box: {(x0, x1, y0, y1, z0, z1)}")
    return bd.Pos(x0, y0, z0) * bd.Box(
        x1 - x0, y1 - y0, z1 - z0, align=(bd.Align.MIN,) * 3
    )


def prism(points, vector):
    wire = bd.Wire.make_polygon(points, close=True)
    return bd.Solid.extrude(bd.Face(wire), vector)


def xy(points, z, h):
    return prism([(x, y, z) for x, y in points], (0, 0, h))


def yz(points, x, length):
    return prism([(x, y, z) for y, z in points], (length, 0, 0))


def roundrect(x0, x1, y0, y1, r, z, h):
    profile = bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, z) * bd.RectangleRounded(
        x1 - x0, y1 - y0, r
    )
    return bd.extrude(profile, amount=h)


def cz(x, y, z0, z1, diam):
    return bd.Solid.make_cylinder(diam / 2, z1 - z0, bd.Plane(origin=(x, y, z0)))


def cx(x0, x1, y, z, r):
    return bd.Solid.make_cylinder(
        r, x1 - x0, bd.Plane(origin=(x0, y, z), z_dir=(1, 0, 0))
    )


def fuse(*shapes):
    return shapes[0].fuse(*shapes[1:]) if len(shapes) > 1 else shapes[0]


def named(s, name, color):
    s.label = name
    s.color = bd.Color(color)
    return s


def shifted(s, x=0, y=0, z=0):
    return s.translate((x, y, z))


def smooth(s):
    return s * s * (3 - s) / 2  # point-loaded cantilever, clamped end s=0


def outline(z, h):
    return roundrect(XL, XR, YB, YT, 3.6, z, h)


def p3_window(z, extra):
    margin = P3_WINDOW_MARGIN + extra
    x0 = ACTIVE_X - margin + USB_BEZEL_INSET
    x1 = ACTIVE_X + ACTIVE_LENGTH + margin
    return bd.Pos((x0 + x1) / 2, -ACTIVE_D - ACTIVE_WIDTH / 2, z) * bd.RectangleRounded(
        x1 - x0, ACTIVE_WIDTH + 2 * (margin - LONG_EDGE_INSET), min(0.60, margin)
    )


def cavity_section(z, end_clearance=WINDOW_END_CLEARANCE):
    length = FIT_LENGTH + 2 * end_clearance
    height = W + WINDOW_GPIO_CLEARANCE + WINDOW_KEY_CLEARANCE
    centre_y = (-W - WINDOW_GPIO_CLEARANCE + WINDOW_KEY_CLEARANCE) / 2
    return bd.Pos(FIT_LENGTH / 2, centre_y, z) * bd.RectangleRounded(
        length, height, 0.45
    )


def usb_relief():
    w = max(USB_SOCKET_WIDTH, USB_PLUG_WIDTH) / 2 + 0.65
    h = max(USB_SOCKET_HEIGHT, USB_PLUG_HEIGHT) / 2 + 0.60
    return box(
        XL - 2,
        -USB_PROJECTION + 0.18,
        -USB_D - w,
        -USB_D + w,
        min(USB_Z, USB_LOW_Z) - h,
        max(USB_Z, USB_LOW_Z) + h,
    )


def sd_relief():
    # Recess reaches inboard of the fully depressed card. Wider behind the entry.
    w = 7.75
    cut = xy(
        [
            (SD_X - 6.25, -3.0),
            (SD_X + w, -3.0),
            (SD_X + w, 1.0),
            (SD_X + w + 1.70, YT + 1),
            (SD_X - 6.25, YT + 1),
            (SD_X - 6.25, 1.0),
        ],
        SD_Z - 1.65,
        DECK + 7,
    )
    scoop = box(SD_X - 6.25, SD_X + w, 0.50, YT + 1, FRONT_Z + 1.25, DECK + 2)
    return cut.fuse(scoop)


def keeper_positions():
    for right in (False, True):
        for d in LAND_D:
            yield right, -d


def end_place(s, right):
    return shifted(s.mirror(bd.Plane.YZ), x=FIT_LENGTH) if right else s


def keeper_blank(y, f=0):
    return box(
        -5.37 - f,
        LAND_DEPTH + f,
        y - LAND_SPAN / 2 - f,
        y + LAND_SPAN / 2 + f,
        PCB_AXIAL_FLOAT,
        DECK + f,
    )


def pcb_keeper(right, y):
    s = keeper_blank(y).cut(cz(-CASE_AXIS_OUTBOARD, y, -1, DECK + 1, CASE_CLEAR))
    return end_place(s, right)


def screw_x(right):
    return FIT_LENGTH + CASE_AXIS_OUTBOARD if right else -CASE_AXIS_OUTBOARD


def button_travel(k):
    return BUTTON_REST_GAP + k.work


def button(k, push=0):
    """Individually sprung key. At full travel the wide collar lands on the frame."""
    x, z = k.x, k.z
    lo, hi = z - KEY_HALF_H, z + KEY_HALF_H
    front = roundrect(
        x - KEY_WIDTH / 2,
        x + KEY_WIDTH / 2,
        3.30,
        YT + k.proud,
        0.42,
        lo,
        2 * KEY_HALF_H + 0.24 + LEAF_H,
    )
    collar = box(
        x - COLLAR_WIDTH / 2, x + COLLAR_WIDTH / 2, COLLAR_Y0, COLLAR_Y1, lo, hi
    )
    tip = box(
        x - k.nose_width / 2,
        x + k.nose_width / 2,
        k.tip_y + BUTTON_REST_GAP,
        3.20,
        z - k.nose_height / 2,
        z + k.nose_height / 2,
    )
    beamz = hi + 0.24
    link = box(x - 2.66, x - 1.72, 1.68, 3.52, z + 0.12, beamz + LEAF_H)
    moving = shifted(fuse(front, collar, tip, link), y=-push)
    root = x + 3.94
    end = x - 2.08
    pts = []
    for i in range(13):
        t = i / 12
        pts.append((root + (end - root) * t, 1.72 - push * smooth(t)))
    leaf = xy(pts + [(a, b + LEAF_T) for a, b in reversed(pts)], beamz, LEAF_H)
    anchor = box(root - 0.10, x + 5.22, 0.94, 3.02, hi + 0.18, beamz + LEAF_H)
    neck = box(root - 0.10, x + 5.22, -1.35, 2.58, SPLIT, beamz + LEAF_H)
    hook = box(root - 1.14, x + 6.24, -3.0, -1.18, SPLIT, beamz + LEAF_H)
    return mirror_key(fuse(moving, leaf, anchor, neck, hook), k)


def mirror_key(s, k):
    return s.mirror(bd.Plane(origin=(k.x, 0, 0), z_dir=(1, 0, 0)))


def track_cuts(k):
    x, z = k.x, k.z
    c = BUTTON_GUIDE_CLEARANCE
    t = button_travel(k)
    lo = z - KEY_HALF_H - c
    # Open U-guides permit insertion from the rear before fitting the comb.
    cuts = [
        box(
            x - KEY_WIDTH / 2 - c,
            x + KEY_WIDTH / 2 + c,
            COLLAR_Y1 - 0.03,
            YT + 2,
            lo,
            DECK + 0.1,
        ),
        box(
            x - COLLAR_WIDTH / 2 - c,
            x + COLLAR_WIDTH / 2 + c,
            COLLAR_Y0 - t,
            COLLAR_Y1,
            lo,
            DECK + 0.1,
        ),
        box(
            x - k.nose_width / 2 - c,
            x + k.nose_width / 2 + c,
            -1.8,
            COLLAR_Y0 + 0.1,
            z - k.nose_height / 2 - c,
            DECK + 0.1,
        ),
        box(
            x - COLLAR_WIDTH / 2 - c,
            x + k.nose_width / 2 + c,
            -1.8,
            COLLAR_Y0 + 0.1,
            z + 0.12 - c,
            DECK + 0.1,
        ),
    ]
    return [mirror_key(s, k) for s in cuts]


def comb_region(extra=0):
    return box(COMB_X0 - extra, COMB_X1 + extra, -4.50 - extra, YT + 1, SPLIT, DECK + 1)


def comb_blank(x0, x1, keys):
    # One open spring gallery. Each T-foot has its own close-fitting locating pocket.
    s = box(x0, x1, -4.50, YT, SPLIT, DECK - 0.07)
    for k in keys:
        x = k.x
        h = k.z + KEY_HALF_H + 0.24 + LEAF_H + BUTTON_GUIDE_CLEARANCE
        cuts = [
            box(
                x - KEY_WIDTH / 2 - BUTTON_GUIDE_CLEARANCE,
                x + KEY_WIDTH / 2 + BUTTON_GUIDE_CLEARANCE,
                3.56,
                YT + 1,
                SPLIT - 0.1,
                h,
            ),
            box(x - 4.25, x + 6.32, -0.14, 3.58, SPLIT - 0.1, h),
            box(x + 3.84 - 0.08, x + 5.22 + 0.08, -1.38, 0.10, SPLIT - 0.1, h),
            box(x + 2.80 - 0.08, x + 6.24 + 0.08, -3.07, -1.11, SPLIT - 0.1, h),
        ]
        s = s.cut(*(mirror_key(v, k) for v in cuts))
    return s


def comb_screws():
    return [(KEYS[0].x, -2.55), (KEYS[-1].x, -2.55)]


def comb():
    s = comb_blank(COMB_X0, COMB_X1, KEYS)
    return s.cut(
        *(cz(x, y, SPLIT - 0.1, DECK + 0.1, CONTACT_PILOT) for x, y in comb_screws())
    )


def frame():
    s = outline(FRONT_Z, DECK - FRONT_Z)
    s = bd.chamfer(s.edges().group_by(bd.Axis.Z)[0], length=0.55)
    inside = roundrect(
        -2.25, FIT_LENGTH + 2.25, -W - 0.50, 0.55, 1.0, POCKET_Z, DECK - POCKET_Z + 1
    )
    s = s.cut(inside)
    for right, y in keeper_positions():
        # Support only the exposed FR4 at the four short-end lands.
        post = box(-5.9, -PCB_END_PLAY / 2, y - 3.9, y + 3.9, FRONT_Z + 0.15, DECK)
        foot = box(
            -3.2,
            LAND_DEPTH,
            y - LAND_SPAN / 2,
            y + LAND_SPAN / 2,
            FRONT_Z + 0.2,
            -PCB_THICKNESS,
        )
        post = fuse(post, foot).cut(
            keeper_blank(y, 0.16), cz(-CASE_AXIS_OUTBOARD, y, FRONT_Z + 0.78, DECK + 1, CASE_PILOT)
        )
        s = s.fuse(end_place(post, right))
        s = s.cut(end_place(keeper_blank(y, 0.16), right))
        # Lead the short PCB ends into their seats; retain the thread wall below Z=0.
        edge = -PCB_END_PLAY / 2
        pts = [(edge, 0.20), (edge-.70, 1.30), (edge-.70, DECK+.10),
               (edge+.30, DECK+.10), (edge+.30, 0.20)]
        lead = prism([(xx, y-4.1, zz) for xx, zz in pts], (0,8.2,0))
        s = s.cut(end_place(lead, right))
    # Far and near edge datums establish switch travel independently of screw torque.
    for x in (4.3, FIT_LENGTH - 4.3):
        s = s.fuse(
            box(x - 1.8, x + 1.8, -W - 0.80, -W, -PCB_THICKNESS, 0),
            box(x - 1.8, x + 1.8, PCB_SIDE_PLAY, 0.85, -PCB_THICKNESS, 0),
        )
        # Bevel the tops of both width stops; their lower faces locate the switches.
        for edge, sign in ((-W,-1), (PCB_SIDE_PLAY,1)):
            s = s.cut(yz([(edge,-.70), (edge+sign*.45,0), (edge+sign*.45,.10),
                          (edge-sign*.05,.10), (edge-sign*.05,-.70)], x-1.81,3.62))
    s = s.cut(
        comb_region(0.14),
        *(c for k in KEYS for c in track_cuts(k)),
        usb_relief(),
        sd_relief(),
    )
    # At the split the far end of the inset liner sits in a shallow shoulder.
    # Keep the perimeter skin and the end-keeper lands at their full width.
    s = s.cut(
        box(
            BX0 - 0.32,
            BX1 + 0.32,
            CY - OUT_B - 0.32,
            CY + OUT_B + 0.32,
            RAISED_BOTTOM - 0.32,
            max(DECK, RAISED_BOTTOM) + 0.10,
        )
    )
    # Drill through the complete post including its original perimeter skin.
    for right, y in keeper_positions():
        s = s.cut(cz(screw_x(right), y, FRONT_Z + 0.78, DECK + 1, CASE_PILOT))
    # The front mask ends at the pocket floor. Open the cavity behind it
    # to the full board width so the mask cannot bear against the glass.
    front_window = bd.loft([
        p3_window(FRONT_Z - 0.1, P3_WINDOW_FLARE),
        p3_window(POCKET_Z + 0.03, 0.0),
    ], ruled=True)
    behind_mask = bd.loft([
        cavity_section(POCKET_Z),
        cavity_section(GLASS_FRONT + 0.08),
        cavity_section(-PCB_THICKNESS - 0.52, end_clearance=-LAND_DEPTH - 0.12),
        cavity_section(-PCB_THICKNESS, end_clearance=-LAND_DEPTH - 0.12),
    ], ruled=True)
    s = s.cut(front_window, behind_mask)
    return s.clean()


def contact_layout(c):
    # Local terminal coordinates. pole_place maps the tab side to the button edge.
    yc = -c.crown_offset_y
    btm = CZ - c.width / 2 - c.crown_offset_z
    lead_y = yc - c.height / 2 - c.tab_drop * 0.80
    return yc, btm, btm + c.width + 0.18, lead_y


def terminal_screw_ys(c):
    half_pitch = c.height / 2 - CONTACT_SCREW_EDGE_INSET
    return -c.crown_offset_y - half_pitch, -c.crown_offset_y + half_pitch


def terminal_passages(c):
    yc, _, _, lead_y = contact_layout(c)
    z = CZ - c.crown_offset_z + c.tab_offset_z
    tail_end = yc - c.height / 2 - c.tab_drop
    # Drop in a wired plate from the open back of the unassembled cartridge.
    tab_front = -CONTACT_GUIDE_FRONT
    tab_back = tab_front + c.thickness + 2 * TAB_FACE_CLEARANCE
    tab = box(
        tab_front,
        tab_back,
        tail_end - TAB_EDGE_CLEARANCE,
        yc - c.height / 2 + 0.10,
        z - c.tab_width / 2 - TAB_EDGE_CLEARANCE,
        TOP,
    )
    solder = box(
        c.thickness - 0.06,
        CONTACT_FEED_U + 1.0,
        lead_y - 1.40,
        lead_y + 1.40,
        z - 1.40,
        TOP,
    )
    feed = cz(
        CONTACT_FEED_U, lead_y, FLOOR_BOTTOM - 0.30, z + 1.5, WIRE_DIAMETER + 1.20
    )
    wing = box(
        -2.0,
        tab_back,
        tail_end - TAB_EDGE_CLEARANCE,
        yc - c.height / 2 - CONTACT_EDGE_CLEARANCE,
        z - c.tab_width / 2 - TAB_EDGE_CLEARANCE,
        TOP,
    )
    return tab, wing, solder, feed


def terminal_pocket_cuts(c):
    """Tools in local coordinates; apply to the finished liner and to the coupon."""
    yc, btm, top, _ = contact_layout(c)
    w = c.height / 2
    lo, hi = yc - w - CONTACT_EDGE_CLEARANCE, yc + w + CONTACT_EDGE_CLEARANCE
    front = -CONTACT_GUIDE_FRONT
    back = front + c.thickness + 2 * CONTACT_SLOT_CLEARANCE
    stop = c.thickness + CONTACT_BACK_PLAY
    above = TOP + 0.3
    # The two outer edges have a running fit. Two strips of backing closer to
    # the centre take the spring load. The front lips retain the plate at its edges.
    plate = box(front, stop, lo, hi, btm, above)
    rails = [
        box(stop - EPS, back, a, b, btm, above)
        for a, b in ((lo, yc - w + 1.65), (yc + w - 1.65, hi))
    ]
    # Flare the full width of the entrance, then lead into the narrower rails.
    section = [
        (-2.0, top - CONTACT_MOUTH_HEIGHT),
        (stop, top - CONTACT_MOUTH_HEIGHT),
        (back + CONTACT_MOUTH_FLARE, top),
        (back + CONTACT_MOUTH_FLARE, above),
        (-2.0, above),
    ]
    funnel = prism([(u, lo, z) for u, z in section], (0, hi - lo, 0))
    face = box(-2.0, 0.04, yc - w + 1.10, yc + w - 1.10, btm + 0.85, above)
    # Both bent ears travel down this open vertical track. It includes the lower
    # sill, where a plain rectangular battery-facing window would stop the first ear.
    ear = box(
        -max(2.0, EAR_PROJECTION + 0.35),
        0.08,
        yc - EAR_SPAN / 2 - 0.35,
        yc + EAR_SPAN / 2 + 0.35,
        btm - 0.05,
        above,
    )
    # A U cut into the backing lets the plate and ears be seen through the cap.
    window = box(
        -2.0,
        CONTACT_WINDOW_DEPTH,
        yc - CONTACT_WINDOW_WIDTH / 2,
        yc + CONTACT_WINDOW_WIDTH / 2,
        btm + 1.05,
        above,
    )
    return plate, *rails, funnel, face, ear, window, *terminal_passages(c)


def seat_blank(c):
    yc, _, top, _ = contact_layout(c)
    w = c.height / 2
    lip = min(1.15, c.working - 0.10)
    block = box(-lip, SEAT_DEPTH, yc - w - 1.7, yc + w + 1.7, FLOOR - EPS, top)
    for y in terminal_screw_ys(c):
        block = block.cut(cz(CONTACT_SCREW_U, y, top - 4.8, top + 0.1, CONTACT_PILOT))
    return block


def pole_place(s, positive):
    # Reflect the complete pocket, contact, retainer, screws and wiring together.
    s = s.mirror(bd.Plane.XZ)
    return shifted(s if positive else s.mirror(bd.Plane.YZ), x=PX if positive else NX, y=CY)


def cap(c, positive):
    yc, _, top, _ = contact_layout(c)
    w = c.height / 2
    cap = box(-0.75, SEAT_DEPTH, yc - w - 1.65, yc + w + 1.65, top, top + 1.8)
    notch = box(
        -1.0,
        CONTACT_WINDOW_DEPTH,
        yc - CONTACT_WINDOW_WIDTH / 2,
        yc + CONTACT_WINDOW_WIDTH / 2,
        top - EPS,
        top + 2.0,
    )
    cap = cap.cut(
        notch,
        *(
            cz(CONTACT_SCREW_U, y, top - EPS, top + 2.0, CONTACT_CLEAR)
            for y in terminal_screw_ys(c)
        ),
    )
    # Raised polarity keeps the full thickness of the crossbar.
    mark_x = (CONTACT_WINDOW_DEPTH + SEAT_DEPTH) / 2
    a = box(mark_x - 1.08, mark_x + 1.08, yc - 0.50, yc + 0.50, top + 1.78, top + 2.28)
    if positive:
        a = a.fuse(
            box(
                mark_x - 0.50,
                mark_x + 0.50,
                yc - 1.65,
                yc + 1.65,
                top + 1.78,
                top + 2.28,
            )
        )
    return pole_place(cap.fuse(a), positive)


def groove():
    bottom = LID_Z - LID_HEIGHT_CLEARANCE
    # Continue the flanks above the lid. At TOP the horizontal gap is LID_SIDE_CLEARANCE.
    slope = 1.7 / LID_THICKNESS

    def half(z):
        return B + 1.45 + LID_SIDE_CLEARANCE - slope * (z - LID_Z)

    top = TOP + 0.8
    return yz(
        [
            (CY - half(bottom), bottom),
            (CY + half(bottom), bottom),
            (CY + half(top), top),
            (CY - half(top), top),
        ],
        XL - 1,
        STOP - XL + 1,
    )


def catch_windows():
    for x in (TOOTH_MID, TOOTH_MID - SERVICE_SHIFT):
        yield box(
            x - 3.50, x + 3.50, CY + B - 1.1, CY + OUT_B + 1, LID_Z - 0.33, TOP + 0.5
        )


def lid(deflection=0):
    base = B + 1.45
    top = base - 1.70
    panel = yz(
        [(CY - base, LID_Z), (CY + base, LID_Z), (CY + top, TOP), (CY - top, TOP)],
        LID_LEFT,
        LID_RIGHT - LID_LEFT,
    )
    root = TOOTH_START - LATCH_LENGTH
    outer = CY + B - 0.67
    panel = panel.cut(
        box(
            root,
            TOOTH_END + 0.9,
            outer - LATCH_T - 2.0,
            CY + OUT_B + 1,
            LID_Z - 0.3,
            TOP + 0.3,
        )
    )
    track = [
        (
            root - 0.12 + (TOOTH_START - root + 0.12) * i / 20,
            outer - deflection * smooth(i / 20),
        )
        for i in range(21)
    ]
    beam = xy(
        track + [(x, y - LATCH_T) for x, y in reversed(track)], LID_Z, LID_THICKNESS
    )
    y = CY + B + 1.30 - deflection
    pad = xy(
        [
            (TOOTH_START - 0.06, outer - LATCH_T - deflection),
            (TOOTH_END, outer - LATCH_T - deflection),
            (TOOTH_END, y - 0.40),
            (TOOTH_END - 0.55, y),
            (TOOTH_START, y),
        ],
        LID_Z,
        LID_THICKNESS,
    )
    s = fuse(panel, beam, pad)
    # Recessed thumb lands on the outer face.
    for x in (LID_LEFT + 9, LID_LEFT + 12, LID_LEFT + 15):
        s = s.cut(roundrect(x, x + 1.15, CY - 5.2, CY + 5.2, 0.48, TOP - 0.44, 0.65))
    return s


def well_screws():
    return [
        (x, CY + sign * (OUT_B + 2.15))
        for x in (BX0 + 12.8, BX1 - 15.8)
        for sign in (-1, 1)
    ]


def shell_access():
    """Blind pockets give a fingertip room to push the lid tooth sideways."""
    for x in (TOOTH_MID, TOOTH_MID - SERVICE_SHIFT):
        yield roundrect(
            x - 5.60,
            x + 5.60,
            CY + B + 1.75,
            CY + OUT_B + 7.70,
            2.0,
            LID_Z - 0.42,
            TOP - LID_Z + 0.65,
        )


def case_back():
    # Rear face down on the bed. Shelves, rail flanks and the battery stop belong to the skin.
    rim = outline(DECK, TOP - DECK).cut(
        roundrect(
            XL + WALL,
            XR - WALL,
            YB + WALL,
            YT - WALL,
            1.5,
            DECK - 0.1,
            TOP - REAR_SKIN - DECK + 0.1,
        )
    )
    rim = rim.cut(usb_relief())
    track = box(XL, BX1, CY - OUT_B, CY + OUT_B, CARTRIDGE_TOP, TOP)
    shell = rim.fuse(track)
    for x, y in well_screws():
        shell = shell.fuse(cz(x, y, CARTRIDGE_TOP, TOP, 6.2))
    for x in (TOOTH_MID, TOOTH_MID - SERVICE_SHIFT):
        blind = roundrect(
            x - 6.45,
            x + 6.45,
            CY + B,
            CY + OUT_B + 8.6,
            2.2,
            LID_Z - 2.1,
            TOP - LID_Z + 2.1,
        )
        shell = shell.fuse(blind & outline(LID_Z - 2.1, TOP - LID_Z + 2.1))
    bay_opening = box(
        BX0 + WELL_END_WALL,
        BX1 - WELL_END_WALL,
        CY - B,
        CY + B,
        CARTRIDGE_TOP - 0.15,
        TOP + 0.2,
    )
    shell = shell.cut(bay_opening, groove(), *catch_windows(), *shell_access())
    # Screw seats stay close to the PCB. The long access bores open onto the rear.
    mounts = [
        (screw_x(right), y, MOUNT_TOP - HEAD_RECESS, CASE_CLEAR, CASE_ACCESS)
        for right, y in keeper_positions()
    ]
    mounts += [(x, y, MOUNT_TOP + PCB_LIFT, CONTACT_CLEAR, 4.65) for x, y in comb_screws()]
    for x, y, z, clearance, counterbore in mounts:
        shell = shell.fuse(
            cz(x, y, DECK, TOP, counterbore + 1.95) & outline(DECK, TOP - DECK)
        )
        shell = shell.cut(
            cz(x, y, DECK - 0.1, z + 0.1, clearance),
            cz(x, y, z, TOP + 0.2, counterbore),
        )
    for x, y in well_screws():
        shell = shell.cut(
            cz(x, y, CARTRIDGE_TOP - 0.1, TOP + 0.2, CONTACT_CLEAR),
            cz(x, y, WELL_SCREW_SEAT, TOP + 0.2, 4.4),
        )
    # Polarity marks can be read before inserting the cell or while the lid is open.
    y = CY - OUT_B - 4.0
    for x, positive in ((PX - 4, True), (NX + 4, False)):
        sign = box(x - 2.45, x + 2.45, y - 0.5, y + 0.5, TOP - 0.50, TOP + 0.15)
        if positive:
            sign = sign.fuse(
                box(x - 0.50, x + 0.50, y - 2.45, y + 2.45, TOP - 0.50, TOP + 0.15)
            )
        shell = shell.cut(sign)
    return shell.clean()


def wire_lane_y(x):
    x0, x1 = PX + CONTACT_FEED_U, NX - CONTACT_FEED_U
    yp = CY - contact_layout(POSITIVE)[3]
    yn = CY - contact_layout(NEGATIVE)[3]
    return yp + (yn - yp) * (x - x0) / (x1 - x0)


def wire_channel(x0, x1, half, z0, z1):
    ya, yb = wire_lane_y(x0), wire_lane_y(x1)
    return xy(
        [(x0, ya - half), (x1, yb - half), (x1, yb + half), (x0, ya + half)],
        z0,
        z1 - z0,
    )


def battery_clearance_areas(expand=0):
    """Rectangles over the plugged JST and the first bend of its leads; d increases into the PCB."""
    return (
        (
            min(BX0 - WALL, JST_X0 - JST_SIDE_GAP) - expand,
            RELIEF_X1 + expand,
            -RELIEF_D1 - expand,
            CY + OUT_B + WALL,
        ),
        (
            min(BX0 - WALL, 30.0) - expand,
            47.2 + JST_SIDE_GAP + expand,
            -JST_D0 - JST_SIDE_GAP - expand,
            CY + OUT_B + WALL,
        ),
    )


def battery_well():
    def footprint(z, h):
        return roundrect(BX0, BX1, CY - OUT_B, CY + OUT_B, 2.4, z, h)

    # The deep outer face is exactly the proposed 72 x 20 window. A solid return
    # around its four edges joins it to the higher floor supporting the terminals.
    s = footprint(RAISED_BOTTOM, CARTRIDGE_TOP - RAISED_BOTTOM)
    s = s.cut(
        box(
            BX0 + WELL_END_WALL,
            BX1 - WELL_END_WALL,
            CY - B,
            CY + B,
            RAISED_FLOOR,
            CARTRIDGE_TOP + 0.2,
        )
    )
    s = s.fuse(box(ZONE_X0, ZONE_X1, -ZONE_D1, -ZONE_D0, FLOOR_BOTTOM, RAISED_FLOOR))
    s = s.cut(
        box(
            ZONE_X0 + STEP_WALL,
            ZONE_X1 - STEP_WALL,
            -ZONE_D1 + STEP_WALL,
            -ZONE_D0 - STEP_WALL,
            FLOOR,
            RAISED_FLOOR + 0.1,
        )
    )
    for x, y in well_screws():
        sign = 1 if y > CY else -1
        inside = CY + sign * (OUT_B - 0.8)
        ear = cz(x, y, CARTRIDGE_TOP - 5.5, CARTRIDGE_TOP, 6.2)
        web = box(
            x - 2.65,
            x + 2.65,
            min(inside, y),
            max(inside, y),
            CARTRIDGE_TOP - 5.5,
            CARTRIDGE_TOP,
        )
        s = s.fuse(ear, web).cut(
            cz(x, y, CARTRIDGE_TOP - 4.8, CARTRIDGE_TOP + 0.2, CONTACT_PILOT)
        )

    # Offset footprints leave a printable vertical return even when the step is taller than the floor.
    relief_z = JST_PLUG_HEIGHT + JST_AIR_GAP
    roof_z = relief_z + WELL_FLOOR_THICKNESS
    for bounds in battery_clearance_areas(JST_STEP_WALL):
        roof = box(*bounds, RAISED_BOTTOM, roof_z)
        s = s.fuse(roof & footprint(RAISED_BOTTOM, roof_z - RAISED_BOTTOM))
    for c, positive in ((POSITIVE, True), (NEGATIVE, False)):
        s = s.fuse(pole_place(seat_blank(c), positive))
    for x in (WELL_CENTER_X - CELL_LENGTH * 0.26, WELL_CENTER_X + CELL_LENGTH * 0.26):
        rib = box(
            x - 2.4, x + 2.4, CY - B - 0.1, CY + B + 0.1, FLOOR - 0.05, FLOOR + 5.3
        )
        rib = rib.cut(cx(x - 2.6, x + 2.6, CY, CZ + 0.20, R + 0.20))
        s = s.fuse(rib)
    s = s.cut(
        box(
            WELL_CENTER_X - (RIBBON_WIDTH + 1.5) / 2,
            WELL_CENTER_X + (RIBBON_WIDTH + 1.5) / 2,
            -ZONE_D1 + STEP_WALL + 0.50,
            -ZONE_D0 - STEP_WALL - 0.50,
            FLOOR - 0.48,
            FLOOR + 0.12,
        )
    )
    # The button-side channel passes above the fitted JST plug.
    groove_roof = WIRE_LANE_BASE + WIRE_DIAMETER + 0.20
    half = WIRE_DIAMETER + 0.45
    blind_end = PX + CONTACT_FEED_U  # the round wire bore completes the end of the channel
    s = s.fuse(wire_channel(BX0, min(BX1, blind_end + 0.95), half + 0.95, FLOOR, groove_roof + WELL_FLOOR_THICKNESS))
    s = s.cut(wire_channel(BX0 - 0.2, blind_end, half, FLOOR_BOTTOM - 0.2, groove_roof))
    for bounds in battery_clearance_areas():
        s = s.cut(box(*bounds, FLOOR_BOTTOM - 0.2, relief_z))
    for c, positive in ((POSITIVE, True), (NEGATIVE, False)):
        s = s.cut(*(pole_place(ch, positive) for ch in terminal_pocket_cuts(c)))
    return s.clean()


def coupon():
    # Same pocket, switch guide, return anchor and stops. The comb is secured by two screws.
    k = KEYS[0]
    x = k.x
    y0 = -32.0
    n = x - 8.2
    p = x + 8.2
    zbase = FLOOR  # seat pole shapes are translated down onto a common coupon base
    shiftz = FRONT_Z + 2.2 - zbase
    base = box(x - 18.0, x + 18.0, y0, YT, FRONT_Z, FRONT_Z + 2.22)
    for c, pos, xx in ((POSITIVE, True, p), (NEGATIVE, False, n)):
        offset = (xx - (PX if pos else NX), -16.0 - CY, shiftz)
        base = base.fuse(shifted(pole_place(seat_blank(c), pos), *offset))
        base = base.cut(
            *(shifted(pole_place(ch, pos), *offset) for ch in terminal_pocket_cuts(c))
        )
    # Sight marks next to the spring: unloaded, seated, compressed for insertion.
    # Long middle mark = seated working point. Push the contact with a plastic straightedge.
    for proj, y0_mark, y1_mark in (
        (NEGATIVE.free, -7.35, -5.25),
        (NEGATIVE.working, -7.35, -3.55),
        (NEGATIVE.working - INSERT_EXTRA_COMPRESSION, -10.70, -8.55),
    ):
        mark = n + proj
        base = base.cut(
            box(
                mark - 0.22,
                mark + 0.22,
                y0_mark,
                y1_mark,
                FRONT_Z + 2.22 - 0.50,
                FRONT_Z + 2.35,
            )
        )
    guide = box(x - 12.0, x + 12.6, 0.55, YT, FRONT_Z + 0.1, SPLIT)
    cover = comb_blank(x - 12.0, x + 12.6, (k,))
    cutters = track_cuts(k)
    guide = guide.cut(*cutters)
    for dx in (-9.0, 9.3):
        guide = guide.cut(cz(x + dx, 2.65, SPLIT - 4.8, SPLIT + 0.1, CONTACT_PILOT))
        cover = cover.cut(
            cz(x + dx, 2.65, SPLIT - 0.1, DECK + 0.1, CONTACT_CLEAR),
            cz(x + dx, 2.65, SPLIT + 1.85, DECK + 0.1, 4.2),
        )
    # A compliant witness at the resting switch face makes the air gap gaugeable.
    face = k.tip_y
    foot = FRONT_Z + 2.16
    witness = yz(
        [
            (face - 1.90, foot),
            (face - 0.65, foot),
            (face - 0.65, k.z - 1.15),
            (face, k.z - 0.48),
            (face, k.z + 0.76),
            (face - 1.25, k.z + 0.76),
            (face - 1.25, k.z - 0.48),
            (face - 1.90, k.z - 1.15),
        ],
        x - 0.79,
        1.58,
    )
    return fuse(base, guide, witness).clean(), cover


def printed_parts():
    parts = {
        "01_frame": named(frame(), "01_frame", FRAME_COLOR),
        "02_back": named(case_back(), "02_back", TRAY_COLOR),
        "05_battery_well": named(battery_well(), "05_battery_well", "#617d76"),
        "03_lid": named(lid(), "03_lid", LID_COLOR),
        "04_guide": named(comb(), "04_guide", FRAME_COLOR),
    }
    for k in KEYS:
        parts[k.name] = named(button(k), k.name, KEY_COLOR)
    for i, (right, y) in enumerate(keeper_positions(), 1):
        key = f"clip_PCB_{i}"
        parts[key] = named(pcb_keeper(right, y), key, CLIP_COLOR)
    for c, pos, key in (
        (POSITIVE, True, "clip_plus"),
        (NEGATIVE, False, "clip_minus"),
    ):
        parts[key] = named(cap(c, pos), key, CLIP_COLOR)
    return parts


def switch_ref(k, push=0):
    # Stock plunger translates with the printed nose after the initial air gap.
    face = k.tip_y - max(0.0, push - BUTTON_REST_GAP)
    ybody = k.tip_y - 0.70
    housing = box(k.x - 2.32, k.x + 2.32, ybody - 2.75, ybody, 0, k.z + 0.80)
    tip = box(k.x - 0.83, k.x + 0.83, ybody, face, k.z - 0.48, k.z + 0.48)
    return housing.fuse(tip)


def pcb_outline(length):
    pcb = xy(
        [
            (0, 0),
            (length, 0),
            (length, -W),
            (NOTCH_X1, -W),
            (NOTCH_X1, -W + NOTCH_DEPTH),
            (NOTCH_X0, -W + NOTCH_DEPTH),
            (NOTCH_X0, -W),
            (0, -W),
        ],
        -PCB_THICKNESS,
        PCB_THICKNESS,
    )
    for x, d, diam in PCB_HOLES:
        pcb = pcb.cut(cz(x, -d, -PCB_THICKNESS - 0.1, 0.1, diam))
    return pcb


def electronic_refs():
    pcb = pcb_outline(PCB_LENGTH)
    glass = box(
        GLASS_X,
        GLASS_X + GLASS_LENGTH,
        -GLASS_D - GLASS_WIDTH,
        -GLASS_D,
        GLASS_FRONT,
        GLASS_BACK,
    )
    pixels = box(
        ACTIVE_X,
        ACTIVE_X + ACTIVE_LENGTH,
        -ACTIVE_D - ACTIVE_WIDTH,
        -ACTIVE_D,
        GLASS_FRONT,
        GLASS_FRONT + 0.07,
    )
    z = USB_Z
    u = -USB_PROJECTION
    usb = box(
        u,
        u + 7.35,
        -USB_D - USB_SOCKET_WIDTH / 2,
        -USB_D + USB_SOCKET_WIDTH / 2,
        z - USB_SOCKET_HEIGHT / 2,
        z + USB_SOCKET_HEIGHT / 2,
    )
    usb = usb.cut(
        box(u - 0.05, u + 6.60, -USB_D - 4.23, -USB_D + 4.23, z - 1.32, z + 1.32)
    )
    sd = box(
        SD_X - SD_SOCKET_WIDTH / 2,
        SD_X + SD_SOCKET_WIDTH / 2,
        -17.2,
        -1.36,
        0.06,
        SD_Z + 1.04,
    )
    sd = sd.cut(box(SD_X - 5.70, SD_X + 5.70, -16.90, -1.20, SD_Z - 0.60, SD_Z + 0.60))
    refs = {
        "REF_PCB": named(pcb, "REF_PCB", "#344a44"),
        "REF_glass": named(glass.cut(pixels), "REF_glass", "#898e87"),
        "REF_pixels": named(pixels, "REF_pixels", "#dce2d7"),
        "REF_USB": named(usb, "REF_USB", "#b4c0c1"),
        "REF_microSD": named(sd, "REF_microSD", "#b4c0c1"),
    }
    # Footprints from the rear photo, normalized to W. The header height is measured;
    # the other heights are explicit envelopes. The lead can turn along the key edge.
    zones = {
        "REF_GPIO_clearance": (
            HEADER_X0,
            HEADER_X1,
            -HEADER_D1,
            -HEADER_D0,
            0.0,
            HEADER_HEIGHT,
        ),
        "REF_JST_with_plug": (
            JST_X0,
            JST_X1,
            -JST_D1,
            -JST_D0,
            0.0,
            JST_PLUG_HEIGHT,
        ),
        "REF_ESP42": (7.8, 27.1, -0.858 * W, -0.551 * W, 0.0, 3.70),
        "REF_power": (
            29.5,
            66.5,
            -0.848 * W,
            -0.528 * W,
            0.0,
            LOW_COMPONENT_HEIGHT,
        ),
        "REF_driver": (94.3, 105.0, -0.79 * W, -0.57 * W, 0.0, LOW_COMPONENT_HEIGHT),
        "REF_two_white_ports": (71.0, 95.0, -0.16 * W, -0.006 * W, 0.0, 4.80),
        "REF_charging": (19.0, 27.3, -0.464 * W, -0.209 * W, 0.0, 3.25),
    }
    for n, b in zones.items():
        refs[n] = named(box(*b), n, "#444c52" if "GPIO" in n else "#818b7e")
    lead = xy(
        [(31.5, -JST_D0), (38.5, -JST_D0), (47.2, -6.5), (40.2, -6.5)],
        0.3,
        JST_PLUG_HEIGHT - 0.3,
    )
    refs["REF_JST_lead_bend"] = named(lead, "REF_JST_lead_bend", "#9c7965")
    for k in KEYS:
        n = "REF_switch_" + k.name
        refs[n] = named(switch_ref(k), n, "#929b99")
    return refs


def card(edge):
    return box(SD_X - 5.5, SD_X + 5.5, edge - 15.0, edge, SD_Z - 0.5, SD_Z + 0.5)


def plug(start, body_length=12):
    z = USB_Z
    w = USB_PLUG_WIDTH / 2
    h = USB_PLUG_HEIGHT / 2
    body = box(start - body_length, start, -USB_D - w, -USB_D + w, z - h, z + h)
    metal = box(
        start,
        start + USB_METAL_LENGTH,
        -USB_D - 4.12,
        -USB_D + 4.12,
        z - 1.20,
        z + 1.20,
    )
    return body.fuse(metal)


def electrode(c, positive, projection=None):
    p = projection if projection is not None else c.working
    yc, btm, _, _ = contact_layout(c)
    plate = box(
        0, c.thickness, yc - c.height / 2, yc + c.height / 2, btm, btm + c.width
    )
    tab_z = CZ - c.crown_offset_z + c.tab_offset_z
    lug = box(
        0,
        c.thickness,
        yc - c.height / 2 - c.tab_drop,
        yc - c.height / 2 + 0.1,
        tab_z - c.tab_width / 2,
        tab_z + c.tab_width / 2,
    )
    ears = [
        box(-EAR_PROJECTION, 0.06, yc - EAR_SPAN / 2, yc + EAR_SPAN / 2, zz, zz + 0.85)
        for zz in (btm + 0.12, btm + c.width - 0.97)
    ]
    # Rounded end + conical exclusion volume of the spring. It bounds the metal in use.
    r = c.nose_radius
    rise = min(0.65 * r, p * 0.48)
    centre = bd.Pos(-p + r, 0, CZ) * bd.Sphere(r)
    end = centre.intersect(
        box(-p - 0.1, -p + rise, -r - 0.1, r + 0.1, CZ - r - 0.1, CZ + r + 0.1)
    )[0]
    rad = math.sqrt(2 * r * rise - rise * rise)
    cone = bd.Solid.make_cone(
        rad,
        c.foot_radius,
        p - rise,
        bd.Plane(origin=(-p + rise, 0, CZ), z_dir=(1, 0, 0)),
    )
    return pole_place(fuse(plate, lug, cone, end, *ears), positive)


def cell_pose(angle=0, negative_projection=None, lift=0):
    # Negative plane is tangent to the rounded spring tip during tilt and compression.
    p = NEGATIVE.working if negative_projection is None else negative_projection
    t = math.radians(angle)
    radius = NEGATIVE.nose_radius
    point = (NX + p - radius * (1 - math.cos(t)), CY, CZ + lift + radius * math.sin(t))
    return bd.Solid.make_cylinder(
        R, CELL_LENGTH, bd.Plane(origin=point, z_dir=(math.cos(t), 0, math.sin(t)))
    )


def wire_stub(c, positive):
    yc = contact_layout(c)[3]
    z = CZ - c.crown_offset_z + c.tab_offset_z
    radius = 1.65
    elbow = CONTACT_FEED_U - radius
    start = (c.thickness, yc, z)
    corner = (elbow, yc, z)
    end = (CONTACT_FEED_U, yc, z - radius)
    mid = (elbow + radius / math.sqrt(2), yc, z - radius + radius / math.sqrt(2))
    path = bd.Wire(
        [
            bd.Edge.make_line(start, corner),
            bd.Edge.make_three_point_arc(corner, mid, end),
            bd.Edge.make_line(end, (CONTACT_FEED_U, yc, WIRE_LANE_BASE + 0.79)),
        ]
    )
    face = bd.Plane(origin=start, z_dir=(1, 0, 0)) * bd.Circle(WIRE_DIAMETER / 2)
    return pole_place(bd.sweep(face, path=path), positive)


def ribbon():
    # Two accessible ribbon ends, no opening through the divider beneath the cell.
    def sling(r):
        return (
            [(CY - r, LID_Z - 0.62)]
            + [
                (
                    CY - r * math.cos(t * math.pi / 48),
                    CZ - r * math.sin(t * math.pi / 48),
                )
                for t in range(49)
            ]
            + [(CY + r, LID_Z - 0.62)]
        )

    inner = sling(R + 0.16)
    outer = sling(R + 0.16 + RIBBON_THICKNESS)
    return yz(inner + outer[::-1], WELL_CENTER_X - RIBBON_WIDTH / 2, RIBBON_WIDTH)


def screw(x, y, seat, length, major, pilot, engagement, head, head_h):
    # Non-threaded reference: root in plastic and nominal shank in the free bore.
    end = seat - length
    a = cz(x, y, end, end + engagement, pilot - 0.05)
    b = cz(x, y, end + engagement, seat, major)
    h = cz(x, y, seat, seat + head_h, head)
    slot = box(
        x - 0.36,
        x + 0.36,
        y - head / 3,
        y + head / 3,
        seat + head_h - 0.46,
        seat + head_h + 0.1,
    )
    return fuse(a, b, h).cut(slot, slot.rotate(bd.Axis((x, y, seat), (0, 0, 1)), 90))


def hardware_refs():
    h = {}
    s = MOUNT_TOP - HEAD_RECESS
    for i, (right, y) in enumerate(keeper_positions(), 1):
        n = f"M3x{CASE_SCREW_LENGTH:g}_{i}"
        h[n] = screw(
            screw_x(right),
            y,
            s,
            CASE_SCREW_LENGTH,
            3.0,
            CASE_PILOT,
            PCB_AXIAL_FLOAT - (s - CASE_SCREW_LENGTH),
            CASE_HEAD_DIAMETER,
            CASE_HEAD_HEIGHT,
        )
    for i, (x, y) in enumerate(comb_screws(), 1):
        n = f"ST2x{CONTACT_SCREW_LENGTH:g}_guide_{i}"
        h[n] = screw(
            x,
            y,
            MOUNT_TOP + PCB_LIFT,
            CONTACT_SCREW_LENGTH,
            2.0,
            CONTACT_PILOT,
            CONTACT_SCREW_LENGTH - DECK_THICKNESS - PCB_LIFT - 0.07,
            3.75,
            1.50,
        )
    for c, pos, label in ((POSITIVE, True, "plus"), (NEGATIVE, False, "minus")):
        _, _, top, _ = contact_layout(c)
        for i, y in enumerate(terminal_screw_ys(c), 1):
            n = f"ST2x{CONTACT_SCREW_LENGTH:g}_{label}_{i}"
            h[n] = pole_place(
                screw(
                    CONTACT_SCREW_U,
                    y,
                    top + 1.8,
                    CONTACT_SCREW_LENGTH,
                    2.0,
                    CONTACT_PILOT,
                    CONTACT_SCREW_LENGTH - 1.8,
                    3.75,
                    1.50,
                ),
                pos,
            )
    for i, (x, y) in enumerate(well_screws(), 1):
        h[f"ST2x{CONTACT_SCREW_LENGTH:g}_well_{i}"] = screw(
            x,
            y,
            WELL_SCREW_SEAT,
            CONTACT_SCREW_LENGTH,
            2.0,
            CONTACT_PILOT,
            CARTRIDGE_TOP - (WELL_SCREW_SEAT - CONTACT_SCREW_LENGTH),
            3.75,
            1.50,
        )
    return {n: named(s, n, "#7b898b") for n, s in h.items()}


def build_sets():
    moving = {
        "REF_18650": named(cell_pose(), "REF_18650", "#81b499"),
        "REF_plus": named(electrode(POSITIVE, True), "REF_plus", "#c99258"),
        "REF_minus": named(electrode(NEGATIVE, False), "REF_minus", "#c99258"),
        "REF_card": named(card(SD_SEATED), "REF_card", "#535955"),
    }
    for c, pos, key, color in (
        (POSITIVE, True, "REF_wire_plus", "#b96553"),
        (NEGATIVE, False, "REF_wire_minus", "#40484b"),
    ):
        moving[key] = named(wire_stub(c, pos), key, color)
    moving["REF_ribbon"] = named(ribbon(), "REF_ribbon", "#d8a678")
    return printed_parts(), electronic_refs(), moving, hardware_refs()


def assembly(groups):
    names = (
        "Printed_parts",
        "REF_board_and_display",
        "REF_cell_contacts_card",
        "Screws",
    )
    children = [
        bd.Compound(label=n, children=list(items.values()))
        for n, items in zip(names, groups)
    ]
    return bd.Compound(label="LILYGO_47_S3_V24_BASIC_P10", children=children)


def orientation(name, s):
    # Most pieces have a broad planar foundation in assembly +Z.
    # For the buttons the top of the spring lies flat; local support under the pad.
    if name in {k.name for k in KEYS} or name in {
        "02_back",
        "04_guide",
        "coupon_bridge",
    }:
        s = s.rotate(bd.Axis.X, 180)
    bb = s.bounding_box()
    return shifted(s, -bb.min.X, -bb.min.Y, -bb.min.Z)


def box_overlap(a, b):
    p, q = a.bounding_box(), b.bounding_box()
    return all(
        min(a1, b1) - max(a0, b0) > 1e-6
        for a0, a1, b0, b1 in zip(p.min, p.max, q.min, q.max)
    )


def shared_volume(a, b):
    if not box_overlap(a, b):
        return 0.0
    common = a & b
    return common.volume if common else 0.0


def validate_parameters():
    assert (
        min(
            BUTTON_REST_GAP,
            BUTTON_GUIDE_CLEARANCE,
            LID_HEIGHT_CLEARANCE,
            LID_SIDE_CLEARANCE,
        )
        > 0
    )
    assert RIBBON_THICKNESS + 0.30 < CELL_BOTTOM_CLEARANCE + 0.48
    assert ACTIVE_X >= GLASS_X and ACTIVE_X + ACTIVE_LENGTH <= GLASS_X + GLASS_LENGTH
    assert ACTIVE_D >= GLASS_D and ACTIVE_D + ACTIVE_WIDTH <= GLASS_D + GLASS_WIDTH
    assert (
        GLASS_X >= LAND_DEPTH + LAND_CLEARANCE
        and L - (GLASS_X + GLASS_LENGTH) >= LAND_DEPTH + LAND_CLEARANCE
    ), (
        "No confirmed exposed FR4 at both short ends. Change the mounting geometry before export."
    )
    assert GLASS_FRONT > POCKET_Z and GLASS_BACK < -PCB_THICKNESS
    assert all(
        k.click <= k.work
        and k.work + PCB_SIDE_PLAY <= k.limit
        and BUTTON_REST_GAP > PCB_SIDE_PLAY
        for k in KEYS
    )
    assert all(a.x < b.x for a, b in pairwise(KEYS))
    assert SD_PRESSED < SD_SEATED < SD_EJECTED
    assert all(
        c.minimum <= c.working <= c.free
        and c.tab_width / 2 + abs(c.tab_offset_z) < c.width / 2
        for c in (POSITIVE, NEGATIVE)
    )
    assert NEGATIVE.working - INSERT_EXTRA_COMPRESSION >= NEGATIVE.minimum
    for c in (POSITIVE, NEGATIVE):
        assert 0 < CONTACT_BACK_PLAY < min(CONTACT_SLOT_CLEARANCE, 0.10)
        assert EAR_PROJECTION + CONTACT_SLOT_CLEARANCE < 2.0
        assert 0 < CONTACT_WINDOW_WIDTH / 2 < c.height / 2 - 2.5
        assert SEAT_DEPTH - CONTACT_WINDOW_DEPTH >= 2.0
        assert (
            CONTACT_SCREW_U
            - CONTACT_PILOT / 2
            - (
                c.thickness
                + 2 * CONTACT_SLOT_CLEARANCE
                - CONTACT_GUIDE_FRONT
                + CONTACT_MOUTH_FLARE
            )
            >= 0.80
        )
        assert c.foot_radius + abs(c.crown_offset_y) < c.height / 2 - 1.10
    assert MOUNT_TOP - HEAD_RECESS - CASE_SCREW_LENGTH >= FRONT_Z + 0.78
    assert PCB_AXIAL_FLOAT - (MOUNT_TOP - HEAD_RECESS - CASE_SCREW_LENGTH) >= 3.0
    assert BX0 > XL + 4 and BX1 < XR - WALL - 0.15 and YB < CY - OUT_B < CY + OUT_B < YT
    assert 0 < ZONE_X0 < ZONE_X1 < L and 0 < ZONE_D0 < ZONE_D1 < W
    assert CELL_LENGTH <= ZONE_X1 - ZONE_X0 and CELL_DIAMETER <= ZONE_D1 - ZONE_D0
    assert WELL_END_MARGIN - WELL_END_WALL - SEAT_DEPTH >= 0.25
    assert CELL_BOTTOM_CLEARANCE - OUTSIDE_STEP >= 0.30
    assert JST_PLUG_HEIGHT + JST_AIR_GAP > FLOOR_BOTTOM
    assert TOP - REAR_SKIN - HEADER_HEIGHT > 1.0
    assert LID_Z + LID_THICKNESS == TOP
    assert all(
        k.z + KEY_HALF_H + 0.24 + LEAF_H + BUTTON_GUIDE_CLEARANCE < DECK - 0.8
        for k in KEYS
    ), "Insufficient roof thickness above the key springs"
    assert 0 <= USB_BEZEL_INSET < ACTIVE_LENGTH
    assert min(GLASS_AIR_GAP, WINDOW_END_CLEARANCE) > PCB_SIDE_PLAY


def verify(groups):
    printed, electronics, service, hardware = groups
    log = []
    failed = []
    count = 0

    def test(name, a, b):
        nonlocal count
        count += 1
        v = shared_volume(a, b)
        if v > 1e-5:
            failed.append(f"{name}: {v:.5f} mm3")

    def against(name, s, items):
        for n, o in items.items():
            test(name + " / " + n, s, o)

    # Positive control detects an overlap even when neither body has an interior vertex in the other.
    assert abs(shared_volume(box(0, 2, 0, 2, 0, 2), box(1, 3, 0, 2, 0, 2)) - 4) < 1e-6
    validate_parameters()
    allparts = printed | electronics | service | hardware
    for n, s in allparts.items():
        if len(s.solids()) != 1 or not s.is_valid:
            failed.append(f"{n}: invalid solid")
    for (n, s), (m, v) in combinations(allparts.items(), 2):
        test(n + " / " + m, s, v)
    log.append(
        f"Assembly: {len(printed)} printed parts, {len(allparts)} solids including references."
    )
    well = printed["05_battery_well"]
    shell = printed["02_back"]
    assert (
        abs(printed["03_lid"].bounding_box().max.Z - shell.bounding_box().max.Z)
        < 1e-6
    )
    log.append(
        f"Lid flush with the back; depth to the top face of the divider {TOP - FLOOR:.2f} mm. "
        f"Floor {FLOOR_BOTTOM:.2f} mm above the PCB, lowest part in the zone {ZONE_X1 - ZONE_X0:.2f} x {ZONE_D1 - ZONE_D0:.2f} mm."
    )
    for right, y in keeper_positions():
        head = cz(screw_x(right), y, MOUNT_TOP-HEAD_RECESS+.01, TOP+1, CASE_HEAD_DIAMETER+.10)
        against("M3 head clearance",head,printed)
    log.append(f"M3 x 12: pilot {CASE_PILOT:.2f} mm, clearance {CASE_CLEAR:.2f} mm, "
               f"access {CASE_ACCESS:.2f} mm, engagement {PCB_AXIAL_FLOAT-(MOUNT_TOP-HEAD_RECESS-CASE_SCREW_LENGTH):.2f} mm.")
    # Compare actual B-rep faces, the cell and the port with the input PDF datums.
    cb = service["REF_18650"].bounding_box()
    assert abs(cb.center().X - WELL_CENTER_X) < 1e-6 and abs(cb.center().Y - CY) < 1e-6
    assert abs(cb.min.X - CELL_X0) < 1e-6 and abs(cb.max.X - CELL_X1) < 1e-6
    assert cb.min.X >= ZONE_X0 and cb.max.X <= ZONE_X1
    assert cb.min.Y >= -ZONE_D1 and cb.max.Y <= -ZONE_D0
    metal_depth = electronics["REF_USB"].bounding_box()
    assert abs(metal_depth.center().Y + USB_D) < 1e-6
    assert abs(metal_depth.size.Y - USB_SOCKET_WIDTH) < 1e-6
    assert abs(usb_relief().bounding_box().center().Y + USB_D) < 1e-6
    for k in KEYS:
        assert (
            abs(electronics["REF_switch_" + k.name].bounding_box().center().X - k.x)
            < 1e-6
        )
    layer = well & box(XL, XR, YB, YT, FLOOR_BOTTOM + 0.04, FLOOR_BOTTOM + 0.14)
    bb = layer.bounding_box()
    assert (
        max(
            abs(a - b)
            for a, b in zip(
                (bb.min.X, bb.max.X, bb.min.Y, bb.max.Y),
                (ZONE_X0, ZONE_X1, -ZONE_D1, -ZONE_D0),
            )
        )
        < 1e-6
    )
    assert abs(layer.volume / 0.10 - (ZONE_X1 - ZONE_X0) * (ZONE_D1 - ZONE_D0)) < 1e-4
    log.append(
        f"Actual cell projection x {cb.min.X:.2f}..{cb.max.X:.2f}, d {-cb.max.Y:.2f}..{-cb.min.Y:.2f}."
        f" Centre {cb.center().X:.2f} / {-cb.center().Y:.2f}; between the rear faces of the plates {PLATE_GAP + POSITIVE.thickness + NEGATIVE.thickness:.2f} mm."
        f" Measured free length {MEASURED_STRIP_LENGTH:.2f} mm."
    )
    # Full z sweeps of conservative solid envelopes. During installation the
    # rear cover, board keepers and key guide have not yet been fitted.
    frame = printed["01_frame"]
    for length in sorted({PCB_LENGTH, PCB_MEASURED_LENGTH}):
        board = pcb_outline(length)
        for dx in (-PCB_END_PLAY / 2, FIT_LENGTH - length + PCB_END_PLAY / 2):
            against("PCB at the end stop", shifted(board, x=dx), printed | hardware)
            test("vertical PCB insertion", frame,
                 box(dx, dx+length, -W, 0, -PCB_THICKNESS, DECK+2))
    bbs = {name: part.bounding_box() for name,part in electronics.items() if name != "REF_PCB"}
    for i, dims in enumerate(FLEX_ENVELOPES):
        bbs[f"flex_{i}"] = box(*dims).bounding_box()
    for name, bb in bbs.items():
        sweep = box(bb.min.X, bb.max.X, bb.min.Y, bb.max.Y, bb.min.Z, max(DECK+2, bb.max.Z+.1))
        test("vertical insertion / " + name, frame, sweep)
    log.append("Continuous vertical entry into the empty frame: PCB at both lengths against both stops, "
               "both flex cables, glass, USB-C, microSD, switches and PCB seating.")
    log.append(
        f"PCB DXF {PCB_LENGTH:.2f} x {PCB_WIDTH:.2f} and measured length {PCB_MEASURED_LENGTH:.2f} mm against both stops."
    )
    for tag, bounds in (
        ("PDF zone", (ZONE_X0, ZONE_X1, -ZONE_D1, -ZONE_D0)),
        (
            "plugged white connector",
            (max(BX0 + 0.5, JST_X0 + 0.3), JST_X1 - 0.3, -JST_D1 + 0.3, -JST_D0 - 0.3),
        ),
    ):
        column = box(*bounds, -PCB_THICKNESS - 0.1, TOP + 0.1)
        occupants = [e & column for e in electronics.values() if box_overlap(e, column)]
        z1 = max(p.bounding_box().max.Z for p in occupants if p and p.volume > 1e-6)
        z2 = (well & column).bounding_box().min.Z
        assert z2 - z1 >= min(WELL_BOTTOM_GAP, JST_AIR_GAP) - 1e-5
        log.append(
            f"{tag}: height section z1={z1:.2f}, z2={z2:.2f}, g={z2 - z1:.2f} mm for the modelled seating."
        )
    for n in (
        "REF_GPIO_clearance",
        "REF_JST_with_plug",
        "REF_JST_lead_bend",
        "REF_power",
        "REF_driver",
    ):
        d = well.distance(electronics[n])
        if d < 0.70:
            failed.append(f"Clearance below 0.70 mm: {n} / liner: {d:.4f}")
        log.append(
            f"{n} / well: smallest 3D distance {d:.3f} mm for the given envelope."
        )
    log.append(
        f"GPIO: from top to inner face of rear wall {TOP - REAR_SKIN - HEADER_HEIGHT:.2f} mm."
    )
    # Two insulated wires fit side by side along the common underside trunk.
    for offset in (-0.86, 0.86):
        xa, xb = BX0 - 0.1, PX + CONTACT_FEED_U
        ya, yb = wire_lane_y(xa) + offset, wire_lane_y(xb) + offset
        axis = bd.Vector(xb - xa, yb - ya, 0)
        route = bd.Solid.make_cylinder(
            WIRE_DIAMETER / 2,
            axis.length,
            bd.Plane(origin=(xa, ya, WIRE_LANE_BASE + 0.79), z_dir=axis),
        )
        against("insulated wire channel", route, printed | electronics | hardware)
    # Check each individual bore from below the tray up to the solder side pocket.
    for c, pos in ((POSITIVE, True), (NEGATIVE, False)):
        x = PX + CONTACT_FEED_U if pos else NX - CONTACT_FEED_U
        y = wire_lane_y(x)
        assert y > CY
        bore = cz(x, y, FLOOR_BOTTOM - 0.2, CZ - c.crown_offset_z + c.tab_offset_z + 0.9,
                  WIRE_DIAMETER + 1.18)
        test("wire bore on the button side", bore, well)
        log.append(f"Wire {'+' if pos else '-'}: x={x:.2f} mm, d={-y:.2f} mm; "
                   f"bore {WIRE_DIAMETER+1.20:.2f} mm on the button side.")
    # Slide the free metal contacts vertically into their actual seats with the liner off the skin.
    for c, plus in ((POSITIVE, True), (NEGATIVE, False)):
        metal = electrode(c, plus, c.free)
        wire = wire_stub(c, plus)
        for lift in np.linspace(0.0, CARTRIDGE_TOP - FLOOR, 11):
            test("plate insertion with ears", shifted(metal, z=float(lift)), well)
            test("terminal insertion", shifted(wire, z=float(lift)), well)
    log.append(
        "Two 1.4 mm routes in the channel; 11 positions of each plate inserted into the separate well."
    )
    for i, b in enumerate(FLEX_ENVELOPES):
        against("FPC space " + str(i + 1), box(*b), printed | hardware)
    for k in KEYS:
        others = {n: s for n, s in printed.items() if n != k.name}
        for j in range(1, 11):
            push = button_travel(k) * j / 10
            moving = button(k, push)
            against(k.name + " motion", moving, others)
            test(k.name + " switch", moving, switch_ref(k, push))
        # Actual OCC distances at rest and at the printed stop, with nominal PCB against its datum.
        actual = printed[k.name].distance(switch_ref(k))
        stop = button(k, button_travel(k))
        assert (
            abs(actual - BUTTON_REST_GAP) < 1e-5
            and stop.distance(printed["01_frame"]) < 1e-5
        )
        assert stop.distance(switch_ref(k, button_travel(k))) < 1e-5
        log.append(
            f"{k.name}: gap {actual:.3f}, stop {button_travel(k):.3f}, switch travel {k.work:.3f} mm."
        )
    for a, b in combinations(KEYS, 2):
        test(
            "two pressed " + a.name + " " + b.name,
            button(a, button_travel(a)),
            button(b, button_travel(b)),
        )
    pressed = {k.name: button(k, button_travel(k)) for k in KEYS[:2]}
    simultaneous = {n: pressed.get(n, v) for n, v in printed.items()}
    pads = []
    for k, offset in zip(KEYS[:2], (-1.15, 0.75)):
        x = k.x + offset
        pad = box(
            x - 4.2,
            x + 4.2,
            YT + k.proud - button_travel(k),
            YT + 8,
            k.z - 1.35,
            k.z + 2.00,
        )
        against("double key " + k.name, pad, simultaneous)
        pads.append(pad)
    test("double key: two gauges", *pads)
    left = ACTIVE_X - P3_WINDOW_MARGIN + USB_BEZEL_INSET
    right = ACTIVE_X + ACTIVE_LENGTH + P3_WINDOW_MARGIN
    half_y = ACTIVE_WIDTH/2 + P3_WINDOW_MARGIN - LONG_EDGE_INSET
    mid_y = -ACTIVE_D - ACTIVE_WIDTH/2
    throat = bd.Pos((left+right)/2, mid_y, FRONT_Z-.2) * bd.RectangleRounded(
        right-left-.02, 2*half_y-.02, .61)
    against("whole nominal opening outline up to the glass", bd.extrude(throat, amount=GLASS_FRONT-FRONT_Z+.2), printed)
    log.append(f"Window {right-left:.2f} x {2*half_y:.2f} mm, upper and lower mask "
               f"+{LONG_EDGE_INSET:.2f} mm inset. PCB seating +{PCB_LIFT:.2f} mm from the front face.")
    actual_glass = electronics["REF_glass"].distance(printed["01_frame"])
    assert actual_glass > LAND_CLEARANCE + PCB_SIDE_PLAY
    assert abs(GLASS_FRONT - POCKET_Z - GLASS_AIR_GAP) < 1e-6
    log.append(
        f"RST+BOOT together: two separate gauges 8.4 mm wide. Smallest glass/frame distance {actual_glass:.3f} mm."
    )
    # Entire translating lid is bounded by this exact extruded cross-section, incl. its released tooth.
    fixed = {n: s for n, s in allparts.items() if n != "03_lid"}
    b0 = B + 1.45
    b1 = b0 - 1.70
    sweep = yz(
        [
            (CY - b0, LID_Z),
            (CY + b0 + 0.10, LID_Z),
            (CY + b1 + 0.10, TOP),
            (CY - b1, TOP),
        ],
        BX0 - 110,
        STOP - (BX0 - 110),
    )
    unlocked = lid(LATCH_DEFLECTION)
    assert (unlocked - sweep).volume < 1e-5
    against("whole guided lid path", sweep, fixed)
    for shift in (0.0, SERVICE_SHIFT):
        for j in range(9):
            s = shifted(lid(LATCH_DEFLECTION * j / 8), x=-shift)
            against("unlock / latch", s, fixed)
            ty = CY + B + 1.30 - LATCH_DEFLECTION * j / 8
            finger_tab = box(
                TOOTH_MID - shift - 2.25,
                TOOTH_MID - shift + 2.25,
                ty,
                ty + 5.8,
                TOP - 1.30,
                TOP + 8,
            )
            against("latch access from the rear", finger_tab, fixed)
            test("fingertip end at the tongue latch", finger_tab, s)

    # Fault controls: a locked tooth must intercept the wall, a depressed one must clear it.
    assert shared_volume(shifted(lid(), x=-5.0), printed["02_back"]) > 0.1
    assert shared_volume(shifted(unlocked, x=-5.0), printed["02_back"]) < 1e-5
    assert shared_volume(shifted(lid(), x=0.5), printed["02_back"]) > 0.1
    log.append(
        f"Lid: continuous straight path in the unlocked position, 9 latch positions at each end; service shift {SERVICE_SHIFT:.2f} mm."
    )
    # Vary the spring projection with the cell. The large non-contacting regions stay rigid.
    stay = {
        n: s
        for n, s in allparts.items()
        if n not in ("03_lid", "REF_18650", "REF_minus")
    }
    stay["lid_open"] = shifted(printed["03_lid"], x=-SERVICE_SHIFT)
    pmin = NEGATIVE.working - INSERT_EXTRA_COMPRESSION
    path = [(INSERT_ANGLE, NEGATIVE.free, 35 * (1 - i / 14)) for i in range(15)]
    path += [
        (INSERT_ANGLE, NEGATIVE.free + (pmin - NEGATIVE.free) * i / 12, 0)
        for i in range(1, 13)
    ]
    path += [(INSERT_ANGLE * (1 - i / 32), pmin, 0) for i in range(1, 33)]
    path += [(0, pmin + (NEGATIVE.working - pmin) * i / 10, 0) for i in range(1, 11)]
    for i, (angle, p, lift) in enumerate(path):
        cell = cell_pose(angle, p, lift)
        against(f"insertion {i}", cell, stay)
        test(f"spring pole {i}", cell, electrode(NEGATIVE, False, p))
    log.append(
        f"Cell: {len(path)} positions, tilt {INSERT_ANGLE:g} deg, spring projection {NEGATIVE.free:.2f} -> {pmin:.2f} -> {NEGATIVE.working:.2f} mm."
    )
    # Full straight insertion envelopes for the plug, card and fingertips.
    cable_stop = -USB_PROJECTION - 0.12
    cable = plug(cable_stop, 40)
    metal = box(
        XL - 35,
        cable_stop + USB_METAL_LENGTH,
        -USB_D - 4.12,
        -USB_D + 4.12,
        USB_Z - 1.2,
        USB_Z + 1.2,
    )
    cable_envelope = fuse(cable, metal)
    against("USB sweep", cable_envelope, allparts)
    against(
        "USB lower cable position on the DXF axis",
        shifted(cable_envelope, z=USB_LOW_Z - USB_Z),
        printed | hardware,
    )
    sd_sweep = box(
        SD_X - 5.5, SD_X + 5.5, SD_PRESSED - 15.0, YT + 26.0, SD_Z - 0.5, SD_Z + 0.5
    )
    sd_stationary = {n: s for n, s in allparts.items() if n != "REF_card"}

    def check_sd(name, gauge):
        against(name, gauge, sd_stationary)
        # The footprint origin and card centre need not coincide. Reserve the printed
        # corridor all the way between the two possible x values for each access gauge.
        b = gauge.bounding_box()
        dx = SD_DXF_REFERENCE_X - SD_X
        corridor = box(
            b.min.X + min(0, dx),
            b.max.X + max(0, dx),
            b.min.Y,
            b.max.Y,
            b.min.Z,
            b.max.Z,
        )
        against(name + " / opening reserve to the DXF point", corridor, printed | hardware)

    check_sd("microSD sweep", sd_sweep)
    finger = box(SD_X - 5.0, SD_X + 5.0, SD_PRESSED, YT + 10, SD_Z - 0.25, SD_Z + 4.0)
    check_sd("microSD push-in", finger)
    for low, high in ((SD_Z + 0.5, SD_Z + 3.4), (SD_Z - 3.1, SD_Z - 0.5)):
        pinch = box(SD_X - 4.6, SD_X + 4.6, SD_EJECTED - 1.3, YT + 10, low, high)
        check_sd("microSD grip", pinch)
    log.append(
        f"USB: metal and plastic path; SD: whole card path, 10 mm push-in and two 9.2 mm grip gauges. Opening for the card centre from x={min(SD_X, SD_DXF_REFERENCE_X):.2f} to {max(SD_X, SD_DXF_REFERENCE_X):.2f}."
    )
    # Coupon: production parts in the miniature base, including both metal plates.
    coupon_base, coupon_cover = coupon()
    rst = KEYS[0]
    test("coupon / bridge", coupon_base, coupon_cover)
    test("coupon / key", coupon_base, printed[rst.name])
    test("bridge / key", coupon_cover, printed[rst.name])
    coupon_electrodes = []
    for c, pos, xx in ((POSITIVE, True, rst.x + 8.2), (NEGATIVE, False, rst.x - 8.2)):
        offset = (xx - (PX if pos else NX), -16.0 - CY, FRONT_Z + 2.2 - FLOOR)
        e = shifted(electrode(c, pos, c.free), *offset)
        cover = shifted(cap(c, pos), *offset)
        test("coupon / metal", coupon_base, e)
        test("coupon / pressing", coupon_base, cover)
        test("clip / metal", cover, e)
        yc, btm, top, _ = contact_layout(c)
        upper = TOP + c.width
        gauges = [
            (
                "whole base",
                box(0, c.thickness, yc - c.height / 2, yc + c.height / 2, btm, upper),
            ),
            (
                "lower pressed ear",
                box(
                    -EAR_PROJECTION,
                    0,
                    yc - EAR_SPAN / 2,
                    yc + EAR_SPAN / 2,
                    btm + 0.12,
                    upper,
                ),
            ),
            (
                "upper pressed ear",
                box(
                    -EAR_PROJECTION,
                    0,
                    yc - EAR_SPAN / 2,
                    yc + EAR_SPAN / 2,
                    btm + c.width - 0.97,
                    upper,
                ),
            ),
            (
                "side tongue",
                box(
                    0,
                    c.thickness,
                    yc - c.height / 2 - c.tab_drop,
                    yc - c.height / 2,
                    CZ - c.crown_offset_z + c.tab_offset_z - c.tab_width / 2,
                    upper,
                ),
            ),
            (
                "U opening through the clip",
                box(
                    0.04,
                    CONTACT_WINDOW_DEPTH - 0.04,
                    yc - CONTACT_WINDOW_WIDTH / 2 + 0.04,
                    yc + CONTACT_WINDOW_WIDTH / 2 - 0.04,
                    btm + 1.10,
                    upper,
                ),
            ),
        ]
        for label, local in gauges:
            gauge = pole_place(local, pos)
            test("continuous pass / well / " + label, well, gauge)
            test(
                "continuous pass / coupon / " + label,
                coupon_base,
                shifted(gauge, *offset),
            )
            if label == "U opening through the clip":
                test("opening on the assembled clip", cover, shifted(gauge, *offset))
        # Positive controls for both edge retainers and the spring-load reaction.
        # The cap physically intercepts each top corner as the installed plate is lifted.
        for side in (-1, 1):
            y = yc + side * (c.height / 2 - 0.75)
            corner = pole_place(
                box(0, c.thickness, y - 0.45, y + 0.45, top + 0.02, top + 0.36), pos
            )
            assert shared_volume(cover, shifted(corner, *offset)) > 0.06
        rear_shift = (CONTACT_BACK_PLAY + 0.12) * (1 if pos else -1)
        assert shared_volume(well, shifted(electrode(c, pos), x=rear_shift)) > 0.5
        coupon_electrodes.append(e)
    test("two unpressed coupon contacts", *coupon_electrodes)
    log.append(
        "Coupon: two identical seats as in the large part, unpressed contacts, clips, guide and RST."
    )
    log.append(
        f"Both poles in the finished well and the coupon: continuous vertical path of the whole base, "
        f"both ears and tongues. U opening {CONTACT_WINDOW_WIDTH:.2f} mm continues through the clip. "
        f"Side guide grooves {POSITIVE.thickness + 2 * CONTACT_SLOT_CLEARANCE:.2f} / "
        f"{NEGATIVE.thickness + 2 * CONTACT_SLOT_CLEARANCE:.2f} mm. Verified: both corners retained, no supports."
    )
    log.append(
        f"Volume checks including pairs with separate envelopes: {count}. Threshold 0.00001 mm3."
    )
    if failed:
        raise ValueError("Interferences:\n" + "\n".join(failed[:70]))
    return log


def export_files(out, groups):
    stl = out / "STL"
    testdir = out / "test-print"
    stl.mkdir(parents=True, exist_ok=True)
    testdir.mkdir(exist_ok=True)
    if not bd.export_step(
        assembly(groups), out / "LILYGO-Screen-4.7-S3-V2.4-Basic-P10.step"
    ):
        raise OSError("Could not export the STEP assembly")

    def mesh(s, path, key):
        oriented = orientation(key, s)
        assert s.is_valid and len(s.solids()) == 1, key
        if not bd.export_stl(oriented, path, tolerance=0.025, angular_tolerance=0.10):
            raise OSError(f"Could not export {path}")
        # Rotating a part onto the bed leaves signed round-off near the coordinate planes.
        # Give shared STL vertices the exact same float on either side of a CAD face.
        data = bytearray(path.read_bytes())
        facet = np.dtype(
            [("normal", "<f4", 3), ("points", "<f4", (3, 3)), ("attribute", "<u2")]
        )
        points = np.frombuffer(data, dtype=facet, offset=84)["points"]
        points[np.abs(points) < 1e-9] = 0
        path.write_bytes(data)

    for key, s in groups[0].items():
        mesh(s, stl / (key + ".stl"), key)
    base, cover = coupon()
    mesh(base, testdir / "coupon.stl", "coupon")
    mesh(cover, testdir / "coupon_bridge.stl", "coupon_bridge")
    # Exactly the production mating parts, grouped here to print the whole fit test at once.
    for key in ("RST", "clip_plus", "clip_minus"):
        (testdir / (key + ".stl")).write_bytes((stl / (key + ".stl")).read_bytes())


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--out", type=Path, default=Path(__file__).resolve().parent / "export"
    )
    ap.add_argument(
        "--check", action="store_true", help="OCC interference and motion checks"
    )
    ap.add_argument(
        "--views", action="store_true", help="render PNGs using Pillow and numpy"
    )
    args = ap.parse_args()
    validate_parameters()
    groups = build_sets()
    messages = verify(groups) if args.check else []
    export_files(args.out, groups)
    bb = bd.Compound(children=list(groups[0].values())).bounding_box()
    print(PROFILE, " | ", " x ".join(f"{v:.3f}" for v in bb.size), "mm")
    if args.check:
        (args.out / "checks.txt").write_text(
            PROFILE + "\n" + "\n".join(messages) + "\n", encoding="utf-8"
        )
        print(*messages, sep="\n")
    if args.views:
        from views import render_views

        render_views(args.out, groups)


if __name__ == "__main__":
    main()
