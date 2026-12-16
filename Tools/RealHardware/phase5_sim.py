"""Offline RocketController + stage-collider simulator used to design real touch-joystick input scripts
for Phase 5 device flights (no game code is modified or bypassed; the device still receives real
adb touch input). Physics mirrors Assets/Game/Core/RocketController.cs and StageDefinition values.
Course colliders are exported from the live generated scenes by RocketGame.Editor.Phase5CourseProbe.
"""
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
P5 = os.path.join(ROOT, "docs", "real-hardware", "phase5")

STAGES = {
    0: dict(key="desert", Distance=1200, LaunchPitch=18, TargetHeight=18, StartingSpeed=27, Thrust=44, MaxSpeed=78,
            FuelSeconds=9, SteeringDegrees=60, Gravity=12, GlideSeconds=23, GlideDrag=.034, launchY=12),
    1: dict(key="arctic", Distance=2500, LaunchPitch=82, TargetHeight=24, StartingSpeed=45, Thrust=62, MaxSpeed=127,
            FuelSeconds=11.5, SteeringDegrees=60, Gravity=13, GlideSeconds=28, GlideDrag=.027, launchY=9),
    2: dict(key="volcanic", Distance=4500, LaunchPitch=18, TargetHeight=24, StartingSpeed=63, Thrust=80, MaxSpeed=172,
            FuelSeconds=14.5, SteeringDegrees=60, Gravity=14, GlideSeconds=37, GlideDrag=.020, launchY=12),
    3: dict(key="megapolis", Distance=7000, LaunchPitch=18, TargetHeight=24, StartingSpeed=81, Thrust=98, MaxSpeed=211,
            FuelSeconds=18, SteeringDegrees=60, Gravity=15, GlideSeconds=45, GlideDrag=.012, launchY=12),
}
RADIUS = 0.72


def clamp(x, a, b):
    return a if x < a else b if x > b else x


def clamp01(x):
    return clamp(x, 0.0, 1.0)


def move_towards(cur, target, max_delta):
    if abs(target - cur) <= max_delta:
        return target
    return cur + math.copysign(max_delta, target - cur)


def inv_affine(m):
    """Invert a row-major 4x4 affine matrix (Unity Matrix4x4)."""
    a, b, c, d, e, f, g, h, i, j, k, l, m0, m1, m2, m3 = m
    det = a * (f * k - g * j) - b * (e * k - g * i) + c * (e * j - f * i)
    if abs(det) < 1e-12:
        raise ValueError("singular matrix")
    inv = [0.0] * 16
    inv[0] = (f * k - g * j) / det
    inv[1] = (c * j - b * k) / det
    inv[2] = (b * g - c * f) / det
    inv[4] = (g * i - e * k) / det
    inv[5] = (a * k - c * i) / det
    inv[6] = (c * e - a * g) / det
    inv[8] = (e * j - f * i) / det
    inv[9] = (b * i - a * j) / det
    inv[10] = (a * f - b * e) / det
    tx, ty, tz = d, h, l
    inv[3] = -(inv[0] * tx + inv[1] * ty + inv[2] * tz)
    inv[7] = -(inv[4] * tx + inv[5] * ty + inv[6] * tz)
    inv[11] = -(inv[8] * tx + inv[9] * ty + inv[10] * tz)
    inv[15] = 1.0
    return inv


def xform(m, p):
    x, y, z = p
    return (m[0] * x + m[1] * y + m[2] * z + m[3],
            m[4] * x + m[5] * y + m[6] * z + m[7],
            m[8] * x + m[9] * y + m[10] * z + m[11])


def point_tri_dist2(p, a, b, c):
    # Ericson, Real-Time Collision Detection - closest point on triangle
    ab = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    ac = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    ap = (p[0] - a[0], p[1] - a[1], p[2] - a[2])
    d1 = ab[0] * ap[0] + ab[1] * ap[1] + ab[2] * ap[2]
    d2 = ac[0] * ap[0] + ac[1] * ap[1] + ac[2] * ap[2]
    if d1 <= 0 and d2 <= 0:
        q = a
    else:
        bp = (p[0] - b[0], p[1] - b[1], p[2] - b[2])
        d3 = ab[0] * bp[0] + ab[1] * bp[1] + ab[2] * bp[2]
        d4 = ac[0] * bp[0] + ac[1] * bp[1] + ac[2] * bp[2]
        if d3 >= 0 and d4 <= d3:
            q = b
        else:
            vc = d1 * d4 - d3 * d2
            if vc <= 0 and d1 >= 0 and d3 <= 0:
                v = d1 / (d1 - d3) if (d1 - d3) != 0 else 0
                q = (a[0] + v * ab[0], a[1] + v * ab[1], a[2] + v * ab[2])
            else:
                cp = (p[0] - c[0], p[1] - c[1], p[2] - c[2])
                d5 = ab[0] * cp[0] + ab[1] * cp[1] + ab[2] * cp[2]
                d6 = ac[0] * cp[0] + ac[1] * cp[1] + ac[2] * cp[2]
                if d6 >= 0 and d5 <= d6:
                    q = c
                else:
                    vb = d5 * d2 - d1 * d6
                    if vb <= 0 and d2 >= 0 and d6 <= 0:
                        w = d2 / (d2 - d6) if (d2 - d6) != 0 else 0
                        q = (a[0] + w * ac[0], a[1] + w * ac[1], a[2] + w * ac[2])
                    else:
                        va = d3 * d6 - d5 * d4
                        if va <= 0 and (d4 - d3) >= 0 and (d5 - d6) >= 0:
                            w = (d4 - d3) / ((d4 - d3) + (d5 - d6)) if ((d4 - d3) + (d5 - d6)) != 0 else 0
                            q = (b[0] + w * (c[0] - b[0]), b[1] + w * (c[1] - b[1]), b[2] + w * (c[2] - b[2]))
                        else:
                            denom = 1.0 / (va + vb + vc) if (va + vb + vc) != 0 else 0
                            v = vb * denom
                            w = vc * denom
                            q = (a[0] + ab[0] * v + ac[0] * w, a[1] + ab[1] * v + ac[1] * w, a[2] + ab[2] * v + ac[2] * w)
    dx, dy, dz = p[0] - q[0], p[1] - q[1], p[2] - q[2]
    return dx * dx + dy * dy + dz * dz


class Course:
    def __init__(self, stage):
        path = os.path.join(P5, "course-colliders-%s.json" % STAGES[stage]["key"])
        data = json.load(open(path, encoding="utf-8"))
        self.boxes = []
        for b in data["boxes"]:
            if b.get("underDebris"):
                continue
            m = b["matrix"]
            cols = [(m[0], m[4], m[8]), (m[1], m[5], m[9]), (m[2], m[6], m[10])]
            axes, ext = [], []
            for i in range(3):
                cx, cy, cz = cols[i]
                ln = math.sqrt(cx * cx + cy * cy + cz * cz)
                axes.append((cx / ln, cy / ln, cz / ln) if ln > 1e-9 else (1.0, 0.0, 0.0))
                ext.append(ln * b["size"][i] * 0.5)
            self.boxes.append({"name": b["name"], "path": b["path"], "underTarget": b["underTarget"],
                               "center": xform(m, b["localCenter"]), "axes": axes, "ext": ext})
        self.meshes = []
        total_tris = 0
        for m in data["meshes"]:
            if m.get("underDebris"):
                continue
            vs = [tuple(v) for v in m["vertices"]]
            ts = m["triangles"]
            tris = []
            minv = [1e9, 1e9, 1e9]
            maxv = [-1e9, -1e9, -1e9]
            for i in range(0, len(ts), 3):
                tri = (vs[ts[i]], vs[ts[i + 1]], vs[ts[i + 2]])
                tris.append(tri)
                for p in tri:
                    for k in range(3):
                        if p[k] < minv[k]: minv[k] = p[k]
                        if p[k] > maxv[k]: maxv[k] = p[k]
            total_tris += len(tris)
            self.meshes.append({"name": m["name"], "path": m["path"], "underTarget": m["underTarget"],
                                "tris": tris, "min": minv, "max": maxv})
        self.tri_count = total_tris

    def collision(self, p, radius=RADIUS):
        """Return (name, underTarget) for the first collider hit at sphere center p, or None."""
        for box in self.boxes:
            w = (p[0] - box["center"][0], p[1] - box["center"][1], p[2] - box["center"][2])
            dist2 = 0.0
            skip = False
            for i in range(3):
                a = box["axes"][i]
                d = abs(w[0] * a[0] + w[1] * a[1] + w[2] * a[2]) - box["ext"][i]
                if d > 0:
                    dist2 += d * d
                    if dist2 > radius * radius:
                        skip = True
                        break
            if not skip and dist2 <= radius * radius:
                return (box["name"], box["underTarget"], box["path"])
        r2 = radius * radius
        for mesh in self.meshes:
            mn, mx = mesh["min"], mesh["max"]
            if p[0] < mn[0] - radius or p[0] > mx[0] + radius or p[1] < mn[1] - radius or p[1] > mx[1] + radius or p[2] < mn[2] - radius or p[2] > mx[2] + radius:
                continue
            for tri in mesh["tris"]:
                if point_tri_dist2(p, tri[0], tri[1], tri[2]) <= r2:
                    return (mesh["name"], mesh["underTarget"], mesh["path"])
        return None


def steering_from_swipes(t, swipes):
    """swipes: [{'start': s, 'dur': d, 'dx': px, 'dy': px}] using adb `input swipe` semantics:
    pointer down at origin when swipe starts, pointer moves linearly by (dx,dy) over dur seconds, then up.
    TouchJoystick: raw = (current-origin)/100 clamped to magnitude 1; strength = invLerp(.12, 1, |raw|);
    value = raw.normalized * strength. Screen dx>0 => Steering.x>0; screen dy>0 (down) => Steering.y<0."""
    for sw in swipes:
        s, d = sw["start"], sw["dur"]
        if s <= t <= s + d and d > 0:
            f = (t - s) / d
            rx = sw["dx"] * f / 100.0
            ry = -sw["dy"] * f / 100.0
            mag = math.hypot(rx, ry)
            if mag > 1.0:
                rx /= mag
                ry /= mag
                mag = 1.0
            if mag <= 0.12:
                return (0.0, 0.0)
            strength = (mag - 0.12) / (1.0 - 0.12)
            return (rx / mag * strength, ry / mag * strength)
    return (0.0, 0.0)


def simulate(stage, swipes=None, dt=1 / 50.0, course=None, stop_on_collision=True, stats=None, control=None, trace=False):
    st = STAGES[stage]
    swipes = swipes or []
    course = course if course is not None else Course(stage)
    missile, fuel_lvl = 9, 5
    x, y, z = 0.0, float(st["launchY"]), 0.0
    speed = st["MaxSpeed"] * (1 + 0.075 * (missile - 1))
    thrust = st["Thrust"] * (1 + 0.055 * (missile - 1))
    duration = st["FuelSeconds"] * (1 + 0.14 * (fuel_lvl - 1))
    fuel = duration
    turn = st["SteeringDegrees"] + min(20, missile - 1) * 0.9
    pitch = float(st["LaunchPitch"])
    yaw = 0.0
    vel = [0.0, math.sin(math.radians(pitch)) * st["StartingSpeed"], math.cos(math.radians(pitch)) * st["StartingSpeed"]]
    elapsed = 0.0
    max_t = min(100.0, duration + st["GlideSeconds"])
    trail = []
    result = {"stage": stage, "outcome": "timeout"}
    trace_rows = []
    while elapsed < max_t:
        sx, sy = control(elapsed, x, y, z, pitch, fuel > 0) if control else steering_from_swipes(elapsed, swipes)
        powered = fuel > 0
        if powered:
            fuel = max(0.0, fuel - dt)
        elapsed += dt
        if y < -70 or y > 400 or abs(x) > 600 or z > st["Distance"] + 280 or z < -230:
            result = {"stage": stage, "outcome": "out_of_bounds", "t": round(elapsed, 2), "pos": (round(x, 1), round(y, 1), round(z, 1))}
            break
        authority = 1.0 if powered else 0.47
        target_pitch = 1.2 if powered else -11.0
        launch_assist = 1.0 - clamp01(elapsed / (2.25 if st["LaunchPitch"] > 45 else 0.8))
        target_pitch = target_pitch + (st["LaunchPitch"] - target_pitch) * launch_assist
        target_pitch = clamp(target_pitch + sy * 30.0 * authority, -38.0, 86.0)
        target_yaw = clamp(sx * 49.0, -62.0, 62.0)
        pitch = move_towards(pitch, target_pitch, turn * authority * dt)
        yaw = move_towards(yaw, target_yaw, turn * authority * dt)
        hp, hy = math.radians(pitch), math.radians(yaw)
        hx, hyy, hz = math.sin(hy) * math.cos(hp), math.sin(hp), math.cos(hy) * math.cos(hp)
        vmag = math.sqrt(vel[0] ** 2 + vel[1] ** 2 + vel[2] ** 2)
        if powered:
            acc = [hx * thrust - vel[0] * (thrust / max(1.0, speed)) + (hx * vmag - vel[0]) * 2.2,
                   hyy * thrust - vel[1] * (thrust / max(1.0, speed)) + (hyy * vmag - vel[1]) * 2.2,
                   hz * thrust - vel[2] * (thrust / max(1.0, speed)) + (hz * vmag - vel[2]) * 2.2]
        else:
            gg = st["Gravity"] * 0.065
            acc = [(hx * vmag - vel[0]) * 0.48 - vel[0] * st["GlideDrag"],
                   -gg + (hyy * vmag - vel[1]) * 0.48 - vel[1] * st["GlideDrag"],
                   (hz * vmag - vel[2]) * 0.48 - vel[2] * st["GlideDrag"]]
        nv = [vel[i] + acc[i] * dt for i in range(3)]
        nm = math.sqrt(sum(v * v for v in nv))
        cap = speed * 1.08
        if nm > cap:
            nv = [v * cap / nm for v in nv]
        vel = nv
        travel = [v * dt for v in vel]
        steps = max(1, int(math.ceil(math.sqrt(travel[0] ** 2 + travel[1] ** 2 + travel[2] ** 2) / 0.35)))
        hit = None
        for k in range(1, steps + 1):
            f = k / steps
            p = (x + travel[0] * f, y + travel[1] * f, z + travel[2] * f)
            hit = course.collision(p)
            if hit:
                result = {"stage": stage, "outcome": "victory" if hit[1] else "crash", "t": round(elapsed, 2),
                          "pos": (round(p[0], 1), round(p[1], 1), round(p[2], 1)), "collider": hit[0], "path": hit[2],
                          "pitch": round(pitch, 1), "speed": round(vmag, 1)}
                if trace:
                    result["trace"] = trace_rows
                if stop_on_collision:
                    return result
                break
        if hit and stop_on_collision:
            break
        x += travel[0]; y += travel[1]; z += travel[2]
        trail.append((elapsed, x, y, z, pitch, vmag, fuel > 0))
        if trace and int(elapsed / dt) % 25 == 0:
            trace_rows.append((round(elapsed, 2), round(x, 1), round(y, 1), round(z, 1), round(pitch, 1), round(vmag, 1), round(sx, 2), round(sy, 2), fuel > 0))
        if stats is not None and int(elapsed / dt) % 5 == 0:
            stats.append((round(elapsed, 2), round(x, 1), round(y, 1), round(z, 1), round(pitch, 1), round(vmag, 1), fuel > 0))
        if len(trail) > 4000:
            trail = trail[-2000:]
    if trace:
        result["trace"] = trace_rows
    return result


def load_profiles():
    p = os.path.join(ROOT, "Tools", "RealHardware", "phase5_profiles.json")
    if not os.path.exists(p):
        return {}
    return json.load(open(p, encoding="utf-8"))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--neutral":
        for s in range(4):
            print(s, simulate(s))
    elif len(sys.argv) > 1 and sys.argv[1] == "--profiles":
        profs = load_profiles()
        for name, prof in profs.items():
            stats = []
            res = simulate(prof["stage"], prof.get("swipes", []), course=Course(prof["stage"]))
            print(name, json.dumps(res))
    else:
        print("usage: phase5_sim.py --neutral | --profiles")
