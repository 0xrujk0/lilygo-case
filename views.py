"""Orthographic shaded views of the build123d solids; section views use real B-rep slices."""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import case as k

PAPER = (247, 248, 244)
INK = (25, 46, 51)
TEAL = (37, 91, 86)


def font(size, bold=False):
    filename = "Arial Bold.ttf" if bold else "Arial.ttf"
    for folder, file in (
        ("/System/Library/Fonts/Supplemental", filename),
        (
            "/usr/share/fonts/truetype/dejavu",
            "DejaVuSans" + ("-Bold" if bold else "") + ".ttf",
        ),
        ("C:/Windows/Fonts", "arialbd.ttf" if bold else "arial.ttf"),
    ):
        path = Path(folder) / file
        if path.exists():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default(size=size)


def normal(v):
    v = np.asarray(v, dtype=float)
    return v / np.linalg.norm(v)


def viewport(parts, cam, up, size, margin=32):
    direction = normal(cam)
    right = normal(np.cross(up, direction))
    up = np.cross(direction, right)
    basis = np.stack((right, -up, direction)).T
    meshes = []
    for shape in parts.values():
        vertices, tris = shape.tessellate(0.055, 0.14)
        if not tris:
            continue
        points = np.array([tuple(v) for v in vertices]) @ basis
        meshes.append(
            (points, np.asarray(tris), np.asarray(tuple(shape.color)[:3]) * 255)
        )
    allp = np.vstack([m[0] for m in meshes])
    lo = allp.min(axis=0)
    hi = allp.max(axis=0)
    w, h = size
    scale = min((w - 2 * margin) / (hi[0] - lo[0]), (h - 2 * margin) / (hi[1] - lo[1]))
    offset = np.array([w / 2, h / 2]) - scale * (hi[:2] + lo[:2]) / 2
    rgb = np.empty((h, w, 3), dtype=np.uint8)
    rgb[:] = PAPER
    depth = np.full((h, w), -1e8, dtype=np.float32)
    normals = np.zeros((h, w, 3), dtype=np.float32)
    ids = np.zeros((h, w), dtype=np.uint16)
    light = normal((-0.32, -0.50, 0.81))
    for idx, (pts, tris, color) in enumerate(meshes, 1):
        pix = pts[:, :2] * scale + offset
        for a, b, c in tris:
            face = np.cross(pts[b] - pts[a], pts[c] - pts[a])
            # Pixel coordinates use Y down, reversing the orientation.
            if face[2] >= -1e-9:
                continue
            n = -face / np.linalg.norm(face)
            tone = 0.72 + 0.34 * max(0, np.dot(n, light))
            col = np.minimum(255, np.round(color * tone + 3))
            P, Q, R = pix[[a, b, c]]
            ix0 = max(0, int(np.floor(min(P[0], Q[0], R[0]))))
            ix1 = min(w, int(np.ceil(max(P[0], Q[0], R[0]))) + 1)
            iy0 = max(0, int(np.floor(min(P[1], Q[1], R[1]))))
            iy1 = min(h, int(np.ceil(max(P[1], Q[1], R[1]))) + 1)
            if ix0 >= ix1 or iy0 >= iy1:
                continue
            y, x = np.ogrid[iy0:iy1, ix0:ix1]
            A = Q - P
            B = R - P
            det = A[0] * B[1] - A[1] * B[0]
            u = ((x + 0.5 - P[0]) * B[1] - (y + 0.5 - P[1]) * B[0]) / det
            v = (A[0] * (y + 0.5 - P[1]) - A[1] * (x + 0.5 - P[0])) / det
            z = pts[a, 2] + u * (pts[b, 2] - pts[a, 2]) + v * (pts[c, 2] - pts[a, 2])
            buf = depth[iy0:iy1, ix0:ix1]
            take = (u >= -1e-8) & (v >= -1e-8) & (u + v <= 1.00000001) & (z > buf)
            normals[iy0:iy1, ix0:ix1][take] = n
            buf[take] = z[take]
            rgb[iy0:iy1, ix0:ix1][take] = col
            ids[iy0:iy1, ix0:ix1][take] = idx
    edge = np.zeros((h, w), dtype=bool)
    edge[1:, :] |= (ids[1:, :] != ids[:-1, :]) | (
        abs(depth[1:, :] - depth[:-1, :]) > 1.7
    )
    edge[:, 1:] |= (ids[:, 1:] != ids[:, :-1]) | (
        abs(depth[:, 1:] - depth[:, :-1]) > 1.7
    )
    edge[1:, :] |= np.sum((normals[1:, :] - normals[:-1, :]) ** 2, axis=2) > 0.30
    edge[:, 1:] |= np.sum((normals[:, 1:] - normals[:, :-1]) ** 2, axis=2) > 0.30
    occlusion = np.zeros((h, w), dtype=np.float32)
    for dy, dx in ((3, 0), (0, 3), (-3, 0), (0, -3), (6, 5), (-6, -5)):
        neighbour = np.roll(depth, (dy, dx), axis=(0, 1))
        occlusion += (neighbour > depth + 1.4) & (ids != 0)
    rgb = np.uint8(np.round(rgb * (1 - 0.022 * occlusion[:, :, None])))
    edge &= ids != 0
    rgb[edge] = np.round(rgb[edge] * 0.72)
    return Image.fromarray(rgb)


def sheet(title, sub, picture, footer):
    w, h = picture.size
    im = Image.new("RGB", (w, h + 172), PAPER)
    im.paste(picture, (0, 101))
    d = ImageDraw.Draw(im)
    d.text((46, 20), title, font=font(36, True), fill=INK)
    d.text((47, 70), sub, font=font(19), fill=TEAL)
    d.line((46, h + 106, w - 46, h + 106), fill=(198, 210, 204), width=2)
    d.text((46, h + 129), footer, font=font(18), fill=INK)
    return im


def slice_parts(parts, cutter):
    out = {}
    for name, shape in parts.items():
        if k.box_overlap(shape, cutter):
            piece = shape & cutter
            if piece and piece.volume > 1e-6:
                piece.color = shape.color
                out[name] = piece
    return out


def render_views(out, groups):
    folder = out / "views"
    folder.mkdir(parents=True, exist_ok=True)
    printed, electronic, moving, hardware = groups
    parts = printed | electronic | moving | hardware
    view = viewport(parts, (-0.13, 0.32, -1), (0, -1, 0), (1440, 750), 29)
    sheet(
        "Front frame",
        "LILYGO Screen-4.7-S3 V2.4  /  Basic P10  /  mirrored window · wider rim at USB-C",
        view,
        f"Active area {k.ACTIVE_LENGTH:.2f} × {k.ACTIVE_WIDTH:.2f} mm   ·   Opening before the glass {k.ACTIVE_LENGTH+2*k.P3_WINDOW_MARGIN-k.USB_BEZEL_INSET:.2f} × {k.ACTIVE_WIDTH+2*(k.P3_WINDOW_MARGIN-k.LONG_EDGE_INSET):.2f} mm",
    ).save(folder / "01-front.png")
    openpart = k.shifted(printed["03_lid"], x=-k.SERVICE_SHIFT)
    openpart.color = printed["03_lid"].color
    view = viewport(
        parts | {"03_lid": openpart}, (-0.14, 0.37, 1.60), (0, 1, 0), (1536, 680), 34
    )
    sheet(
        "Open battery well",
        "Rear view  /  lid latched in the service position",
        view,
        f"Slide {k.SERVICE_SHIFT:.2f} mm   ·   The latch is reached through the recess from the rear. The ribbon lifts the cell.",
    ).save(folder / "02-rear.png")
    longitudinal = slice_parts(
        parts, k.box(k.XL - 1, k.XR + 1, k.CY, k.CY + 0.07, k.FRONT_Z - 1, k.TOP + 1)
    )
    rib_x = k.WELL_CENTER_X - k.CELL_LENGTH * 0.26
    transverse = slice_parts(
        parts, k.box(rib_x, rib_x + 0.07, k.YB - 1, k.YT + 1, k.FRONT_Z - 1, k.TOP + 1)
    )
    im = Image.new("RGB", (1480, 1080), PAPER)
    d = ImageDraw.Draw(im)
    d.text((50, 22), "Battery well sections", font=font(36, True), fill=INK)
    d.text(
        (51, 73),
        "Longitudinal section through the cell axis   ·   spring negative contact at USB on the left, fixed positive on the right",
        font=font(21),
        fill=TEAL,
    )
    im.paste(viewport(longitudinal, (0, -1, 0), (0, 0, 1), (1400, 414), 24), (40, 107))
    d.line((50, 530, 1430, 530), fill=(188, 207, 198), width=2)
    d.text((51, 552), "Cross section through the cell seat", font=font(23, True), fill=INK)
    im.paste(viewport(transverse, (-1, 0, 0), (0, 0, 1), (760, 395), 17), (38, 602))
    d.text(
        (846, 622), "From the rear face toward the display", font=font(24, True), fill=INK
    )
    d.text(
        (848, 681),
        f"Sliding lid  ·  {k.LID_THICKNESS:.2f} mm",
        font=font(22),
        fill=INK,
    )
    d.text(
        (848, 730),
        f"Cell  ·  Ø {k.CELL_DIAMETER:.2f} × {k.CELL_LENGTH:.2f} mm",
        font=font(22),
        fill=INK,
    )
    d.text(
        (848, 779),
        f"Fixed divider  ·  {k.WELL_FLOOR_THICKNESS:.2f} mm",
        font=font(22),
        fill=INK,
    )
    d.text(
        (848, 828),
        f"GPIO at original height  ·  {k.HEADER_HEIGHT:.0f} mm",
        font=font(22),
        fill=INK,
    )
    d.text(
        (848, 877),
        f"Gap above the glass  ·  {k.GLASS_AIR_GAP:.2f} mm",
        font=font(22),
        fill=INK,
    )
    d.text(
        (51, 1024),
        f"P10  /  The lid is flush with the back. Between the lowest well surface and the PCB there is {k.FLOOR_BOTTOM:.2f} mm.",
        font=font(20),
        fill=TEAL,
    )
    im.save(folder / "03-section.png")
    plan_view(folder, electronic)
    detail = Image.new("RGB", (1480, 1080), PAPER)
    d = ImageDraw.Draw(detail)
    d.text((46, 22), "Rear cover and contact seats", font=font(36, True), fill=INK)
    d.text((47, 76), "Closed lid flush with the cover", font=font(23), fill=TEAL)
    detail.paste(
        viewport(parts, (-0.48, 0.66, 0.82), (0, 1, 0), (1380, 398), 15), (45, 105)
    )
    d.line((46, 524, 1434, 524), fill=(190, 208, 199), width=2)
    d.text((47, 552), "With the cell removed and the lid slid out", font=font(23), fill=TEAL)
    empty = {
        n: s
        for n, s in parts.items()
        if n not in ("03_lid", "REF_18650", "REF_minus")
    }
    minus = k.electrode(k.NEGATIVE, False, k.NEGATIVE.free)
    minus.color = moving["REF_minus"].color
    empty["REF_minus"] = minus
    detail.paste(
        viewport(empty, (0.22, -0.24, 1.5), (0, 1, 0), (1380, 416), 16), (45, 600)
    )
    d.text(
        (47, 1020),
        "Separate clips hold the plates in their grooves. Their solder tabs point sideways.",
        font=font(20),
        fill=INK,
    )
    detail.save(folder / "05-rear-cover.png")
    contact_view(folder, printed)


def contact_view(folder, printed):
    """Local views of the finished liner, with an assembly view and a real XY section."""
    well = printed["05_battery_well"]
    im = Image.new("RGB", (1480, 1090), PAPER)
    d = ImageDraw.Draw(im)
    d.text((42, 22), "Battery plate cut-outs", font=font(38, True), fill=INK)
    d.text(
        (44, 78),
        "View into the well with the cell and both clips removed",
        font=font(22),
        fill=TEAL,
    )

    for positive, left in ((False, 42), (True, 753)):
        c = k.POSITIVE if positive else k.NEGATIVE
        xc = k.PX if positive else k.NX
        sign = 1 if positive else -1
        extent = sorted([xc - sign * 2.40, xc + sign * (k.SEAT_DEPTH + 1.9)])
        region = k.box(
            *extent,
            k.CY - k.OUT_B - 0.1,
            k.CY + k.OUT_B + 0.1,
            k.contact_layout(c)[1] - 1.6,
            k.CARTRIDGE_TOP + 0.3,
        )
        part = slice_parts({"liner": well}, region)
        d.text(
            (left, 139),
            "Fixed contact  +" if positive else "Spring contact  −  ·  at USB",
            font=font(25, True),
            fill=INK,
        )
        picture = viewport(part, (-sign * 0.93, 0.39, 1.08), (0, 0, 1), (680, 318), 16)
        im.paste(picture, (left, 180))
    d.line((43, 512, 1436, 512), fill=(185, 203, 195), width=2)
    d.text((42, 540), "How the plate slides in", font=font(25, True), fill=INK)
    d.text(
        (753, 540), "Section through the seat at cell-centre height", font=font(25, True), fill=INK
    )

    c = k.POSITIVE
    local = k.seat_blank(c).cut(*k.terminal_pocket_cuts(c))
    block = k.pole_place(local, True)
    block.color = well.color
    insert = k.shifted(k.electrode(c, True, c.free), z=c.width + 1.6)
    insert.color = k.bd.Color("#d2a054")
    im.paste(
        viewport(
            {"block": block, "metal": insert},
            (-1.12, -0.67, 0.74),
            (0, 0, 1),
            (590, 362),
            14,
        ),
        (65, 587),
    )
    # Show the entire solder-tab keyway in the actual positive end of the well.
    cut = k.box(
        k.PX - 1.3,
        k.PX + k.SEAT_DEPTH + 0.25,
        k.CY - 8.25,
        k.CY + k.OUT_B + 0.1,
        k.CZ - 0.04,
        k.CZ + 0.04,
    )
    section = slice_parts({"liner": well}, cut)
    section_metal = slice_parts({"metal": k.electrode(c, True)}, cut)
    for shape in section_metal.values():
        shape.color = k.bd.Color("#d2a054")
    # In this view the tail points to the right; the cell is below the window.
    im.paste(
        viewport(section | section_metal, (0, 0, 1), (1, 0, 0), (648, 216), 12),
        (760, 593),
    )

    def mm(v):
        return f"{v:.2f}"

    lines = [
        f"Metal base   {c.width:g} × {c.height:g} mm",
        f"Side guide grooves   {mm(c.thickness + 2 * k.CONTACT_SLOT_CLEARANCE)} mm",
        f"U opening width   {mm(k.CONTACT_WINDOW_WIDTH)} mm",
        f"Tab groove   {mm(c.thickness + 2 * k.TAB_FACE_CLEARANCE)} mm",
    ]
    for i, line in enumerate(lines):
        d.text((766, 806 + 34 * i), line, font=font(20), fill=INK)
    d.text(
        (44, 957),
        "The tab points to the long edge with the buttons. Both bent ears point to the cell.",
        font=font(22),
        fill=TEAL,
    )
    d.line((43, 1011, 1436, 1011), fill=(185, 203, 195), width=2)
    d.text(
        (44, 1030),
        "Once inserted, the clip catches both top corners of the plate. The centre cut-out stays visible.",
        font=font(19),
        fill=INK,
    )
    im.save(folder / "06-contact-seats.png")


def plan_view(folder, electronic):
    """Orthogonal projection in the orientation used on page 1 of the battery sheet."""
    im = Image.new("RGB", (1570, 940), PAPER)
    d = ImageDraw.Draw(im)
    ox, oy, scale = 109, 208, 8.35

    def mm(value):
        return f"{value:.2f}".rstrip("0").rstrip(".")

    def pt(x, depth):
        return round(ox + x * scale), round(oy + depth * scale)

    def outline(x0, x1, d0, d1):
        return (*pt(x0, d0), *pt(x1, d1))

    def label_group(y, color, title, lines):
        d.rounded_rectangle((1166, y + 3, 1190, y + 27), radius=4, fill=color)
        d.text((1202, y), title, fill=INK, font=font(21, True))
        d.multiline_text((1202, y + 34), lines, fill=INK, font=font(18), spacing=7)

    def dash_box(x0, x1, d0, d1, color):
        a, b, c, e = outline(x0, x1, d0, d1)
        for x in range(a, c, 14):
            for y in (b, e):
                d.line((x, y, min(x + 9, c), y), fill=color, width=3)
        for y in range(b, e, 14):
            for x in (a, c):
                d.line((x, y, x, min(y + 9, e)), fill=color, width=3)

    d.text(
        (49, 26),
        "Cell and well position from the measuring sheet",
        font=font(36, True),
        fill=INK,
    )
    d.text(
        (49, 82),
        "Components viewed as on page 1 of the battery PDF  ·  USB left, buttons up  ·  dimensions in mm",
        font=font(21),
        fill=TEAL,
    )
    edge = [
        (0, 0),
        (k.L, 0),
        (k.L, k.W),
        (k.NOTCH_X1, k.W),
        (k.NOTCH_X1, k.W - k.NOTCH_DEPTH),
        (k.NOTCH_X0, k.W - k.NOTCH_DEPTH),
        (k.NOTCH_X0, k.W),
        (0, k.W),
    ]
    d.polygon([pt(x, y) for x, y in edge], fill="#e6ebe5", outline="#4e645c", width=3)
    for name in (
        "REF_ESP42",
        "REF_power",
        "REF_driver",
        "REF_charging",
        "REF_two_white_ports",
        "REF_microSD",
        "REF_USB",
        "REF_GPIO_clearance",
        "REF_JST_with_plug",
    ):
        b = electronic[name].bounding_box()
        fill = {"REF_GPIO_clearance": "#565e63", "REF_JST_with_plug": "#d59460"}.get(
            name, "#c2cbc3"
        )
        d.rectangle(
            outline(b.min.X, b.max.X, -b.max.Y, -b.min.Y),
            fill=fill,
            outline="#819087",
            width=2,
        )
    for x, dep, diam in k.PCB_HOLES:
        d.ellipse(
            outline(x - diam / 2, x + diam / 2, dep - diam / 2, dep + diam / 2),
            fill=PAPER,
            outline="#87988c",
            width=2,
        )
    for key, label in zip(k.KEYS, ("RST", "BOOT", "IO21")):
        d.rectangle(
            outline(key.x - 2.1, key.x + 2.1, -0.7, 2.5),
            fill="#d0934e",
            outline="#8a653d",
        )
        d.text(pt(key.x, -1.4), label, anchor="mb", fill=INK, font=font(16, True))
    d.text((ox - 7, oy - 7), "O", anchor="rb", font=font(19, True), fill=INK)
    d.text((ox + 5, oy + 5), "x →", font=font(16), fill=INK)
    d.text((ox - 9, oy + 29), "d ↓", anchor="ra", font=font(16), fill=INK)
    d.text(
        (ox - 20, pt(0, k.USB_D)[1]),
        "USB-C",
        anchor="rm",
        font=font(15, True),
        fill=INK,
    )
    dep = k.WELL_CENTER_D
    # Fill the lower-face footprint lightly; the nominal PDF rectangle is drawn again above the cell.
    overlay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.rectangle(
        outline(k.ZONE_X0, k.ZONE_X1, k.ZONE_D0, k.ZONE_D1), fill=(40, 143, 134, 48)
    )
    for x0, x1, y0, y1 in k.battery_clearance_areas():
        od.rectangle(
            outline(
                max(k.BX0, x0),
                min(k.BX1, x1),
                max(dep - k.OUT_B, -y1),
                min(dep + k.OUT_B, -y0),
            ),
            fill=(218, 139, 72, 98),
            outline="#ad6f3e",
            width=2,
        )
    im.paste(overlay, (0, 0), overlay)
    d.rectangle(
        outline(k.BX0, k.BX1, dep - k.OUT_B, dep + k.OUT_B), outline="#40666a", width=3
    )
    d.rectangle(
        outline(k.CELL_X0, k.CELL_X1, dep - k.R, dep + k.R), outline="#346e4d", width=3
    )
    dash_box(k.ZONE_X0, k.ZONE_X1, k.ZONE_D0, k.ZONE_D1, "#0d7c80")
    for i, x in enumerate((k.NX, k.PX)):
        d.rectangle(outline(x - 0.26, x + 0.26, dep - 5.4, dep + 12.7), fill="#a36438")
        draw_x = k.CELL_X0 + 2.6 if i == 0 else k.CELL_X1 - 2.6
        d.text(
            pt(draw_x, dep),
            "−" if i == 0 else "+",
            font=font(25, True),
            fill=INK,
            anchor="mm",
        )
    cx, cy = pt(k.WELL_CENTER_X, dep)
    d.line((cx - 8, cy, cx + 8, cy), fill=INK, width=2)
    d.line((cx, cy - 8, cx, cy + 8), fill=INK, width=2)
    d.text(
        (cx, cy - 19),
        f"Ø {k.CELL_DIAMETER:g}  ×  {k.CELL_LENGTH:g}",
        font=font(23, True),
        fill="#274b39",
        stroke_width=2,
        stroke_fill="#e3ede1",
        anchor="mb",
    )
    d.text(
        (cx, cy + 16),
        f"x = {k.WELL_CENTER_X:g}   d = {dep:g}",
        font=font(18, True),
        fill=INK,
        stroke_width=2,
        stroke_fill="#e3ede1",
        anchor="mt",
    )
    ydim = 793
    a, b = pt(k.ZONE_X0, 0)[0], pt(k.ZONE_X1, 0)[0]
    for x in (a, b):
        y0 = pt(0, k.ZONE_D1)[1] + 6
        for y in range(y0, ydim, 14):
            d.line((x, y, x, min(y + 7, ydim)), fill="#699e95", width=2)
        d.line((x, ydim - 5, x, ydim + 6), fill=TEAL, width=2)
    d.line((a, ydim, b, ydim), fill=TEAL, width=2)
    d.text(
        ((a + b) / 2, ydim - 7),
        f"{k.ZONE_X1 - k.ZONE_X0:g} mm",
        anchor="mb",
        font=font(20, True),
        fill=INK,
    )
    label_group(
        185,
        "#0d7c80",
        "PDF area",
        f"x = {mm(k.ZONE_X0)} to {mm(k.ZONE_X1)}, d = {mm(k.ZONE_D0)} to {mm(k.ZONE_D1)}\n"
        f"The lowest floor is {mm(k.ZONE_X1 - k.ZONE_X0)} × {mm(k.ZONE_D1 - k.ZONE_D0)} mm.",
    )
    label_group(
        298,
        "#346e4d",
        "Your cell",
        f"x = {mm(k.CELL_X0)} to {mm(k.CELL_X1)}\nd = {mm(dep - k.R)} to {mm(dep + k.R)}",
    )
    label_group(
        418,
        "#40666a",
        "Well body without ears",
        f"{mm(k.BX1 - k.BX0)} × {mm(2 * k.OUT_B)} mm\nBoth seats are raised.",
    )
    label_group(
        541,
        "#d59460",
        "Undercut for the plug",
        f"{mm(k.JST_PLUG_HEIGHT + k.JST_AIR_GAP)} mm from PCB to plastic.\nIncludes the wire bend.",
    )
    label_group(
        673,
        "#565e63",
        "Black GPIO connector",
        f"Installed height {mm(k.HEADER_HEIGHT)} mm.",
    )
    d.text(
        (49, 870),
        "Board outline and control axes are from the DXF. The battery zone is a proposal from the PDF. Installed heights under the well are working values.",
        font=font(19),
        fill=INK,
    )
    im.save(folder / "04-placement.png")
