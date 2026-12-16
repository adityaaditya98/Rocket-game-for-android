"""Megapolis Atoll Phase 3 authored world models: cargo dock, bridge decks, skyline districts, skybridges,
airship, maglev train, city backdrop kit and city launch-site environment kit."""
import math
import random
from mathutils import Vector

from phase3_world_lib import *  # noqa
from phase3_world_lib import _rot_matrix
from phase3_arctic_models import build_base_props


# --------------------------------------------------------------------------- extra loft helper (axis X)
def uloft_x(objs, name, rings, sides, mat, seed=1, noise=0.05, cy=0.0, cz=0.0, do_smooth=False):
    """Faceted loft along Unity X. rings: (x, ry, rz)."""
    rnd = random.Random(seed)
    verts = []
    for ring in rings:
        x, ry = ring[0], ring[1]
        rz = ring[2] if len(ring) > 2 else ring[1]
        for i in range(sides):
            a = TAU * i / sides
            k = 1.0 + rnd.uniform(-noise, noise)
            verts.append((x, cy + math.cos(a) * ry * k, cz + math.sin(a) * rz * k))
    faces = []
    for r in range(len(rings) - 1):
        for i in range(sides):
            p = r * sides + i
            q = r * sides + (i + 1) % sides
            faces.append((p + sides, q + sides, q, p))
    faces.append(tuple(range(sides)))
    faces.append(tuple((len(rings) - 1) * sides + i for i in range(sides)))
    objs.append(umesh(name, verts, faces, mat, do_smooth=do_smooth))


# --------------------------------------------------------------------------- cargo dock
def build_cargo_dock(objs, M):
    hull_m, orange, steel, gold = M["Megapolis_ShipHull"], M["Megapolis_ContainerOrange"], M["Megapolis_DeckSteel"], M["Emit_Gold"]
    rnd = random.Random(450)
    # Cargo hull collider: local center (0,7,0), size 41 x 15 x 86
    ubox(objs, "Cargo hull core", (0.0, 7.0, 0.0), (41.0, 15.0, 86.0), hull_m, 0.75)
    # ship detailing kept inside hull AABB: bulbous bow blocks, stern transom, deck lip, waterline stripe
    ubox(objs, "Hull bow ice-break wedge", (0.0, 4.2, -42.85), (13.0, 7.0, 0.3), steel, 0.1)
    ubox(objs, "Hull stern transom", (0.0, 6.0, 42.85), (23.0, 10.0, 0.3), steel, 0.1)
    for side in (-1, 1):
        ubox(objs, "Hull name stripe", (side * 20.38, 10.6, 2.0), (0.24, 1.1, 60.0), orange, 0.04)
        ubox(objs, "Hull boot stripe", (side * 20.44, 0.8, 0.0), (0.16, 1.25, 83.0), steel, 0.02)
        for k in range(9):
            zz = -32.0 + k * 8.2
            ubox(objs, "Hull side frame", (side * 20.42, 7.8, zz), (0.3, 12.2, 0.55), steel, 0.05)
            ubox(objs, "Hull porthole", (side * 20.52, 11.6, zz + 2.4), (0.14, 0.5, 1.0), gold, 0.04)
        # deck railings / bollards along top edge, inside x <= 20.5, y <= 14.5
        for k in range(10):
            zz = -37.0 + k * 8.2
            urod(objs, "Hull rail post", (side * 19.8, 14.5, zz), (side * 19.8, 13.9, zz), 0.12, steel, verts=5)
        for k in range(7):
            zz = -30.0 + k * 9.0
            ucyl(objs, "Deck bollard", (side * 18.2, 14.85, zz), 0.46, 0.75, steel, axis='Y', verts=8, do_smooth=False)
    ubox(objs, "Hull deck plate", (0.0, 14.62, 0.0), (38.4, 0.26, 83.0), steel, 0.06)
    # bow anchor chains + bow flare ribs
    for side in (-1, 1):
        urod(objs, "Bow anchor chain", (side * 8.0, 12.0, -41.8), (side * 4.0, 7.2, -42.86), 0.28, steel, verts=6)
        ubox(objs, "Bow flare rib", (side * 12.5, 9.0, -42.8), (5.4, 7.8, 0.35), steel, 0.08)
    # stern bridge block within hull AABB (y<=14.5)
    ubox(objs, "Stern accommodation block", (0.0, 12.6, 35.0), (27.0, 5.2, 11.0), hull_m, 0.25)
    ubox(objs, "Stern bridge windows", (0.0, 13.5, 29.42), (22.0, 1.1, 0.2), gold, 0.03)
    ubox(objs, "Stern funnel", (0.0, 14.42, 38.5), (5.0, 0.5, 4.2), steel, 0.08)
    for k in range(3):
        ubox(objs, "Stern funnel stripe", (0.0, 14.45, 37.0 + k * 1.5), (5.1, 0.42, 0.45), orange, 0.02)
    # ---- deck containers collider local center (0,18,-14), size 26 x 9 x 40 (x +-13, y 13.5..22.5, z -34..6)
    xs = (-9.75, -3.25, 3.25, 9.75)
    ys = (15.75, 20.25)
    zs = (-30.0, -22.0, -14.0, -6.0, 2.0)
    for zi, zc in enumerate(zs):
        for xi, xc in enumerate(xs):
            for yi, yc in enumerate(ys):
                color = orange if ((xi + zi + yi) % 4 == 0 or (zi in (0, 4) and yi == 1 and xi in (0, 2))) else (steel if (xi + yi + zi) % 2 else hull_m)
                ubox(objs, "Deck container", (xc, yc, zc), (6.42, 4.42, 7.9), color, 0.12)
                # corrugation ribs on approach-facing (-Z) side for the front row (z = -34 face)
                if zi == 0:
                    for r_i in range(3):
                        ubox(objs, "Container corrugation", (xc - 2.0 + r_i * 2.0, yc, zc - 3.99), (0.32, 3.6, 0.12), steel if color is not steel else hull_m, 0.02)
                if zi == 4:
                    for r_i in range(3):
                        ubox(objs, "Container door seam", (xc - 2.0 + r_i * 2.0, yc, zc + 3.99), (0.26, 3.9, 0.12), steel, 0.02)
        # end/edge trim to cover exact container collider bounds x +-13, z +- (front face -34)
        ubox(objs, "Container stack corner post", (-12.85, 17.5, zc), (0.3, 8.8, 7.9), steel if zi % 2 else hull_m, 0.05)
        ubox(objs, "Container stack corner post", (12.85, 17.5, zc), (0.3, 8.8, 7.9), steel if zi % 2 else hull_m, 0.05)
    ubox(objs, "Container top rail", (0.0, 22.35, -14.0), (25.8, 0.28, 39.8), steel, 0.06)
    # ---- gantry crane frames x = +-19, y 2.5..49.5, z +-3.5 (size 4 x 47 x 7)
    for side in (-1, 1):
        cx = side * 19.0
        # corner legs, horizontal ties, diagonals, top/bottom caps -> exact AABB 4 x 47 x 7
        for lx in (-1.65, 1.65):
            for lz in (-2.9, 2.9):
                ubox(objs, "Crane frame leg", (cx + lx, 26.0, lz), (0.7, 47.0, 0.7), steel, 0.08)
        for yy in (2.85, 49.15):
            ubox(objs, "Crane frame end tie", (cx, yy, 0.0), (4.0, 0.72, 7.0), steel, 0.06)
        for yy in (12.0, 21.0, 30.0, 39.0):
            for lz in (-2.9, 2.9):
                ubox(objs, "Crane frame cross beam", (cx, yy, lz), (3.5, 0.55, 0.65), steel, 0.05)
                urod(objs, "Crane frame diagonal", (cx - 1.65, yy - 4.6, lz), (cx + 1.65, yy + 4.6, lz), 0.24, steel, verts=6)
                urod(objs, "Crane frame diagonal", (cx + 1.65, yy - 4.6, lz), (cx - 1.65, yy + 4.6, lz), 0.24, steel, verts=6)
            for lx in (-1.65, 1.65):
                ubox(objs, "Crane frame side beam", (cx + lx, yy, 0.0), (0.6, 0.55, 6.4), steel, 0.05)
        # access ladder and warning bands on outer face (inside x bounds)
        for k in range(10):
            yy = 6.0 + k * 4.2
            ubox(objs, "Crane warning band", (cx + side * 1.82, yy, 2.9), (0.34, 1.15, 0.36), orange, 0.03)
        # base portal feet
        ubox(objs, "Crane frame foot", (cx, 4.2, 0.0), (4.0, 3.4, 6.9), hull_m, 0.15)
        ubox(objs, "Crane rail bogie", (cx, 3.0, 0.0), (4.0, 1.0, 4.0), steel, 0.1)
    # ---- crane cross braces (rotated Euler 32,0,0) at (+-17,29,9), size 3 x 32 x 3
    for side in (-1, 1):
        bc = (side * 17.0, 29.0, 9.0)
        objs.append(urotbox("Crane cross brace core", bc, (3.0, 32.0, 3.0), steel, (32.0, 0.0, 0.0)))
        # diagonal brace lattice plates on both x faces of the rotated core (slightly inset so AABB stays clean)
        for dx in (-1.56, 1.56):
            objs.append(urotbox("Crane cross brace lattice", (bc[0] + dx, bc[1], bc[2]), (0.14, 29.5, 2.2), orange, (32.0, 0.0, 0.0)))
        for k in range(4):
            objs.append(urotbox("Crane cross brace gusset", (bc[0], bc[1] - 11.0 + k * 7.3, bc[2] + 1.52), (2.6, 0.9, 0.14), hull_m, (32.0, 0.0, 0.0)))
    # ---- crane beam local center (0,51,0), size 45 x 6 x 10 (x +-22.5, y 48..54, z +-5)
    ubox(objs, "Crane beam core", (0.0, 51.0, 0.0), (44.7, 5.9, 9.4), steel, 0.18)
    ubox(objs, "Crane beam top flange", (0.0, 53.72, 0.0), (45.0, 0.56, 10.0), steel, 0.06)
    ubox(objs, "Crane beam bottom chord", (0.0, 48.28, 0.0), (45.0, 0.56, 14.0 if False else 10.0), steel, 0.06)
    for k in range(9):
        xx = -20.0 + k * 5.0
        ubox(objs, "Crane beam truss web", (xx, 51.0, -4.96), (0.45, 5.1, 0.3), orange if k % 2 == 0 else hull_m, 0.03)
        ubox(objs, "Crane beam truss web", (xx, 51.0, 4.96), (0.45, 5.1, 0.3), hull_m, 0.03)
        urod(objs, "Crane beam diagonal", (xx - 2.3, 49.0, -4.9), (xx + 2.3, 53.0, -4.9), 0.2, steel, verts=5)
    ubox(objs, "Crane beam end stop", (-22.2, 51.0, 0.0), (0.55, 5.5, 9.8), orange, 0.06)
    ubox(objs, "Crane beam end stop", (22.2, 51.0, 0.0), (0.55, 5.5, 9.8), orange, 0.06)
    # trolley + cables down to suspended container
    ubox(objs, "Crane trolley", (0.0, 47.2, -2.0), (8.0, 1.5, 5.0), orange, 0.15)
    for sx in (-5.1, 5.1):
        for sz in (-7.2, -0.8):
            urod(objs, "Container lift cable", (sx * 0.82, 47.8, sz * 0.82 - 0.4), (sx, 37.6, sz), 0.16, steel, verts=5)
    # ---- suspended orange container local center (0,34,-4), size 12 x 7 x 8 (x +-6, y 30.5..37.5, z -8..0)
    ubox(objs, "Suspended orange container", (0.0, 34.0, -4.0), (12.0, 7.0, 8.0), orange, 0.25)
    for k in range(5):
        ubox(objs, "Suspended container corrugation", (-4.6 + k * 2.3, 34.0, -7.96), (0.32, 5.9, 0.14), hull_m, 0.02)
    for yy in (31.4, 36.6):
        ubox(objs, "Suspended container hazard band", (0.0, yy, -8.06 + 0.03), (11.7, 0.72, 0.12), steel, 0.02)
    for sx in (-5.6, 5.6):
        for sy in (31.1, 36.9):
            ubox(objs, "Container corner casting", (sx, sy, -7.7), (0.75, 0.85, 0.75), steel, 0.06)
    # ---- crane warning lamps (gold readability), inside crane beam AABB (no collider for legacy glow)
    ucyl(objs, "Crane warning lamp", (0.0, 53.35, -3.4), 0.9, 0.5, gold, axis='Y', verts=10, do_smooth=False)
    ubox(objs, "Crane warning lamp bar", (0.0, 53.2, -4.75), (4.0, 1.3, 0.4), gold, 0.08)
    for sx in (-20.0, 20.0):
        ucyl(objs, "Crane frame beacon", (sx, 48.8, -3.1), 0.55, 0.9, gold, axis='Y', verts=8, do_smooth=False)
    ubox(objs, "Hull deck amber guide light", (0.0, 14.3, -42.6), (8.0, 0.38, 0.34), gold, 0.04)


# --------------------------------------------------------------------------- modern gates: bridges + skybridges
def _span(objs, prefix, span_w, clr, d, mats, style, emit_mat=None):
    conc, steel = mats["concrete"], mats["steel"]
    em = emit_mat or mats["emit"]
    glass = mats.get("glass")
    hx = span_w * 0.5
    hd = d * 0.5
    cy = clr + 5.0
    core_mat = glass if style == "skybridge" else (steel if style == "truss" else conc)
    # inset core box; outer frame/deck/asphalt/ribs restore the exact collider AABB
    ubox(objs, prefix + " span core", (0.0, cy, 0.0), (span_w - 0.8, 9.0, d - 0.9), core_mat, 0.22)
    # top deck slab y clr+9.15..clr+10, exact x/z extents
    ubox(objs, prefix + " deck slab", (0.0, clr + 9.58, 0.0), (span_w, 0.84, d), steel if style != "box" else conc, 0.08)
    # bottom flanges front/back, exact y clr..clr+1.0 and z boundaries
    for sgn in (-1, 1):
        zc = sgn * (hd - 0.45)
        ubox(objs, prefix + " bottom girder", (0.0, clr + 0.5, zc), (span_w, 1.0, 0.9), conc if style != "truss" else steel, 0.06)
        # vertical stiffener ribs along front/back faces
        n = max(6, int(span_w / 7.0))
        for k in range(n + 1):
            xx = -hx + 1.0 + (span_w - 2.0) * k / n
            ubox(objs, prefix + " girder rib", (xx, clr + 5.0, sgn * (hd - 0.42)), (0.45, 8.8, 0.84),
                 conc if style in ("box", "suspension") else steel, 0.05)
        # top fascia rail
        ubox(objs, prefix + " fascia chord", (0.0, clr + 9.35, sgn * (hd - 0.35)), (span_w, 0.72, 0.7), steel, 0.05)
    if style == "box" or style == "final":
        # concrete box-girder shadow recesses and warm lane lights along bottom edge
        n = max(6, int(span_w / 9.0))
        for k in range(n):
            xx = -hx + (k + 0.5) * (span_w / n)
            ubox(objs, prefix + " lane warning light", (xx, clr + 1.35, -hd + 1.25 if False else -hd + 0.3), (span_w / n * 0.44, 0.38, 0.22), em, 0.03)
            ubox(objs, prefix + " deck expansion panel", (xx, cy, -hd + 0.6), (span_w / n * 0.66, 7.3, 0.2), conc, 0.04)
        # drain pipes / utility conduits on back (run along X, fully inside the span envelope)
        for k in range(3):
            ucyl(objs, prefix + " utility pipe", (0.0, clr + 1.7 + k * 0.3, hd - 0.58 - k * 0.22), 0.2, span_w - 2.6, steel, axis='X', verts=7, do_smooth=False)
    elif style == "truss":
        # steel X truss diagonals front/back between bottom flange (clr+1) and top chord (clr+9)
        bays = max(8, int(span_w / 11.0))
        bw = span_w / bays
        for sgn in (-1, 1):
            zf = sgn * (hd - 0.5)
            for k in range(bays):
                x0 = -hx + k * bw
                x1 = x0 + bw
                urod(objs, prefix + " truss diagonal", (x0, clr + 1.2, zf), (x1, clr + 8.8, zf), 0.32, steel, verts=6)
                urod(objs, prefix + " truss diagonal", (x0, clr + 8.8, zf), (x1, clr + 1.2, zf), 0.32, steel, verts=6)
                ubox(objs, prefix + " truss node", (x0, clr + 5.0, zf), (0.9, 8.3, 0.8), conc, 0.08)
                if k % 2 == 0:
                    ubox(objs, prefix + " lane warning light", (x0 + bw * 0.5, clr + 8.55, sgn * (hd - 0.35)), (bw * 0.38, 0.42, 0.24), em, 0.03)
    elif style == "suspension":
        # arched suspension cables + hangers on both faces + pylon heads at piers
        for sgn in (-1, 1):
            zf = sgn * (hd - 0.55)
            segs = 12
            prev = None
            for k in range(segs + 1):
                t = k / segs
                xx = -hx + 2.0 + (span_w - 4.0) * t
                yy = clr + 8.9 - 5.2 * (1.0 - (2.0 * t - 1.0) ** 2) * -1.0  # dips in middle? arch crown at center: use + below
                yy = clr + 3.4 + 5.4 * math.sin(math.pi * t)
                p = (xx, yy, zf)
                if prev is not None:
                    urod(objs, prefix + " suspension cable", prev, p, 0.38, steel, verts=6)
                if k % 2 == 0 and 0 < k < segs:
                    urod(objs, prefix + " hanger cable", (xx, clr + 9.15, zf), p, 0.14, steel, verts=5)
                    ubox(objs, prefix + " hanger beacon", (xx, clr + 9.25, zf), (0.85, 0.85, 0.85), em, 0.08)
                prev = p
            for k in range(3):
                ubox(objs, prefix + " pylon lamp", (-hx + 4.0 + k * (span_w - 8.0) / 2.0, clr + 8.9, sgn * (hd - 0.45)), (1.35, 0.7, 0.72), em, 0.05)
    elif style == "skybridge":
        # steel truss frame + glazed curtain wall corridor; cyan warning glow strips
        for sgn in (-1, 1):
            zf = sgn * (hd - 0.42)
            bays = max(8, int(span_w / 10.0))
            bw = span_w / bays
            for k in range(bays + 1):
                xx = -hx + k * bw
                ubox(objs, prefix + " glazing mullion", (xx, clr + 5.1, sgn * (hd - 0.25)), (0.5, 8.4, 0.5), steel, 0.05)
                if k < bays:
                    ubox(objs, prefix + " cyan light strip", (xx + bw * 0.5, clr + 1.55, sgn * (hd - 0.26)), (bw * 0.55, 0.42, 0.22), em, 0.03)
                    ubox(objs, prefix + " glazing transom", (xx + bw * 0.5, clr + 5.1, sgn * (hd - 0.31)), (bw - 0.55, 0.32, 0.34), steel, 0.04)
                    if k % 2 == 0:
                        urod(objs, prefix + " truss diagonal", (xx, clr + 8.8, zf), (xx + bw, clr + 1.2, zf), 0.26, steel, verts=5)
                    else:
                        urod(objs, prefix + " truss diagonal", (xx, clr + 1.2, zf), (xx + bw, clr + 8.8, zf), 0.26, steel, verts=5)
                # glass ribbon panels (inside bounds, front of core)
                ubox(objs, prefix + " corridor glass pane", (xx, clr + 5.1, sgn * (hd - 0.19)), (0.85, 7.2, 0.22), glass, 0.03)
        # roof light bar along center
        for k in range(6):
            xx = -hx + (k + 0.5) * span_w / 6.0
            ubox(objs, prefix + " roof cyan guide strip", (xx, clr + 9.86, 0.0), (span_w / 6.0 * 0.5, 0.28, 0.72), em, 0.03)
    # deck rail posts / skyline silhouette inside top deck envelope
    n = max(6, int(span_w / 8.0))
    for k in range(n + 1):
        xx = -hx + 0.8 + (span_w - 1.6) * k / n
        for sgn in (-1, 1):
            ubox(objs, prefix + " deck rail post", (xx, clr + 9.45, sgn * (hd - 0.12)), (0.34, 0.9, 0.22), steel, 0.03)


def _modern_piers(objs, prefix, w, clr, d, conc, steel, emit):
    for side in (-1, 1):
        gate_pier_core(objs, prefix + (" W" if side < 0 else " E"), side, w, clr, d, conc, inset=0.55, bevel=0.25)
        x_in, x_out = side * w * 0.5, side * (w * 0.5 + d * 0.62)
        xm = (x_in + x_out) * 0.5
        # concrete pier panel seams + steel edge bands + lane lights on the front face
        for k in range(5):
            yy = clr * (0.14 + 0.19 * k)
            ubox(objs, prefix + " pier steel band", (xm, yy, -d * 0.5 + 0.28), (abs(x_out - x_in) * 0.72, 0.95, 0.5), steel, 0.05)
            if k % 2 == 1:
                ubox(objs, prefix + " pier edge light", (xm - side * abs(x_out - x_in) * 0.22, yy + clr * 0.085, -d * 0.5 + 0.15),
                     (abs(x_out - x_in) * 0.16, 0.62, 0.26), emit, 0.03)
        # inner portal face warning markers (flush inside inner face, outside route opening)
        for k in range(3):
            yy = clr * (0.25 + 0.24 * k)
            ubox(objs, prefix + " portal hazard marker", (x_in + side * 0.15, yy, 0.0), (0.25, 1.25, d * 0.5), emit, 0.03)
        # decorative buttress piers / vertical pilasters on outer face reaching exact outer x bound
        for zz in (-d * 0.30, 0.0, d * 0.30):
            ubox(objs, prefix + " pier pilaster", (x_out - side * 0.5, clr * 0.5, zz), (1.05, clr * 0.96, d * 0.14), steel, 0.08)
        # top pier cap beam reaches exact top clr and pier width
        ubox(objs, prefix + " pier cap", (xm, clr - 0.45, 0.0), (abs(x_out - x_in), 0.9, d), steel, 0.1)
        # inspection ladder on outer face (kept inside x bound)
        for k in range(6):
            yy = 2.5 + k * (clr - 5.0) / 5.0
            urod(objs, prefix + " pier ladder rung", (x_out - side * 0.25, yy, d * 0.34), (x_out - side * 0.25, yy, d * 0.40), 0.07, steel, verts=5)
        # low pier foot / fender collar at waterline
        ubox(objs, prefix + " pier fender", (x_out - side * 0.95, 1.2, 0.0), (1.8, 2.4, d * 0.86), conc, 0.18)


def build_bridge_deck(objs, M, index):
    g = BRIDGE_DECKS[index]
    final = g["final"]
    conc, steel = M["Megapolis_Concrete"], M["Megapolis_DeckSteel"]
    emit = M["Emit_Gold"] if final else M["Megapolis_Emit_Warm"]
    w, clr, d = g["w"], g["clr"], g["d"]
    prefix = f"BridgeDeck{index + 1}"
    mats = {"concrete": conc, "steel": steel, "emit": emit}
    _modern_piers(objs, prefix, w, clr, d, conc, steel, emit)
    style = ["box", "truss", "suspension", "box", "truss", "final"][index]
    span_w = w + d * 0.8
    _span(objs, prefix, span_w, clr, d, mats, style, emit_mat=emit)
    if not final:
        return
    # ---- final bridge crown collider local center (0,111,2), size 142 x 8 x 13 (x +-71, y 107..115, z -4.5..8.5)
    ubox(objs, "Final crown core", (0.0, 111.0, 2.0), (141.0, 7.0, 12.0), conc, 0.3)
    ubox(objs, "Final crown top slab", (0.0, 114.45, 2.0), (142.0, 1.1, 13.0), steel, 0.08)
    ubox(objs, "Final crown bottom slab", (0.0, 107.5, 2.0), (142.0, 1.0, 13.0), conc, 0.08)
    for k in range(11):
        xx = -70.0 + k * 14.0
        for zf, sgn in ((-4.5, -1), (8.5, 1)):
            ubox(objs, "Final crown rib", (xx, 111.0, zf - sgn * 0.3), (1.8, 7.1, 0.6), steel, 0.06)
        if k < 10:
            ubox(objs, "Final crown gold bevel", (xx + 7.0, 111.0, -4.48 + 0.16), (8.2, 0.65, 0.22), emit, 0.03)
            ubox(objs, "Final crown gold bevel back", (xx + 7.0, 111.0, 8.5 - 0.16), (8.2, 0.65, 0.22), emit, 0.03)
    for sx in (-70.7, 70.7):
        ubox(objs, "Final crown end cap", (sx, 111.0, 2.0), (0.6, 8.0, 13.0), steel, 0.06)
    # crown support pylons + golden arch lights connecting span (y<=93) to crown (y>=107)
    for sx in (-62.0, 62.0):
        ubox(objs, "Final crown pylon outer", (sx, 100.0, 2.0), (7.0, 14.0, 9.0), conc, 0.25)
        ubox(objs, "Final crown pylon inner", (sx * 0.72, 100.0, 2.0), (4.4, 14.0, 7.0), steel, 0.2)
        for yy in (95.5, 99.5, 103.5):
            ubox(objs, "Final pylon gold band", (sx, yy, -2.56 + 0.12), (6.2, 0.65, 0.22), emit, 0.04)
        urod(objs, "Final arch stay", (sx, 107.0, 2.0), (sx * 0.55, 93.0, -4.0), 0.26, steel, verts=6)
        urod(objs, "Final arch stay", (sx, 107.0, 2.0), (sx * 0.55, 93.0, 8.0), 0.26, steel, verts=6)
    # floating gold "Final arch light" helper, placed within union AABB (x/y inside, z -12..-10)
    ubox(objs, "Final arch light", (0.0, 99.0, -11.0), (23.0, 2.0, 2.0), emit, 0.25)
    ubox(objs, "Final arch light back brace", (0.0, 99.0, -9.85), (15.0, 0.8, 0.45), steel, 0.08)
    for sx in (-8.5, 8.5):
        urod(objs, "Final arch light hanger", (sx, 107.0, -4.4), (sx, 100.0, -11.0), 0.16, steel, verts=5)
    # central crown pinnacle + beacons inside crown bounds
    ubox(objs, "Final crown crest", (0.0, 113.8, 2.0), (30.0, 2.2, 9.0), steel, 0.2)
    ucyl(objs, "Final crown gold beacon", (0.0, 114.7, 2.0), 1.15, 0.5, emit, axis='Y', verts=10, do_smooth=False)
    for sx in (-30.0, 30.0):
        ucyl(objs, "Final crown beacon", (sx, 114.2, 2.0), 0.7, 0.8, emit, axis='Y', verts=8, do_smooth=False)


def build_skybridge(objs, M, name):
    g = SKYBRIDGES[name]
    conc, steel, glass, cool = M["Megapolis_Concrete"], M["Megapolis_DeckSteel"], M["Megapolis_Glass"], M["Megapolis_Emit_Cool"]
    w, clr, d = g["w"], g["clr"], g["d"]
    mats = {"concrete": conc, "steel": steel, "glass": glass, "emit": cool}
    prefix = name
    _modern_piers(objs, prefix, w, clr, d, conc, steel, cool)
    _span(objs, prefix, w + d * 0.8, clr, d, mats, "skybridge", emit_mat=cool)
    if not g["sign"]:
        return
    # Downtown hanging cyan sign solid collider local center (0,54,-13), size 17 x 3 x 2 (z -14..-12)
    ubox(objs, "Hanging cyan sign frame", (0.0, 54.0, -13.0), (17.0, 3.0, 2.0), steel, 0.14)
    # luminous cyan sign face panels placed in front of the frame within z bounds (core surface z=-14.0 -> inset face at -13.93..-13.98)
    ubox(objs, "Hanging cyan sign glow", (0.0, 54.0, -13.92), (15.4, 2.05, 0.16), cool, 0.05)
    for k in range(5):
        ubox(objs, "Sign letter glyph", (-5.6 + k * 2.8, 54.0, -14.0 + 0.04), (1.65, 1.25, 0.08), steel, 0.02,
             rot_u=(0, 0, 0))
    # re-light a thin cyan border back around the glyphs
    ubox(objs, "Sign top cyan border", (0.0, 55.34, -13.94), (16.1, 0.3, 0.14), cool, 0.02)
    ubox(objs, "Sign bottom cyan border", (0.0, 52.66, -13.94), (16.1, 0.3, 0.14), cool, 0.02)
    # two hanger chains up to the overhead span bottom (y 57) inside sign/gate z bounds
    for sx in (-5.8, 5.8):
        urod(objs, "Sign hanger chain", (sx, 55.5, -13.0), (sx, 57.05, -13.0), 0.16, steel, verts=6)
        ubox(objs, "Sign hanger bracket", (sx, 55.5, -13.0), (0.8, 0.5, 0.8), steel, 0.05)


# --------------------------------------------------------------------------- skyline districts
def _facade_bands(objs, prefix, hw, hd, y0, y1, glass, facade, emit, rnd, style=0):
    # vertical mullions + horizontal spandrels around an inset glass core; all elements flush inside hw/hd
    levels = max(2, int((y1 - y0) / 3.8))
    for k in range(levels + 1):
        yy = y0 + (y1 - y0) * k / levels
        t = 0.42 if k > 0 else 0.7
        if yy + t * 0.5 > y1:
            yy = y1 - t * 0.5
        # front/back spandrel bands
        ubox(objs, prefix + " spandrel", (0.0, yy, -(hd - 0.26)), (hw * 2.0, t, 0.5), facade, 0.04)
        ubox(objs, prefix + " spandrel", (0.0, yy, (hd - 0.26)), (hw * 2.0, t, 0.5), facade, 0.04)
        # side spandrel bands
        ubox(objs, prefix + " spandrel side", (-(hw - 0.26), yy, 0.0), (0.5, t, hd * 2.0), facade, 0.04)
        ubox(objs, prefix + " spandrel side", ((hw - 0.26), yy, 0.0), (0.5, t, hd * 2.0), facade, 0.04)
        # warm window strips between spandrels
        if k < levels and (y1 - y0) / levels > 2.0:
            cy = (yy + y0 + (y1 - y0) * (k + 1) / levels) * 0.5
            rh = min(1.55, (y1 - y0) / levels * 0.36)
            if k > 0:
                if rnd.random() < 0.85:
                    ubox(objs, prefix + " lit front window", (rnd.uniform(-hw * 0.3, hw * 0.3), cy, -(hd - 0.02)), (hw * rnd.uniform(0.9, 1.45), rh, 0.18),
                         emit if rnd.random() < 0.72 else glass, 0.03)
                if rnd.random() < 0.75:
                    ubox(objs, prefix + " lit front window", (0.0, cy, (hd - 0.02)), (hw * rnd.uniform(1.0, 1.5), rh, 0.18), emit if rnd.random() < 0.5 else glass, 0.03)
                for sgn in (-1, 1):
                    if rnd.random() < 0.72:
                        ubox(objs, prefix + " lit side window", (sgn * (hw - 0.02), cy, rnd.uniform(-hd * 0.3, hd * 0.3)), (0.18, rh, hd * rnd.uniform(0.9, 1.4)),
                             emit if rnd.random() < 0.64 else glass, 0.03)
    # vertical mullions on all four faces (inside bounds)
    cols = max(3, int(hw * 2.0 / 3.4))
    for k in range(cols + 1):
        xx = -hw + 0.3 + (hw * 2.0 - 0.6) * k / cols
        ubox(objs, prefix + " mullion", (xx, (y0 + y1) * 0.5, -(hd - 0.16)), (0.34, y1 - y0, 0.3), facade, 0.03)
        ubox(objs, prefix + " mullion", (xx, (y0 + y1) * 0.5, (hd - 0.16)), (0.34, y1 - y0, 0.3), facade, 0.03)
    side_cols = max(2, int(hd * 2.0 / 3.6))
    for k in range(side_cols + 1):
        zz = -hd + 0.3 + (hd * 2.0 - 0.6) * k / side_cols
        ubox(objs, prefix + " mullion side", (-(hw - 0.16), (y0 + y1) * 0.5, zz), (0.3, y1 - y0, 0.34), facade, 0.03)
        ubox(objs, prefix + " mullion side", ((hw - 0.16), (y0 + y1) * 0.5, zz), (0.3, y1 - y0, 0.34), facade, 0.03)


def _tier(objs, prefix, cx, cz, y0, y1, w, d, glass, facade, emit, rnd, style=0):
    """Setback tower tier with inset glass core + facade frame exactly reaching its (w, h, d) envelope."""
    h = y1 - y0
    hw, hd = w * 0.5, d * 0.5
    ubox(objs, prefix + " glass core", (cx, (y0 + y1) * 0.5, cz), (w - 0.55, h - 0.35, d - 0.55), glass, 0.12)
    # corner concrete corners (full height, exact bounds)
    for sx in (-1, 1):
        for sz in (-1, 1):
            ubox(objs, prefix + " corner pier", (cx + sx * (hw - 0.45), (y0 + y1) * 0.5, cz + sz * (hd - 0.45)),
                 (0.9, h, 0.9), facade, 0.06)
    # base plinth + roof parapet reach exact y0/y1 and x/z
    ubox(objs, prefix + " base plinth", (cx, y0 + 0.45, cz), (w, 0.9, d), facade, 0.07)
    ubox(objs, prefix + " roof parapet", (cx, y1 - 0.45, cz), (w, 0.9, d), facade, 0.07)
    # facade bands relative to local tier center; reuse by temporarily offsetting positions
    # (built explicitly with cx/cz)
    levels = max(2, int(h / 4.2))
    for k in range(1, levels):
        yy = y0 + h * k / levels
        ubox(objs, prefix + " spandrel front", (cx, yy, cz - (hd - 0.25)), (w - 1.3, 0.42, 0.5), facade, 0.04)
        ubox(objs, prefix + " spandrel back", (cx, yy, cz + (hd - 0.25)), (w - 1.3, 0.42, 0.5), facade, 0.04)
        ubox(objs, prefix + " spandrel left", (cx - (hw - 0.25), yy, cz), (0.5, 0.42, d - 1.3), facade, 0.04)
        ubox(objs, prefix + " spandrel right", (cx + (hw - 0.25), yy, cz), (0.5, 0.42, d - 1.3), facade, 0.04)
        # warm lit window patches
        if k < levels and rnd.random() < 0.9:
            cy = yy + h / levels * 0.5
            hh = min(1.45, h / levels * 0.30)
            ubox(objs, prefix + " lit strip front", (cx + rnd.uniform(-hw * 0.22, hw * 0.22), cy, cz - (hd - 0.17)),
                 (w * rnd.uniform(0.45, 0.72), hh, 0.16), emit if rnd.random() < 0.68 else glass, 0.03)
            ubox(objs, prefix + " lit strip back", (cx + rnd.uniform(-hw * 0.18, hw * 0.18), cy, cz + (hd - 0.17)),
                 (w * rnd.uniform(0.35, 0.62), hh, 0.16), emit if rnd.random() < 0.55 else glass, 0.03)
            if rnd.random() < 0.8:
                ubox(objs, prefix + " lit strip left", (cx - (hw - 0.17), cy, cz + rnd.uniform(-hd * 0.16, hd * 0.16)),
                     (0.16, hh, d * rnd.uniform(0.4, 0.65)), emit if rnd.random() < 0.55 else glass, 0.03)
            if rnd.random() < 0.8:
                ubox(objs, prefix + " lit strip right", (cx + (hw - 0.17), cy, cz + rnd.uniform(-hd * 0.16, hd * 0.16)),
                     (0.16, hh, d * rnd.uniform(0.4, 0.65)), emit if rnd.random() < 0.55 else glass, 0.03)
    cols = max(3, int(w / 3.6))
    for k in range(1, cols):
        xx = cx - hw + 0.75 + (w - 1.5) * k / cols
        ubox(objs, prefix + " mullion front", (xx, (y0 + y1) * 0.5, cz - (hd - 0.18)), (0.3, h - 1.2, 0.28), facade, 0.03)
        ubox(objs, prefix + " mullion back", (xx, (y0 + y1) * 0.5, cz + (hd - 0.18)), (0.3, h - 1.2, 0.28), facade, 0.03)
    scols = max(2, int(d / 3.8))
    for k in range(1, scols):
        zz = cz - hd + 0.75 + (d - 1.5) * k / scols
        ubox(objs, prefix + " mullion left", (cx - (hw - 0.18), (y0 + y1) * 0.5, zz), (0.28, h - 1.2, 0.3), facade, 0.03)
        ubox(objs, prefix + " mullion right", (cx + (hw - 0.18), (y0 + y1) * 0.5, zz), (0.28, h - 1.2, 0.3), facade, 0.03)


def _quay_and_podium(objs, prefix, conc, facade, glass, emit, rnd, podium_scale=1.0, style=0):
    # quay core collider: x +-28, y -3.5..5.5, z +-55.5, center local (0,1,0)
    ubox(objs, prefix + " quay core", (0.0, 1.0, 0.0), (56.0, 9.0, 111.0), conc, 0.4)
    # quay expansion joints / edge barriers / buoy fenders flush within bounds
    for sgn in (-1, 1):
        ubox(objs, prefix + " quay edge rail", (sgn * 27.65, 5.2, 0.0), (0.65, 0.62, 110.2), conc, 0.06)
        for k in range(4):
            zz = -42.0 + k * 28.0
            ucyl(objs, prefix + " quay bollard", (sgn * 26.3, 5.85, zz), 0.45, 0.7, conc, axis='Y', verts=8, do_smooth=False)
            ubox(objs, prefix + " quay fender", (sgn * 27.82, -1.6, zz + 7.0), (0.36, 3.6, 6.2), conc, 0.15)
        # sea wall stripe / expansion joints
        ubox(objs, prefix + " quay joint", (sgn * 13.0, 5.46, 0.0), (0.35, 0.12, 110.0), conc, 0.0)
    ubox(objs, prefix + " quay joint center", (0.0, 5.47, 0.0), (0.4, 0.1, 110.2), conc, 0.0)
    # waterfront lamp standards on the quay (inside x/y? lights above 5.5 extend skyline slightly -> within x+-28,z+-55 so fine; we keep y <= 10)
    for k in range(5):
        zz = -46.0 + k * 23.0
        for sgn in (-1, 1):
            xx = sgn * 26.8
            urod(objs, prefix + " quay lamp post", (xx, 5.5, zz), (xx, 9.2, zz), 0.13, conc, verts=6)
            ubox(objs, prefix + " quay lamp head", (xx - sgn * 0.55, 9.25, zz), (1.25, 0.3, 0.72), conc, 0.06)
            ubox(objs, prefix + " quay lamp glow", (xx - sgn * 0.55, 9.08, zz), (0.95, 0.14, 0.48), emit, 0.03)
    # podium retail blocks on the quay around the tower (within x +-27, z +-54, remaining under tower height/bounds)
    if podium_scale > 0:
        for sgn in (-1, 1):
            zc = sgn * 39.0
            # low retail strip running along z on the outer quay edge, height 5.5..~11
            ubox(objs, prefix + " retail podium", (sgn * 20.2, 8.1, zc), (11.0, 5.2 * podium_scale, 27.0), facade, 0.2)
            ubox(objs, prefix + " retail canopy", (sgn * 20.2, 10.41 + (5.2 * podium_scale - 5.2) * 0.5, zc - sgn * 1.0),
                 (12.2, 0.42, 29.0), conc, 0.1)
            for k in range(5):
                ubox(objs, prefix + " retail lit window", (sgn * 14.66, 8.2, zc - 10.5 + k * 5.2), (0.26, 2.1, 3.6), emit if k % 3 else glass, 0.04)
            for k in range(4):
                ubox(objs, prefix + " retail mall window", (sgn * 17.0 + (k % 2) * 5.5, 8.1, zc - sgn * 13.55),
                     (3.8, 2.25, 0.22), emit if k % 2 == 0 else glass, 0.04)
            # corner plaza entrance / steps near tower podium
            ubox(objs, prefix + " plaza entrance canopy", (sgn * 23.0, 7.4, 0.0), (7.8, 0.55, 14.0), facade, 0.15)
            for k in range(3):
                urod(objs, prefix + " canopy mast", (sgn * (20.0 + k * 3.0), 5.5, -5.5 + k * 5.5), (sgn * (20.0 + k * 3.0), 7.3, -5.5 + k * 5.5), 0.12, conc, verts=5)
            ubox(objs, prefix + " plaza glow", (sgn * 23.0, 7.1, 0.0), (6.4, 0.18, 10.5), emit, 0.04)


def _rooftop_kit(objs, prefix, cx, cz, y, w, d, conc, facade, emit, rnd, top_y, spire=True):
    # mechanical penthouse / antenna / beacons; final top reaches exact height top_y
    ubox(objs, prefix + " rooftop mechanical", (cx - w * 0.12, y + 0.8, cz + d * 0.10), (w * 0.46, 1.6, d * 0.44), facade, 0.18)
    ubox(objs, prefix + " rooftop AC bank", (cx + w * 0.28, y + 0.65, cz - d * 0.22), (w * 0.28, 1.3, d * 0.26), conc, 0.14)
    ucyl(objs, prefix + " rooftop water tank", (cx + w * 0.22, y + 1.15, cz + d * 0.2), min(w, d) * 0.12, 1.5, facade, axis='Y', verts=8, do_smooth=False)
    ucyl(objs, prefix + " rooftop dish", (cx - w * 0.28, y + 1.25, cz - d * 0.2), min(w, d) * 0.12, 0.5, conc, axis='Z', verts=10, do_smooth=False)
    if spire:
        # tall mast / spire exactly reaching top_y (hero tower / clusters)
        mast_h = max(1.5, top_y - y - 1.6)
        urod(objs, prefix + " rooftop spire", (cx, y + 0.4, cz), (cx, top_y, cz), max(0.25, min(w, d) * 0.035), facade, verts=6, radius2=0.16)
        ubox(objs, prefix + " spire tip", (cx, top_y - 0.2, cz), (max(0.35, min(w, d) * 0.045), 0.4, max(0.35, min(w, d) * 0.045)), facade, 0.05)
        ucyl(objs, prefix + " rooftop beacon", (cx, y + 1.75, cz), 0.45, 0.42, emit, axis='Y', verts=8, do_smooth=False)
        # twin short antenna masts
        for sgn in (-1, 1):
            urod(objs, prefix + " antenna mast", (cx + sgn * w * 0.34, y + 0.3, cz + d * 0.30), (cx + sgn * w * 0.34, min(top_y - 0.2, y + 4.2), cz + d * 0.30), 0.12, facade, verts=5, radius2=0.04)
    else:
        # low crown finishing exactly at top_y (top slab + signs/antennas)
        ubox(objs, prefix + " rooftop crown", (cx, top_y - 0.45, cz), (w * 0.92, 0.9, d * 0.92), facade, 0.12)
        ubox(objs, prefix + " rooftop crown glow", (cx, top_y - 0.46, cz - d * 0.46 - 0.03), (w * 0.55, 0.42, 0.14), emit, 0.03)


def build_skyline_district(objs, M, key):
    conc, facade, glass, emit = M["Megapolis_Concrete"], M["Megapolis_Facade"], M["Megapolis_Glass"], M["Megapolis_Emit_Warm"]
    rnd = random.Random(sum(ord(c) for c in key) * 13 + 2670)
    H = {"DowntownHeroTower": 144.0, "SkylineCluster1": 106.0, "SkylineCluster3": 106.0, "SkylineCluster4": 50.0, "SkylineCluster5": 50.0}[key]
    _quay_and_podium(objs, key, conc, facade, glass, emit, rnd, podium_scale=1.0, style=0)
    if key == "DowntownHeroTower":
        _tier(objs, "Hero L0", 0, 0, 0.0, 58.0, 39.0, 35.0, glass, facade, emit, rnd)
        _tier(objs, "Hero L1", 0, 0, 58.0, 98.0, 31.0, 28.0, glass, facade, emit, rnd)
        _tier(objs, "Hero L2", 0, 0, 98.0, 126.0, 24.0, 21.5, glass, facade, emit, rnd)
        _tier(objs, "Hero L3", 0, 0, 126.0, 137.0, 15.0, 13.0, glass, facade, emit, rnd)
        # art-deco vertical fins on the lower/mid tower corners and crown shoulders
        for sgn in (-1, 1):
            ubox(objs, "Hero corner fin", (sgn * 18.9, 30.0, -16.4), (1.1, 58.0, 1.0), conc, 0.08)
            ubox(objs, "Hero corner fin", (sgn * 18.9, 30.0, 16.4), (1.1, 58.0, 1.0), conc, 0.08)
            ubox(objs, "Hero upper fin", (sgn * 11.4, 116.0, 0.0), (1.2, 22.0, 11.0), facade, 0.1)
        _rooftop_kit(objs, "Hero", 0, 0, 137.0, 15.0, 13.0, conc, facade, emit, rnd, 144.0, spire=True)
        # crown antenna collar ensures exact y=144 and beacon ring
        ucyl(objs, "Hero crown beacon halo", (0, 137.4, 0), 1.35, 0.4, emit, axis='Y', verts=10, do_smooth=False)
    elif key == "SkylineCluster1":
        _tier(objs, "C1 L0", 0, 0, 0.0, 48.0, 39.0, 35.0, glass, facade, emit, rnd)
        _tier(objs, "C1 L1", 0, 0, 48.0, 82.0, 33.0, 27.0, glass, facade, emit, rnd)
        _tier(objs, "C1 L2", 0, 0, 82.0, 98.0, 25.0, 21.0, glass, facade, emit, rnd)
        # horizontal sky-lobby skybridge band at y 46-48 across facade (inside tower AABB)
        ubox(objs, "C1 sky lobby band", (0.0, 46.8, -18.2), (30.0, 2.4, 1.2), facade, 0.12)
        ubox(objs, "C1 sky lobby glow", (0.0, 46.8, -18.82), (27.0, 1.35, 0.16), emit, 0.04)
        _rooftop_kit(objs, "C1", 0, 0, 98.0, 25.0, 21.0, conc, facade, emit, rnd, 106.0, spire=True)
    elif key == "SkylineCluster3":
        _tier(objs, "C3 L0", 0, 0, 0.0, 38.0, 39.0, 35.0, glass, facade, emit, rnd)
        _tier(objs, "C3 L1", 2.0, 1.0, 38.0, 66.0, 35.0, 30.0, glass, facade, emit, rnd)
        _tier(objs, "C3 L2", -1.0, -1.0, 66.0, 88.0, 29.0, 24.0, glass, facade, emit, rnd)
        _tier(objs, "C3 L3", 0.0, 0.0, 88.0, 99.0, 20.0, 17.0, glass, facade, emit, rnd)
        # slanted crown shards / sign frame
        for k in range(3):
            ubox(objs, "C3 ziggurat cap", (0.0, 99.5 + k * 1.5, 0.0), (17.0 - k * 4.0, 1.3, 14.0 - k * 3.2), facade, 0.1)
        _rooftop_kit(objs, "C3", 0, 0, 99.0, 14.0, 12.0, conc, facade, emit, rnd, 106.0, spire=True)
    elif key == "SkylineCluster4":
        _tier(objs, "C4 L0", 0, 0, 0.0, 18.0, 39.0, 35.0, glass, facade, emit, rnd)
        _tier(objs, "C4 L1", 0, 0, 18.0, 33.0, 35.0, 29.0, glass, facade, emit, rnd)
        _tier(objs, "C4 L2", 0, 0, 33.0, 43.0, 28.0, 23.0, glass, facade, emit, rnd)
        # waterfront terrace edge + large setback roof garden glow
        ubox(objs, "C4 terrace fascia", (0.0, 17.6, -18.1), (38.6, 1.4, 1.2), conc, 0.1)
        ubox(objs, "C4 terrace glow", (0.0, 17.6, -18.72), (35.0, 0.55, 0.16), emit, 0.03)
        # rooftop frame reaches exact 50m and supports hotel signage
        ubox(objs, "C4 rooftop sign frame", (0.0, 46.5, -10.5), (23.0, 5.2, 0.7), facade, 0.12)
        ubox(objs, "C4 rooftop sign letters glow", (0.0, 46.4, -10.88), (18.0, 2.5, 0.16), emit, 0.04)
        for sgn in (-1, 1):
            ubox(objs, "C4 roof terrace planter", (sgn * 11.5, 44.2, 7.0), (2.8, 1.6, 7.5), conc, 0.2)
        _rooftop_kit(objs, "C4", 0, 0, 44.0, 20.0, 17.0, conc, facade, emit, rnd, 50.0, spire=False)
    else:  # SkylineCluster5
        _tier(objs, "C5 L0", 0, 0, 0.0, 14.0, 39.0, 35.0, glass, facade, emit, rnd)
        _tier(objs, "C5 L1", -2.0, 0.0, 14.0, 30.0, 34.0, 28.0, glass, facade, emit, rnd)
        _tier(objs, "C5 L2", 2.0, 0.0, 30.0, 42.0, 27.0, 23.0, glass, facade, emit, rnd)
        # glass atrium barrel roof / terminal canopy within 39 x 35 footprint
        ubox(objs, "C5 atrium glass ridge", (0.0, 10.8, 0.0), (18.0, 5.0, 27.0), glass, 0.3)
        for k in range(4):
            ubox(objs, "C5 atrium rib", (-6.0 + k * 4.0, 13.4, 0.0), (0.55, 0.6, 28.2), facade, 0.06)
            ubox(objs, "C5 atrium lit band", (-4.8 + k * 4.0, 9.6, -13.86), (1.5, 2.2, 0.2), emit, 0.04)
        # rooftop control tower / gateway portal arch frame to exact 50m
        ubox(objs, "C5 gateway arch left", (-5.0, 44.5, 1.0), (3.0, 9.0, 4.5), facade, 0.16)
        ubox(objs, "C5 gateway arch right", (5.0, 44.5, 1.0), (3.0, 9.0, 4.5), facade, 0.16)
        ubox(objs, "C5 gateway arch top", (0.0, 48.9, 1.0), (13.4, 2.2, 5.2), facade, 0.18)
        ubox(objs, "C5 gateway glow sign", (0.0, 47.1, -1.82), (8.4, 0.85, 0.2), emit, 0.04)
        _rooftop_kit(objs, "C5", 0, 0, 42.0, 20.0, 16.0, conc, facade, emit, rnd, 50.0, spire=False)


# --------------------------------------------------------------------------- moving hazards: airship + maglev
def build_cargo_airship(objs, M):
    deck, armor, orange, gold = M["Megapolis_DeckSteel"], M["Megapolis_Armor"], M["Megapolis_ContainerOrange"], M["Emit_Gold"]
    rnd = random.Random(5010)
    # envelope long axis X (natural bounds match the legacy Body-local collider union: x -26.5..28, y -11.5..10, z -9.51..9.51)
    rings = [(-26.2, 0.7), (-24.0, 3.6), (-20.5, 6.9), (-14.0, 9.2), (-6.0, 10.0), (3.0, 9.8), (11.0, 8.6),
             (18.0, 6.4), (23.5, 3.8), (26.5, 1.4), (27.9, 0.35)]
    rings_z = [(x, r, r * 0.945) for (x, r) in rings]
    uloft_x(objs, "Airship envelope", rings_z, 14, deck, seed=5011, noise=0.0, cy=0.0, cz=0.0, do_smooth=False)
    # circumferential ribs around the envelope (thin elliptical disc bands slightly proud of the hull, inside natural bounds)
    rib_profile = [(-24.5, 2.8), (-21.0, 6.3), (-16.0, 8.3), (-10.0, 9.4), (-4.0, 9.85), (2.0, 9.65),
                   (8.0, 8.95), (14.0, 7.55), (19.5, 5.35), (23.5, 2.75)]
    for i, (xx, rad) in enumerate(rib_profile):
        rib_rings = [(xx - 0.25, rad, rad * 0.945), (xx + 0.25, rad, rad * 0.945)]
        uloft_x(objs, "Airship envelope rib", rib_rings, 14, armor, seed=5012 + i, noise=0.0, cy=0.0, cz=0.0, do_smooth=False)
    # nose mooring cone + rings (reaches legacy local x max 28.0)
    ucyl(objs, "Airship nose cone", (27.45, 0.0, 0.0), 1.35, 1.1, armor, axis='X', verts=10, radius2=0.22, do_smooth=False)
    # dorsal / ventral longitudinal spine strips
    for k in range(7):
        xx = -22.0 + k * 6.5
        ubox(objs, "Airship spine plate", (xx, 9.35 - abs(xx) * 0.11, 0.0), (4.6, 0.55, 2.4), armor, 0.16)
        ubox(objs, "Airship belly plate", (xx, -9.1 + abs(xx) * 0.105, 0.0), (4.4, 0.5, 2.0), armor, 0.14)
    # side panel seams and advertising stripe
    for sgn in (-1, 1):
        for k in range(6):
            xx = -19.0 + k * 6.4
            ubox(objs, "Airship side band", (xx, 1.4, sgn * (9.2 - abs(xx) * 0.055)), (4.2, 2.0, 0.25), orange if k % 3 == 0 else armor, 0.08)
    # gondola collider local center (0,-9,0), size 17 x 5 x 8 -> x +-8.5, y -11.5..-6.5, z +-4
    ubox(objs, "Airship gondola", (0.0, -9.0, 0.0), (17.0, 5.0, 8.0), armor, 0.35)
    ubox(objs, "Gondola roof fairing", (0.0, -6.35, 0.0), (13.0, 0.3, 5.8), deck, 0.08)
    ubox(objs, "Gondola keel skid", (0.0, -11.42, 0.0), (13.8, 0.16, 3.4), deck, 0.04)
    # warm gondola windows (gold material) in front of the dark gondola face, inside bounds
    for k in range(7):
        xx = -6.6 + k * 2.2
        ubox(objs, "Gondola front window", (xx, -8.45, -4.0 + 0.05), (1.45, 1.35, 0.2), gold, 0.04)
        ubox(objs, "Gondola back window", (xx, -8.45, 4.0 - 0.05), (1.45, 1.35, 0.2), gold if k % 2 else armor, 0.04)
    for sgn in (-1, 1):
        for k in range(4):
            zz = -2.4 + k * 1.6
            ubox(objs, "Gondola side window", (sgn * 8.5 - sgn * 0.05, -8.3, zz), (0.2, 1.2, 1.05), gold if k != 2 else armor, 0.04)
    # engine pods + propellers on outriggers under the envelope (kept inside z +-9.5 and y >= -11.5)
    for sgn in (-1, 1):
        for xx in (-11.0, 7.5):
            urod(objs, "Engine outrigger", (xx, -5.6, sgn * 3.0), (xx, -7.4, sgn * 6.4), 0.24, deck, verts=6)
            ubox(objs, "Airship engine nacelle", (xx, -7.7, sgn * 7.0), (4.6, 1.8, 2.0), armor, 0.22)
            ucyl(objs, "Airship propeller hub", (xx - 2.55, -7.7, sgn * 7.0), 0.38, 0.6, orange, axis='X', verts=8, do_smooth=False)
            for k in range(3):
                a = TAU * k / 3 + 0.4
                ubox(objs, "Airship propeller blade", (xx - 2.72, -7.7 + math.cos(a) * 1.08, sgn * 7.0 + math.sin(a) * 1.08),
                     (0.14, 0.5, 2.1), deck, 0.04, rot_u=(math.degrees(a), 0, 0))
    # ---- orange tail solid collider local center (-23,0,0), size 7 x 13 x 6 (x -26.5..-19.5, y -6.5..6.5, z +-3)
    ubox(objs, "Orange tail envelope", (-23.0, 0.0, 0.0), (7.0, 13.0, 6.0), orange, 0.45)
    # tail fins (vertical & horizontal stabilizers) around the tail, kept inside natural union bounds x >= -26.5, |z| <= 9.5, |y| <= 10
    ubox(objs, "Upper tail fin", (-23.3, 6.35, 0.0), (5.4, 5.5, 1.0), orange, 0.25, rot_u=(0, 0, 0))
    ubox(objs, "Lower tail fin", (-23.3, -6.35, 0.0), (5.4, 5.5, 1.0), orange, 0.25)
    for sgn in (-1, 1):
        ubox(objs, "Horizontal tail fin", (-23.3, 0.0, sgn * 6.25), (5.4, 1.0, 6.0), orange, 0.25)
    ubox(objs, "Tail fin armor inset", (-23.4, 6.35, 0.0), (3.4, 3.4, 1.24), armor, 0.18)
    ubox(objs, "Tail fin armor inset", (-23.3, 0.0, 6.55), (3.4, 0.4, 3.8), armor, 0.12)
    # tail lamp (gold) on the tail rear face, inside x/-26.5 bound and visible
    ubox(objs, "Airship tail lamp", (-26.02, 1.6, 0.0), (0.42, 2.6, 2.2), gold, 0.12)
    ubox(objs, "Airship tail lamp upper", (-26.35, 5.5, 0.0), (0.25, 1.0, 1.2), gold, 0.06)
    # navigation/warning lamps along the sides + belly (gold)
    for k in range(4):
        ubox(objs, "Airship warning lamp", (-15.0 + k * 9.0, 4.2 - abs(-15.0 + k * 9.0) * 0.06, -8.8 + abs(-15.0 + k * 9.0) * 0.06),
             (1.0, 0.55, 0.35), gold, 0.05)
    ubox(objs, "Airship gondola marker light", (0.0, -8.2, -4.12), (2.2, 0.35, 0.2), gold, 0.04)


def build_maglev_train(objs, M):
    deck, orange, cool, gold = M["Megapolis_DeckSteel"], M["Megapolis_ContainerOrange"], M["Megapolis_Emit_Cool"], M["Emit_Gold"]
    rnd = random.Random(5540)
    # 5-car maglev consist covering the legacy 50 m train car envelope + orange driving cab at local x 21..29
    car_len = 8.64
    gap = 0.7
    starts = [-25.0 + i * (car_len + gap) for i in range(5)]
    for i, x0 in enumerate(starts):
        xc = x0 + car_len * 0.5
        # body shell inset from collider bounds; roof/underframe/skirt panels restore exact y/z extents
        ubox(objs, f"Maglev car {i + 1} shell", (xc, 0.0, 0.0), (car_len, 8.5, 8.2), deck, 0.28)
        ubox(objs, f"Maglev car {i + 1} roof spine", (xc, 4.38, 0.0), (car_len - 0.35, 0.24, 6.8), deck, 0.08)
        ubox(objs, f"Maglev car {i + 1} underframe", (xc, -4.38, 0.0), (car_len - 0.25, 0.24, 8.6), deck, 0.06)
        ubox(objs, f"Maglev car {i + 1} roof equipment", (xc, 4.26, 0.0) if False else (xc, 4.35, 0.0), (car_len * 0.55, 0.3, 4.8), deck, 0.08)
        for sgn in (-1, 1):
            # side sill/roof rub rails exact z extents +-4.5
            ubox(objs, "Maglev side sill", (xc, -3.15, sgn * 4.42), (car_len - 0.15, 0.42, 0.16), deck, 0.04)
            ubox(objs, "Maglev roof rail", (xc, 3.65, sgn * 4.42), (car_len - 0.15, 0.36, 0.16), deck, 0.04)
            # window strip (cyan) in front of core side face (core half z 4.1; strip outer 4.5, visible)
            ubox(objs, "Maglev window strip", (xc, 0.7, sgn * 4.38), (car_len * 0.68, 1.45, 0.24), cool, 0.06)
            # orange speed stripe
            ubox(objs, "Maglev orange speed stripe", (xc, -0.9, sgn * 4.38), (car_len * 0.84, 0.55, 0.2), orange, 0.04)
            # doors / seams
            for dx in (-car_len * 0.26, car_len * 0.26):
                ubox(objs, "Maglev door seam", (xc + dx, -0.2, sgn * 4.44), (0.14, 5.7, 0.12), deck, 0.0)
            # bogie/skirt blocks
            for dx in (-car_len * 0.28, car_len * 0.28):
                ubox(objs, "Maglev skirt block", (xc + dx, -4.1, sgn * 3.7), (1.9, 0.72, 1.3), deck, 0.08)
        # roof ribs / antenna + center roof light strip
        for k in range(3):
            ubox(objs, "Maglev roof rib", (xc - 2.7 + k * 2.7, 4.43, 0.0), (0.35, 0.14, 7.4), orange if i == 2 else deck, 0.02)
        ubox(objs, "Maglev roof running light", (xc, 4.44, -4.2), (car_len * 0.28, 0.12, 0.42), cool, 0.02)
        # inter-car gangway connectors filling the gaps
        if i < 4:
            ubox(objs, "Maglev gangway connector", (x0 + car_len + gap * 0.5, 0.0, 0.0), (gap + 0.35, 7.1, 6.3), deck, 0.18)
            ubox(objs, "Maglev gangway window", (x0 + car_len + gap * 0.5, 0.7, -3.22), (gap * 0.5, 1.3, 0.2), cool, 0.03)
    # ---- orange driving cab collider local center (25,-1,0), size 8 x 7 x 8 (x 21..29, y -4.5..2.5, z +-4)
    ubox(objs, "Orange driving cab", (25.0, -1.0, 0.0), (8.0, 7.0, 8.0), orange, 0.4)
    ubox(objs, "Driving cab roof equipment", (24.4, 2.36, 0.0), (4.6, 0.26, 5.0), deck, 0.08)
    # streamlined nose & lower skirt reach exact cab bounds y -4.5..2.5, z +-4
    ubox(objs, "Driving cab nose bumper", (28.5, -3.25, 0.0), (1.0, 2.45, 7.7), orange, 0.22)
    ubox(objs, "Driving cab underframe", (25.0, -4.38, 0.0), (7.7, 0.24, 7.7), deck, 0.08)
    # windshield (cyan) at the front x=29 face, kept within x<=29
    ubox(objs, "Driving cab windshield", (28.94, 0.35, 0.0), (0.16, 2.5, 5.9), cool, 0.06)
    ubox(objs, "Driving cab windshield mullion", (28.99, 0.35, 0.0), (0.12, 2.7, 0.32), orange, 0.02)
    # side cab windows + orange stripes
    for sgn in (-1, 1):
        ubox(objs, "Driving cab side window", (26.2, 0.4, sgn * 3.94), (2.5, 1.55, 0.22), cool, 0.05)
        ubox(objs, "Driving cab side stripe", (24.6, -1.9, sgn * 3.94), (5.8, 0.6, 0.2), deck, 0.04)
    # headlights (gold) at the nose front face, inside x bound 29
    for sz in (-2.6, 2.6):
        ubox(objs, "Maglev headlight", (28.93, -1.55, sz), (0.16, 1.1, 1.25), gold, 0.08)
    ubox(objs, "Maglev nose gold bar", (28.93, 0.35, 0.0), (0.12, 0.28, 4.4), gold, 0.03)
    # under-cab warning beacons along the train underside / sides (gold)
    for k in range(4):
        ubox(objs, "Maglev side marker", (-19.0 + k * 11.0, 3.35, -4.44), (1.1, 0.45, 0.2), gold, 0.04)
        ubox(objs, "Maglev side marker", (-19.0 + k * 11.0, 3.35, 4.44), (1.1, 0.45, 0.2), gold, 0.04)


# --------------------------------------------------------------------------- city backdrop + launch environment kit
def build_city_quay(objs, M):
    conc, steel, warm = M["Megapolis_Concrete"], M["Megapolis_DeckSteel"], M["Megapolis_Emit_Warm"]
    # local origin at legacy quay center (x,0,z); covers 99 x 13 x 104 core, plus deck lamps/rail up to y 9.5
    ubox(objs, "City quay core", (0.0, -0.2, 0.0), (99.0, 12.6, 104.0), conc, 0.5)
    ubox(objs, "City quay deck slab", (0.0, 6.4, 0.0), (99.0, 0.2, 104.0), conc, 0.04)
    # quay steel fender edges / sea wall trim / expansion joints
    for sgn in (-1, 1):
        ubox(objs, "Quay seawall trim", (sgn * 49.2, -0.8, 0.0), (0.5, 9.0, 104.0), steel, 0.08)
        ubox(objs, "Quay edge barrier", (sgn * 48.7, 7.0, 0.0), (0.45, 0.85, 102.0), steel, 0.05)
        for k in range(4):
            zz = -39.0 + k * 26.0
            ucyl(objs, "Quay mooring bollard", (sgn * 47.7, 7.05, zz), 0.65, 0.9, steel, axis='Y', verts=8, do_smooth=False)
    # road markings / expansion joints on top surface (thin boxes, within x/z)
    for k in range(3):
        zz = -34.0 + k * 34.0
        ubox(objs, "Quay deck expansion joint", (0.0, 6.52, zz), (96.5, 0.08, 0.42), steel, 0.0)
        ubox(objs, "Quay road lane stripe", (0.0, 6.52, zz + 4.0), (94.0, 0.07, 0.24), warm if k == 1 else steel, 0.0)
    for xx in (-30.0, 0.0, 30.0):
        ubox(objs, "Quay road dashed stripe", (xx, 6.52, 0.0), (0.55, 0.07, 96.0), steel, 0.0)
    # perimeter street lamps + warm glowing lamp heads (max y 9.5, within x/z)
    for k in range(4):
        zz = -42.0 + k * 28.0
        for sgn in (-1, 1):
            xx = sgn * 45.8
            urod(objs, "Quay street lamp post", (xx, 6.5, zz), (xx, 9.3, zz), 0.2, steel, verts=6)
            ubox(objs, "Quay street lamp arm", (xx - sgn * 0.9, 9.28, zz), (2.0, 0.26, 0.6), steel, 0.06)
            ubox(objs, "Quay street lamp glow", (xx - sgn * 0.9, 9.08, zz), (1.5, 0.16, 0.42), warm, 0.03)
    # floating walkway / pier edge steps + service cabinets
    for k in range(3):
        ubox(objs, "Quay service cabinet", (-35.0 + k * 35.0, 7.2, 45.0), (3.2, 1.4, 2.2), steel, 0.15)


def build_city_tower(objs, M, variant):
    facade, glass, conc, warm = M["Megapolis_Facade"], M["Megapolis_Glass"], M["Megapolis_Concrete"], M["Megapolis_Emit_Warm"]
    rnd = random.Random(1500 + variant * 77)
    # normalized 23 x 100 x 22 envelope: lower tier reaches full AABB extents; upper tiers setback; roof mast exact y=100
    _tier(objs, f"Tower{variant} L0", 0.0, 0.0, 0.0, 38.0, 23.0, 22.0, glass, facade, warm, rnd)
    if variant == 0:
        _tier(objs, "TowerA L1", 0.0, 0.0, 38.0, 66.0, 20.0, 18.5, glass, facade, warm, rnd)
        _tier(objs, "TowerA L2", 0.0, 0.0, 66.0, 84.0, 15.5, 14.0, glass, facade, warm, rnd)
        _tier(objs, "TowerA L3", 0.0, 0.0, 84.0, 93.0, 9.5, 8.5, glass, facade, warm, rnd)
        ucyl(objs, "TowerA roof tank", (-3.0, 92.0, 2.0), 1.8, 2.2, facade, axis='Y', verts=8, do_smooth=False)
        # thin mast reaches exact y=100
        urod(objs, "TowerA mast", (0.0, 92.8, 0.0), (0.0, 99.9, 0.0), 0.42, facade, verts=6, radius2=0.14)
        ubox(objs, "TowerA mast tip", (0.0, 99.86, 0.0), (0.5, 0.28, 0.5), facade, 0.04)
        ucyl(objs, "TowerA beacon", (0.0, 94.3, 0.0), 0.52, 0.45, warm, axis='Y', verts=8, do_smooth=False)
    else:
        _tier(objs, "TowerB L1", 0.0, 0.0, 38.0, 58.0, 21.0, 19.0, glass, facade, warm, rnd)
        _tier(objs, "TowerB L2", 0.0, 0.0, 58.0, 78.0, 17.0, 15.5, glass, facade, warm, rnd)
        _tier(objs, "TowerB L3", 0.0, 0.0, 78.0, 90.0, 12.0, 11.0, glass, facade, warm, rnd)
        # crown frame with twin masts reaching exact 100
        ubox(objs, "TowerB crown frame", (0.0, 92.0, 0.0), (10.0, 4.0, 9.0), facade, 0.25)
        for sx in (-3.6, 3.6):
            urod(objs, "TowerB crown mast", (sx, 93.8, 0.0), (sx, 99.9, 0.0), 0.34, facade, verts=6, radius2=0.1)
            ubox(objs, "TowerB mast tip", (sx, 99.86, 0.0), (0.42, 0.28, 0.42), facade, 0.04)
        ubox(objs, "TowerB crown light bar", (0.0, 94.2, -4.55), (8.2, 0.7, 0.22), warm, 0.04)
        ucyl(objs, "TowerB beacon", (0.0, 94.6, 0.0), 0.6, 0.5, warm, axis='Y', verts=8, do_smooth=False)


def build_city_launch_operations(objs, M):
    conc, armor, glass, warm = M["Megapolis_Concrete"], M["Megapolis_Armor"], M["Megapolis_Glass"], M["Megapolis_Emit_Warm"]
    # exact box 18 x 7 x 13 around local origin (collider center)
    ubox(objs, "City operations core", (0.0, 0.0, 0.0), (18.0, 7.0, 13.0), conc, 0.32)
    # steel/glass control frontage + city port signage
    ubox(objs, "City ops roof cornice", (0.0, 3.05, -6.05), (18.0, 0.9, 0.9), armor, 0.16)
    ubox(objs, "City ops roof plant", (-1.0, 3.26, 0.2), (12.6, 0.48, 10.6), armor, 0.16, rot_u=(0, 0, 0.5))
    ubox(objs, "City ops roof sign frame", (0.0, 2.65, -6.34), (17.6, 1.3, 0.32), armor, 0.08)
    ubox(objs, "City ops roof sign glow", (0.0, 2.65, -6.52), (9.5, 0.7, 0.08), warm, 0.03)
    # cargo roller door + glass frontage bays + warm interior lights
    ubox(objs, "City cargo door frame", (0.0, -0.9, -6.43), (5.7, 4.7, 0.16), armor, 0.1)
    ubox(objs, "City cargo roller door", (0.0, -0.9, -6.5), (4.9, 4.05, 0.14), conc, 0.06)
    for k in range(6):
        ubox(objs, "City door slat", (0.0, -2.4 + k * 0.6, -6.58), (4.75, 0.16, 0.06), glass, 0.0)
    ubox(objs, "City cargo door warm stripe", (0.0, 0.1, -6.6), (4.5, 0.28, 0.08), warm, 0.0)
    for side in (-1, 1):
        ubox(objs, "City ops window frame", (side * 5.6, 0.34, -6.46), (4.75, 2.0, 0.1), armor, 0.08)
        ubox(objs, "City ops glass", (side * 5.6, 0.34, -6.53), (4.15, 1.5, 0.08), glass, 0.04)
        ubox(objs, "City ops warm interior", (side * 5.6, 0.25, -6.58), (3.9, 0.45, 0.06), warm, 0.02)
        ubox(objs, "City ops window mullion", (side * 5.6, 0.34, -6.59), (0.18, 1.55, 0.06), armor, 0.0)
        for k in range(3):
            ubox(objs, "City ops facade fin", (side * 8.55, 0.2, -5.4 + k * 2.6), (0.6, 5.3, 1.15), armor, 0.12)
        ubox(objs, "City ops side glass band", (side * 9.0 - side * 0.05, 1.55, 0.2), (0.14, 1.7, 8.8), warm, 0.03)
        ubox(objs, "City ops side glass frame", (side * 8.96, 1.55, 0.2), (0.2, 2.05, 9.4), armor, 0.05)
        ucyl(objs, "City ops floodlight", (side * 8.6, 2.45, -6.2), 0.38, 0.5, warm, axis='Z', verts=8, do_smooth=False)
        urod(objs, "City ops downpipe", (side * 8.72, 2.9, 5.6), (side * 8.72, -2.9, 5.6), 0.15, armor, verts=6)
    # gantry/launch-pad ridge hooks on roof (inside top y3.5)
    for k, (xx, zz, sx, sz) in enumerate([(-5.2, 3.0, 3.0, 2.8), (1.2, 3.6, 2.6, 3.0), (5.8, 1.6, 2.2, 2.4), (-6.2, -2.0, 2.4, 2.2)]):
        ubox(objs, "City roof HVAC", (xx, 3.14, zz), (sx, 0.62, sz), armor, 0.10)
        ucyl(objs, "City roof exhaust", (xx, 3.3, zz), min(sx, sz) * 0.26, 0.36, conc, axis='Y', verts=8, do_smooth=False)
    for k in range(3):
        urod(objs, "City roof antenna", (7.2, 3.1, -3.2 - k * 0.55), (7.2, 3.46, -3.55 - k * 0.62), 0.06, armor, verts=5)
    # rear bulkhead / service bays / roof gantry crane
    ubox(objs, "City rear bulkhead", (0.0, -0.9, 6.28), (15.8, 4.9, 0.42), armor, 0.14)
    ubox(objs, "City rear service door", (4.7, -1.4, 6.44), (2.4, 3.6, 0.16), conc, 0.08)
    ubox(objs, "City rear door glow", (4.7, -0.6, 6.56), (1.4, 0.45, 0.08), warm, 0.02)
    ubox(objs, "City roof gantry beam", (-2.0, 3.05, -6.15), (10.0, 0.55, 0.5), armor, 0.08)
    ubox(objs, "City roof gantry hoist", (2.6, 2.65, -6.15), (1.0, 0.8, 0.5), warm, 0.06)
    # hazard barriers and bollards at ground (within x/y)
    for sx in (-2.6, 2.6):
        ucyl(objs, "City door bollard", (sx, -2.9, -6.42), 0.35, 1.2, armor, axis='Y', verts=7, do_smooth=False)
    for k in range(4):
        ubox(objs, "City roof vent tip", (-7.6 + k * 4.0, 2.35, -6.38), (0.5, 0.42, 0.5), warm if k % 2 == 0 else armor, 0.04)


def build_city_radar_array(objs, M):
    deck, conc, cool, glass = M["Megapolis_DeckSteel"], M["Megapolis_Concrete"], M["Megapolis_Emit_Cool"], M["Megapolis_Glass"]
    # local origin = pedestal collider center; exact pedestal box 3.5 x 9.6 x 3.5
    ubox(objs, "City radar pedestal core", (0.0, 0.0, 0.0), (3.5, 9.6, 3.5), conc, 0.25)
    for sx in (-1, 1):
        for sz in (-1, 1):
            ubox(objs, "City radar corner pier", (sx * 1.52, -0.3, sz * 1.52), (0.92, 7.8, 0.92), deck, 0.12)
            ubox(objs, "City radar footing", (sx * 1.42, -4.35, sz * 1.42), (1.28, 0.9, 1.28), deck, 0.1)
    for k in range(4):
        ubox(objs, "City radar band", (0.0, -3.2 + k * 2.1, -1.74), (3.25, 0.48, 0.2), deck, 0.04)
        ubox(objs, "City radar band side", (-1.74, -3.2 + k * 2.1, 0.0), (0.2, 0.48, 3.05), deck, 0.04)
    ubox(objs, "City radar elevator door", (0.0, -2.2, -1.78), (1.28, 2.6, 0.12), glass, 0.06)
    ubox(objs, "City radar cyan bar", (0.0, 3.05, -1.82), (2.2, 0.32, 0.12), cool, 0.04)
    for k in range(6):
        urod(objs, "City radar ladder rung", (-0.55, -1.8 + k * 0.6, 1.82), (0.55, -1.8 + k * 0.6, 1.82), 0.055, deck, verts=5)
    # swivel turret + dish + cyan beacon assembly above pedestal
    ucyl(objs, "City turret ring", (0.0, 5.15, 0.0), 1.65, 0.7, deck, axis='Y', verts=12, do_smooth=False)
    ubox(objs, "City turret yoke", (0.0, 5.9, 0.0), (1.2, 1.1, 2.3), deck, 0.12)
    ucyl(objs, "City radar dish", (0.0, 7.2, -0.8), 3.2, 1.4, conc, axis='Z', verts=16, radius2=0.95, do_smooth=True)
    urod(objs, "City radar feed arm", (0.0, 7.2, -1.4), (0.0, 7.2, -3.3), 0.14, deck, verts=7)
    ucyl(objs, "City radar feed receiver", (0.0, 7.2, -3.35), 0.38, 0.45, deck, axis='Z', verts=8, do_smooth=False)
    for k in range(4):
        a = TAU * k / 4 + 0.4
        urod(objs, "City dish strut", (math.cos(a) * 1.6, 5.4 + math.sin(a) * 0.7, math.sin(a) * 1.6),
             (0.0, 7.2, -1.2), 0.09, deck, verts=5)
    urod(objs, "City dish brace", (-2.4, 6.9, 0.6), (2.4, 6.9, 0.6), 0.12, deck, verts=5)
    ucyl(objs, "City radar cyan beacon", (0.0, 8.95, 0.0), 0.42, 0.6, cool, axis='Y', verts=8, do_smooth=False)
    ucyl(objs, "City radar cyan halo", (0.0, 8.95, 0.0), 0.85, 0.26, cool, axis='Y', verts=12, do_smooth=False)
    urod(objs, "City radar antenna whip", (0.0, 5.1, 1.2), (0.0, 10.8, 1.2), 0.06, deck, verts=5, radius2=0.025)
    ubox(objs, "City dish rim", (0.0, 6.6, 0.35), (3.6, 0.45, 0.7), deck, 0.16)
    ubox(objs, "City pedestal conduit", (1.55, 1.4, -1.0), (0.38, 4.6, 0.5), deck, 0.08)


def build_city_lookout_tower(objs, M):
    armor, steel, glass, cool = M["Megapolis_Armor"], M["Megapolis_DeckSteel"], M["Megapolis_Glass"], M["Megapolis_Emit_Cool"]
    # local origin = legacy Lookout cabin collider center (5.2 x 2.5 x 5.2 around origin)
    ubox(objs, "City lookout cabin core", (0.0, 0.0, 0.0), (4.95, 2.3, 4.9), glass, 0.16)
    # corner armor frames reaching full collider extents
    for sx in (-1, 1):
        for sz in (-1, 1):
            ubox(objs, "City lookout corner post", (sx * 2.35, 0.0, sz * 2.35), (0.5, 2.46, 0.5), armor, 0.05)
    ubox(objs, "City lookout roof slab", (0.0, 1.28, 0.0), (5.95, 0.34, 5.95), armor, 0.12)
    ubox(objs, "City lookout roof solar cap", (0.0, 1.58, -0.2), (5.5, 0.34, 5.2), glass, 0.18, rot_u=(0, 0, 0.8))
    ubox(objs, "City lookout roof rim", (0.0, 1.45, -2.98), (6.0, 0.38, 0.22), armor, 0.04)
    # front warm/cyan control window and side glass strips
    ubox(objs, "City lookout front frame", (0.0, 0.28, -2.55), (4.65, 1.4, 0.24), steel, 0.06)
    ubox(objs, "City lookout front cyan glass", (0.0, 0.28, -2.66), (4.1, 1.0, 0.12), cool, 0.03)
    for xx in (-1.35, 0.0, 1.35):
        ubox(objs, "City lookout mullion", (xx, 0.28, -2.72), (0.14, 1.05, 0.08), armor, 0.0)
    for side in (-1, 1):
        ubox(objs, "City lookout side frame", (side * 2.54, 0.32, 0.25), (0.16, 1.15, 2.35), steel, 0.05)
        ubox(objs, "City lookout side glass", (side * 2.62, 0.32, 0.25), (0.08, 0.8, 1.85), cool, 0.02)
        ubox(objs, "City lookout side plate", (side * 2.55, -0.35, -1.9), (0.22, 1.5, 0.9), armor, 0.04)
    ubox(objs, "City lookout door", (0.0, -0.2, 2.52), (1.15, 1.95, 0.16), steel, 0.05)
    ubox(objs, "City lookout deck", (0.0, -1.25, 0.0), (6.4, 0.35, 6.4), steel, 0.10)
    for side in (-1, 1):
        for k in range(5):
            xx = -3.0 + k * 1.5
            urod(objs, "City lookout rail post", (xx, -1.08, side * 3.1), (xx, -0.2, side * 3.1), 0.065, armor, verts=5)
        urod(objs, "City lookout rail top", (-3.05, -0.18, side * 3.1), (3.05, -0.18, side * 3.1), 0.08, armor, verts=5)
        urod(objs, "City lookout rail mid", (-3.05, -0.65, side * 3.1), (3.05, -0.65, side * 3.1), 0.06, armor, verts=5)
    # gantry-style lattice tower legs down to local y=-27
    leg_top, leg_bot = -1.25, -27.0
    for sx in (-1, 1):
        for sz in (-1, 1):
            p_top = (sx * 2.35, leg_top, sz * 2.35)
            p_bot = (sx * 3.1, leg_bot, sz * 3.1)
            urod(objs, "City tower leg", p_top, p_bot, 0.23, steel, verts=8)
            for k in range(5):
                t = 0.08 + k * 0.2
                p = Vector(p_top).lerp(Vector(p_bot), t)
                ubox(objs, "City tower gusset", tuple(p), (0.64, 0.48, 0.64), armor, 0.06)
            ubox(objs, "City tower footing", (sx * 3.1, leg_bot + 0.45, sz * 3.1), (1.35, 0.9, 1.35), steel, 0.18)
    for lv in range(5):
        y = leg_top - 2.4 - lv * 5.1
        t = (leg_top - y) / (leg_top - leg_bot)
        half = 2.35 + (3.1 - 2.35) * t
        for sgn in (-1, 1):
            urod(objs, "City tower ring beam", (-half, y, sgn * half), (half, y, sgn * half), 0.13, steel, verts=6)
            urod(objs, "City tower ring beam", (sgn * half, y, -half), (sgn * half, y, half), 0.13, steel, verts=6)
        if lv < 4:
            y2 = y - 5.1
            t2 = (leg_top - y2) / (leg_top - leg_bot)
            half2 = 2.35 + (3.1 - 2.35) * t2
            for sgn in (-1, 1):
                urod(objs, "City tower X brace", (-half, y, sgn * half), (half2, y2, sgn * half2), 0.085, steel, verts=5)
                urod(objs, "City tower X brace", (half, y, sgn * half), (-half2, y2, sgn * half2), 0.085, steel, verts=5)
                urod(objs, "City tower side X brace", (sgn * half, y, -half), (sgn * half2, y2, half2), 0.085, steel, verts=5)
                urod(objs, "City tower side X brace", (sgn * half, y, half), (sgn * half2, y2, -half2), 0.085, steel, verts=5)
    for sx in (-0.45, 0.45):
        urod(objs, "City tower ladder rail", (sx, leg_bot + 1.0, -2.5), (sx, leg_top - 0.2, -3.05), 0.07, steel, verts=5)
    for k in range(20):
        t = (k + 0.5) / 20.0
        y = (leg_bot + 1.0) + (leg_top - 0.2 - (leg_bot + 1.0)) * t
        z = -2.5 + (-3.05 + 2.5) * t
        urod(objs, "City tower ladder rung", (-0.45, y, z), (0.45, y, z), 0.045, steel, verts=5)
    # searchlight + cyan beacon + antenna on roof
    ucyl(objs, "City lookout searchlight", (1.9, 1.95, -1.7), 0.42, 0.8, cool, axis='Z', verts=8, do_smooth=False)
    ubox(objs, "City searchlight bracket", (1.9, 1.78, -1.7), (0.65, 0.42, 0.75), armor, 0.06)
    urod(objs, "City lookout antenna", (-2.2, 1.7, 1.9), (-2.2, 4.6, 1.9), 0.075, steel, verts=5, radius2=0.025)
    ubox(objs, "City lookout antenna arm", (-2.2, 3.9, 1.9), (1.2, 0.12, 0.12), steel, 0.02)
    ucyl(objs, "City lookout cyan beacon", (-2.2, 4.72, 1.9), 0.22, 0.3, cool, axis='Y', verts=6, do_smooth=False)


def _city_base_props(objs, M):
    build_base_props(objs, M, "megapolis")


BUILDERS = {
    "megapolis": {
        "CargoDock": lambda o, M: build_cargo_dock(o, M),
        "BridgeDeck_1": lambda o, M: build_bridge_deck(o, M, 0),
        "BridgeDeck_2": lambda o, M: build_bridge_deck(o, M, 1),
        "BridgeDeck_3": lambda o, M: build_bridge_deck(o, M, 2),
        "BridgeDeck_4": lambda o, M: build_bridge_deck(o, M, 3),
        "BridgeDeck_5": lambda o, M: build_bridge_deck(o, M, 4),
        "BridgeDeck_6": lambda o, M: build_bridge_deck(o, M, 5),
        "DowntownHeroTower": lambda o, M: build_skyline_district(o, M, "DowntownHeroTower"),
        "SkylineCluster1": lambda o, M: build_skyline_district(o, M, "SkylineCluster1"),
        "SkylineCluster3": lambda o, M: build_skyline_district(o, M, "SkylineCluster3"),
        "SkylineCluster4": lambda o, M: build_skyline_district(o, M, "SkylineCluster4"),
        "SkylineCluster5": lambda o, M: build_skyline_district(o, M, "SkylineCluster5"),
        "FinanceSkybridge": lambda o, M: build_skybridge(o, M, "FinanceSkybridge"),
        "DowntownSkybridge": lambda o, M: build_skybridge(o, M, "DowntownSkybridge"),
        "CargoAirship": lambda o, M: build_cargo_airship(o, M),
        "MaglevTrain": lambda o, M: build_maglev_train(o, M),
        "CityQuay": lambda o, M: build_city_quay(o, M),
        "CityTower_A": lambda o, M: build_city_tower(o, M, 0),
        "CityTower_B": lambda o, M: build_city_tower(o, M, 1),
        "CityLaunchOperations": lambda o, M: build_city_launch_operations(o, M),
        "CityRadarArray": lambda o, M: build_city_radar_array(o, M),
        "CityLookoutTower": lambda o, M: build_city_lookout_tower(o, M),
        "CityBaseProps": lambda o, M: _city_base_props(o, M),
    }
}
