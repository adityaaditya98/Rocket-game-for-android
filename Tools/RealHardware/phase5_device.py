"""Phase 5 real-device driver for the Redmi Note 8 Pro (serial cmkr6px47pugmzlv).

Uses only the installed APK, real touch input (adb input tap/swipe), adb screenshots/logcat and
dumpsys meminfo/thermalservice/battery. No gameplay/dev capture hooks are used. The dev-only
Phase0FrameProbe logs ROCKET_FRAME_PROBE lines used for timing/rendering/memory metrics and
flight/state events used to synchronise automation.

Usage examples:
  python Tools/RealHardware/phase5_device.py status
  python Tools/RealHardware/phase5_device.py set-settings 1 0
  python Tools/RealHardware/phase5_device.py deploy 3
  python Tools/RealHardware/phase5_device.py flight-clean megapolis_auto 3 0 0 31 out.txt
  python Tools/RealHardware/phase5_device.py flight-capture cap_test 3 0 0 "4:device_x.png,10:device_y.png" 31 out.txt
"""
import argparse
import json
import os
import re
import subprocess
import sys
import threading
import time
from datetime import datetime

ADB = r"C:\Users\rockz\AppData\Local\Android\Sdk\platform-tools\adb.exe"
SERIAL = "cmkr6px47pugmzlv"
PKG = "com.RocketArcade.RocketArcade"
ACTIVITY = PKG + "/com.unity3d.player.UnityPlayerGameActivity"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
P5 = os.path.join(ROOT, "docs", "real-hardware", "phase5")
SAVE_PATH = "/sdcard/Android/data/%s/files/campaign.json" % PKG

TAB_MAPS = (420, 2250)
DEPLOY_ROWS = {0: (873, 577), 1: (873, 911), 2: (873, 1245), 3: (873, 1578)}
LAUNCH = (540, 1515)
SET_BUTTON = (990, 195)
QUALITY_VALUE = (875, 1136)
FPS_VALUE = (875, 1250)
STAGE_NAMES = ["desert", "arctic", "volcanic", "megapolis"]
# Expected full straight-launch flight durations + countdown + reward settling margin
STAGE_CLEAN_WAIT = {0: 25.0, 1: 24.0, 2: 27.0, 3: 31.0}


def adb(args, timeout=40, binary=False):
    cmd = [ADB, "-s", SERIAL] + args
    proc = subprocess.run(cmd, capture_output=True, timeout=timeout)
    if binary:
        return proc.stdout
    return proc.stdout.decode("utf-8", errors="replace")


def shell(cmd, timeout=40):
    return adb(["shell", cmd], timeout=timeout)


def tap(x, y, pause=0.35):
    shell("input tap %d %d" % (int(x), int(y)))
    time.sleep(pause)


def key(code, pause=0.35):
    shell("input keyevent %d" % code)
    time.sleep(pause)


def screencap(path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    data = adb(["exec-out", "screencap", "-p"], timeout=30, binary=True)
    with open(path, "wb") as f:
        f.write(data)
    return len(data)


def clear_logcat():
    adb(["logcat", "-c"])


def get_logcat(tag="Unity:V"):
    return adb(["logcat", "-d", "-v", "threadtime", "-s", tag], timeout=40)


def probe_payloads(log_text):
    return [m.group(1) for m in re.finditer(r"ROCKET_FRAME_PROBE ([^\r\n]+)", log_text)]


def parse_events(log_text):
    events = []
    for payload in probe_payloads(log_text):
        if payload.startswith("event="):
            fields = dict(re.findall(r"(\w+)=([^\s]+)", payload))
            events.append(fields)
    return events


def latest_state(events):
    states = [e for e in events if e.get("event") == "state"]
    return states[-1] if states else None


def read_save():
    txt = shell("cat " + SAVE_PATH)
    m = re.search(r"\{.*\}", txt, re.S)
    if not m:
        raise RuntimeError("Could not read device save: " + txt[:200])
    return json.loads(m.group(0))


def app_pid():
    return shell("pidof %s" % PKG).strip()


def wake_device():
    """Wake the screen and dismiss the swipe keyguard (screen is left on during test runs)."""
    shell("input keyevent 224")
    time.sleep(0.35)
    w = shell("dumpsys window | grep -E 'mDreamingLockscreen|mShowingLockscreen|mCurrentFocus' | head -4")
    if "mDreamingLockscreen=true" in w or "mShowingLockscreen=true" in w or "NotificationShade" in w:
        shell("input swipe 540 2000 540 700 220")
        time.sleep(0.65)


def launch_app(wait=True):
    wake_device()
    shell("am force-stop %s" % PKG)
    time.sleep(0.5)
    clear_logcat()
    shell("am start -n " + ACTIVITY)
    if wait:
        wait_state("Hangar", timeout=25.0)


def wait_state(state_value, timeout=20.0, stage=None, log_text=None, poll=0.25, after_t=None):
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        text = get_logcat() if log_text is None else log_text
        events = parse_events(text)
        last = latest_state(events)
        states = [e for e in events if e.get("event") == "state"]
        for e in states:
            if e.get("state") != state_value or (stage is not None and e.get("stage") != str(stage)):
                continue
            if after_t is not None and float(e.get("t", "-1")) <= after_t + 1e-6:
                continue
            return e
        time.sleep(poll)
    raise RuntimeError("Timed out waiting for state=%s stage=%s (last=%s)" % (state_value, stage, last))


def ensure_hangar():
    """Recover to the hangar from boot, reward modal, flight, or menus (never sends BACK from hangar)."""
    wake_device()
    if not app_pid():
        launch_app()
        return
    st = latest_state(parse_events(get_logcat()))
    if st is None:
        # Logcat was cleared after the last state change: poll briefly for any state line, otherwise wait for a
        # Hangar state only if the activity is not obviously idle in the hangar. Never clear the buffer here.
        time.sleep(0.4)
        st = latest_state(parse_events(get_logcat()))
    if st is None or st.get("state") == "Hangar":
        return
    if st.get("state") == "Reward":
        key(4)
        wait_state("Hangar", timeout=8.0, after_t=float(st["t"]))
        return
    if st.get("state") in ("Powered", "Glide", "Countdown", "Impact", "Victory"):
        deadline = time.time() + 40.0
        while time.time() < deadline:
            events = parse_events(get_logcat())
            last = latest_state(events)
            if last and last.get("state") == "Hangar":
                return
            if last and last.get("state") == "Reward":
                time.sleep(0.9)
                events = parse_events(get_logcat())
                last = latest_state(events)
                if last and last.get("state") == "Reward":
                    key(4)
                    wait_state("Hangar", timeout=8.0, after_t=float(last["t"]))
                    return
            time.sleep(0.4)
        raise RuntimeError("Timed out recovering from flight")
    # Loading / Transition / unknown: wait briefly for Hangar; if still not, relaunch the app.
    try:
        wait_state("Hangar", timeout=12.0)
        return
    except RuntimeError:
        launch_app()


def set_settings(quality, fps):
    """quality: 0 AUTO, 1 LOW, 2 MEDIUM, 3 HIGH; fps: 0 AUTO, 1 30, 2 60."""
    ensure_hangar()
    save = read_save()
    cur_q, cur_f = int(save.get("Quality", 0)), int(save.get("FrameRate", 0))
    if cur_q == quality and cur_f == fps:
        return {"quality": cur_q, "fps": cur_f, "taps": 0}
    tap(*SET_BUTTON, pause=0.9)
    q_taps = (quality - cur_q) % 4
    f_taps = (fps - cur_f) % 3
    for _ in range(q_taps):
        tap(*QUALITY_VALUE, pause=0.55)
    for _ in range(f_taps):
        tap(*FPS_VALUE, pause=0.55)
    time.sleep(0.5)
    save = read_save()
    if int(save.get("Quality", 0)) != quality or int(save.get("FrameRate", 0)) != fps:
        # The scroller may have shifted if a modal/banner appeared; do not guess blindly.
        raise RuntimeError("Settings not applied: wanted Quality=%d FrameRate=%d, save has %s/%s" % (
            quality, fps, save.get("Quality"), save.get("FrameRate")))
    tap(*SET_BUTTON, pause=0.8)  # back "<" button in Settings header returns to Hangar tab
    return {"quality": quality, "fps": fps, "taps": q_taps + f_taps}


def deploy(stage, keep_logcat=False):
    ensure_hangar()
    if not keep_logcat:
        clear_logcat()
    # Require a Hangar state event emitted AFTER this deployment begins. Phase0FrameProbe logs its own
    # monotonic t on state events; when the logcat is preserved across deployments (keep_logcat=True)
    # historical Hangar events for the same stage must not satisfy the wait.
    prior = [float(e.get("t", "-1")) for e in parse_events(get_logcat())]
    before_t = max(prior) if prior else -1.0
    tap(*TAB_MAPS, pause=0.75)
    tap(*DEPLOY_ROWS[stage], pause=0.2)
    st = wait_state("Hangar", timeout=22.0, stage=stage, after_t=before_t)
    time.sleep(0.7)
    return st


def launch_tap():
    tap(*LAUNCH, pause=0.1)


def settle_after_flight(wait_after_end=1.5, timeout=8.0):
    """After a flight has been allowed to finish: dismiss reward modal if present, return outcome."""
    time.sleep(wait_after_end)
    text = get_logcat()
    events = parse_events(text)
    flight_ends = [e for e in events if e.get("event") == "flight_end"]
    if not flight_ends:
        raise RuntimeError("No flight_end event in logcat")
    end_t = float(flight_ends[-1]["t"])
    after = [e for e in events if e.get("event") == "state" and float(e["t"]) >= end_t - 0.05]
    # The state event may lag the 0.1 s poll; look at the last state event in the buffer as well.
    last = latest_state(events)
    outcome = "modal"
    if last and last.get("state") == "Reward":
        # Reward modal persisted past the reward coroutine delay -> victory/new-record ledger.
        key(4)
        wait_state("Hangar", timeout=timeout)
    else:
        try:
            wait_state("Hangar", timeout=3.0)
            outcome = "auto_return"
        except RuntimeError:
            if last and last.get("state") == "Reward":
                key(4)
                wait_state("Hangar", timeout=timeout)
            else:
                # Flight may have lasted longer than expected; wait until hangar/modal.
                deadline = time.time() + 20.0
                while time.time() < deadline:
                    last = latest_state(parse_events(get_logcat()))
                    if last and last.get("state") == "Reward":
                        key(4)
                        wait_state("Hangar", timeout=timeout)
                        outcome = "modal"
                        break
                    if last and last.get("state") == "Hangar":
                        outcome = "auto_return"
                        break
                    time.sleep(0.4)
    starts = [e for e in events if e.get("event") == "flight_start"]
    duration = (end_t - float(starts[-1]["t"])) if starts else 0.0
    return {"outcome": outcome, "flight_duration_s": round(duration, 2),
            "flight_start": float(starts[-1]["t"]) if starts else None, "flight_end": end_t}


def flight_clean(tag, stage, quality, fps, wait_s, log_path, apply_settings_flag=True):
    if apply_settings_flag:
        set_settings(quality, fps)
    deploy(stage)
    time.sleep(1.2)  # settle into hangar
    clear_logcat()
    launch_tap()
    time.sleep(wait_s)
    text = get_logcat()
    os.makedirs(os.path.dirname(os.path.abspath(log_path)), exist_ok=True)
    with open(log_path, "w", encoding="utf-8") as f:
        f.write(text)
    info = settle_after_flight(wait_after_end=0.2)
    # Append any final state lines captured after dismissing the modal.
    with open(log_path, "a", encoding="utf-8") as f:
        f.write("\n--- post-settle Unity:V ---\n")
        f.write(get_logcat())
    info.update({"tag": tag, "stage": stage, "quality": quality, "fps": fps, "log": log_path})
    return info


def flight_capture(tag, stage, quality, fps, wait_s, shots, log_path, apply_settings_flag=True, hangar_shot=None):
    if apply_settings_flag:
        set_settings(quality, fps)
    deploy(stage)
    time.sleep(1.2)
    if hangar_shot:
        screencap(hangar_shot)
    clear_logcat()
    launch_tap()
    # Wait for flight_start event (real time reference) then capture shots at offsets.
    start_wall = time.time()
    flight_start = None
    deadline = time.time() + 8.0
    while time.time() < deadline:
        for e in parse_events(get_logcat()):
            if e.get("event") == "flight_start":
                # adb logcat timestamp vs host; approximate using t deltas measured from poll
                flight_start = e
                break
        if flight_start:
            break
        time.sleep(0.12)
    # Use probe t deltas for offsets relative to first observation; screenshots are best-effort timed.
    base_t = float(flight_start["t"]) if flight_start else None
    t_obs = time.time()
    shot_plan = sorted((float(s.split(":")[0]), s.split(":", 1)[1]) for s in shots)
    for offset, path in shot_plan:
        target_wall = t_obs + (offset - ((float(flight_start["t"]) - base_t) if flight_start else 0.0))
        # Re-sync target based on current probe t from logcat (cheap enough for visual captures only).
        while True:
            now_text = get_logcat()
            evs = [e for e in parse_events(now_text) if e.get("event") == "flight_start"]
            if base_t is None and evs:
                base_t = float(evs[-1]["t"])
                t_obs = time.time()
            cur_t = None
            for p in probe_payloads(now_text):
                m = re.match(r"reason=periodic t=([\d.]+)", p)
                if m:
                    cur_t = float(m.group(1))
            if cur_t is not None and base_t is not None:
                remaining = (base_t + offset) - cur_t
            else:
                remaining = target_wall - time.time()
            if remaining <= 0.05:
                break
            time.sleep(min(0.25, remaining))
        screencap(path)
    remaining = wait_s - (time.time() - t_obs)
    if remaining > 0:
        time.sleep(remaining)
    text = get_logcat()
    os.makedirs(os.path.dirname(os.path.abspath(log_path)), exist_ok=True)
    with open(log_path, "w", encoding="utf-8") as f:
        f.write(text)
    info = settle_after_flight(wait_after_end=0.2)
    with open(log_path, "a", encoding="utf-8") as f:
        f.write("\n--- post-settle Unity:V ---\n")
        f.write(get_logcat())
    info.update({"tag": tag, "stage": stage, "quality": quality, "fps": fps, "log": log_path, "shots": shots})
    return info


def parse_meminfo(txt):
    out = {}
    m = re.search(r"TOTAL PSS:\s+(\d+)\s+TOTAL RSS:\s+(\d+)\s+TOTAL SWAP PSS:\s+(\d+)", txt)
    if m:
        out["pss_kb"], out["rss_kb"], out["swap_pss_kb"] = int(m.group(1)), int(m.group(2)), int(m.group(3))
    m = re.search(r"^\s*Graphics:\s+(\d+)", txt, re.M)
    if m:
        out["graphics_kb"] = int(m.group(1))
    m = re.search(r"^\s*Native Heap\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)", txt, re.M)
    if m:
        out["native_heap_kb"] = int(m.group(1))
        out["native_heap_size_kb"] = int(m.group(6))
    m = re.search(r"^\s*Java Heap\s+(\d+)", txt, re.M)
    if m:
        out["java_heap_kb"] = int(m.group(1))
    return out


def meminfo():
    raw = shell("dumpsys meminfo %s" % PKG, timeout=30)
    data = parse_meminfo(raw)
    data["raw"] = raw
    return data


def thermal_sample():
    raw = shell("dumpsys thermalservice", timeout=30)
    bat_raw = shell("dumpsys battery", timeout=20)
    status = re.search(r"Thermal Status:\s*(\d+)", raw)
    temp_sets = re.findall(r"Temperature\{mValue=([\d.]+), mType=(\d+), mName=([^,]+), mStatus=(\d+)\}", raw)
    cooling = re.findall(r"CoolingDevice\{mValue=(-?\d+), mType=(\d+), mName=([^}]+)\}", raw)
    # HAL block appears after the cached block: keep the last occurrence per name.
    hal = {}
    for value, _type, name, _st in temp_sets:
        hal[name.strip()] = float(value)
    cool = {}
    for value, _type, name in cooling:
        cool[name.strip()] = int(value)
    level = re.search(r"level:\s*(\d+)", bat_raw)
    temp = re.search(r"temperature:\s*(\d+)", bat_raw)
    ac = re.search(r"AC powered:\s*(\w+)", bat_raw)
    bstatus = re.search(r"status:\s*(\d+)", bat_raw)
    return {
        "ts": datetime.now().strftime("%H:%M:%S"),
        "thermal_status": int(status.group(1)) if status else None,
        "hal_temps": hal,
        "cooling": cool,
        "battery_level": int(level.group(1)) if level else None,
        "battery_temp_c": (int(temp.group(1)) / 10.0) if temp else None,
        "ac_powered": ac.group(1) if ac else None,
        "battery_status": int(bstatus.group(1)) if bstatus else None,
        "raw_thermal": raw,
        "raw_battery": bat_raw,
    }


def memflight(tag, stage, quality, fps, wait_s, out_dir):
    """One flight with mid-flight dumpsys meminfo + thermal samples at ~6/12/18 s (interferes with perf; memory evidence only)."""
    set_settings(quality, fps)
    deploy(stage)
    time.sleep(1.0)
    os.makedirs(out_dir, exist_ok=True)
    hangar = meminfo()
    with open(os.path.join(out_dir, "meminfo_%s_hangar.txt" % tag), "w", encoding="utf-8") as f:
        f.write(hangar["raw"])
    th_hangar = thermal_sample()
    with open(os.path.join(out_dir, "thermal_%s_hangar.txt" % tag), "w", encoding="utf-8") as f:
        f.write(th_hangar["raw_thermal"] + "\n" + th_hangar["raw_battery"])
    clear_logcat()
    launch_tap()
    samples = []
    times = [6.0, 12.0, 18.0, 22.0]
    t0 = time.time()
    for depth, target in enumerate(times):
        if target + 1.0 > wait_s:
            break
        rem = target - (time.time() - t0)
        if rem > 0:
            time.sleep(rem)
        raw = shell("dumpsys meminfo %s" % PKG, timeout=30)
        p = parse_meminfo(raw)
        with open(os.path.join(out_dir, "meminfo_%s_flight_%ds.txt" % (tag, int(target))), "w", encoding="utf-8") as f:
            f.write(raw)
        th = thermal_sample()
        with open(os.path.join(out_dir, "thermal_%s_flight_%ds.txt" % (tag, int(target))), "w", encoding="utf-8") as f:
            f.write(th["raw_thermal"] + "\n" + th["raw_battery"])
        p.update({"at_s": target, "thermal_status": th["thermal_status"],
                  "hal_cpu": th["hal_temps"].get("CPU"), "hal_gpu": th["hal_temps"].get("GPU"),
                  "battery_temp_c": th["battery_temp_c"], "battery_level": th["battery_level"]})
        samples.append(p)
    rem = wait_s - (time.time() - t0)
    if rem > 0:
        time.sleep(rem)
    text = get_logcat()
    with open(os.path.join(out_dir, "logcat_%s.txt" % tag), "w", encoding="utf-8") as f:
        f.write(text)
    info = settle_after_flight(wait_after_end=0.2)
    after = meminfo()
    with open(os.path.join(out_dir, "meminfo_%s_hangar_after.txt" % tag), "w", encoding="utf-8") as f:
        f.write(after["raw"])
    return {"tag": tag, "hangar": {k: v for k, v in hangar.items() if k != "raw"},
            "flight_samples": samples, "hangar_after": {k: v for k, v in after.items() if k != "raw"},
            "flight": info}


def load_profiles():
    p = os.path.join(ROOT, "Tools", "RealHardware", "phase5_profiles.json")
    return json.load(open(p, encoding="utf-8"))


def wait_until(host_time):
    while True:
        rem = host_time - time.time()
        if rem <= 0:
            return
        time.sleep(min(0.05, rem))


def _periodic_t(text):
    vals = []
    for p in probe_payloads(text):
        m = re.match(r"reason=periodic t=([\d.]+)", p)
        if m:
            vals.append(float(m.group(1)))
    return vals


def swipe_at(target_host, sw, origin=(540, 1800)):
    wait_until(target_host)
    x1, y1 = origin
    x2, y2 = x1 + int(round(sw.get("dx", 0))), y1 + int(round(sw.get("dy", 0)))
    ms = int(round(float(sw["dur"]) * 1000))
    try:
        subprocess.run([ADB, "-s", SERIAL, "shell", "input", "swipe", str(x1), str(y1), str(x2), str(y2), str(ms)],
                       capture_output=True, timeout=ms / 1000.0 + 15)
    except Exception as exc:
        print("swipe error:", exc, file=sys.stderr)


def get_logcat_tail(lines=250, tag="Unity:V"):
    return adb(["logcat", "-d", "-t", str(lines), "-v", "threadtime", "-s", tag], timeout=30)


def _wait_for_event(event_name, timeout, after_t=None):
    deadline = time.time() + timeout
    while time.time() < deadline:
        text = get_logcat_tail(300)
        hits = [e for e in parse_events(text) if e.get("event") == event_name]
        if after_t is not None:
            hits = [e for e in hits if float(e.get("t", "-1")) > after_t + 1e-6]
        if hits:
            return hits[-1], time.time()
        time.sleep(0.05)
    raise RuntimeError("timeout waiting for event " + event_name)


def run_flight(profile_name, log_path, quality=None, fps=None, align_boundary=False, shots=None, hangar_shot=None,
               modal_shot=None, reuse_stage=False, keep_logcat=False, samples=None, samples_dir=None):
    """Execute a scripted real-device flight: real tap launch, real adb swipe touch input at profile times.
    shots: list of 'offset:path' strings relative to flight_start (visual evidence only).
    samples: list of offsets (s) at which to dump dumpsys meminfo/thermalservice (memory evidence only)."""
    prof = load_profiles()[profile_name]
    stage = prof["stage"]
    if quality is not None:
        set_settings(quality, fps)
    if reuse_stage:
        ensure_hangar()
        if int(read_save().get("CurrentStage", -1)) != stage:
            deploy(stage)
    else:
        deploy(stage)
    time.sleep(1.0)
    if hangar_shot:
        screencap(hangar_shot)
    if not keep_logcat:
        clear_logcat()
        prev_fs = prev_fe = None
    else:
        # Keep the continuous logcat for soak/thermal evidence; find the newest flight event timestamps to
        # distinguish the upcoming flight from previous flights in the same buffer.
        base_events = parse_events(get_logcat())
        fs_t = [float(e["t"]) for e in base_events if e.get("event") == "flight_start"]
        fe_t = [float(e["t"]) for e in base_events if e.get("event") == "flight_end"]
        prev_fs = max(fs_t) if fs_t else None
        prev_fe = max(fe_t) if fe_t else None
    if align_boundary:
        # Wait for a fresh periodic flush line to align the probe window clock.
        deadline = time.time() + 6.5
        flush = None
        while time.time() < deadline:
            text = get_logcat_tail(60)
            ts = _periodic_t(text)
            if ts:
                flush = ts[-1]
                h_flush = time.time()
                break
            time.sleep(0.05)
        if flush is None:
            raise RuntimeError("no periodic probe line observed before launch")
        # Next periodic flush occurs ~5.0 s after this one; tap ~2.80 s after observing the line so the
        # 1.75 s countdown puts flight_start roughly 0.35-0.45 s before the following flush boundary.
        target_tap = (h_flush - 0.07) + 5.0 - 0.35 - 1.78
        wait_until(target_tap)
    shell("input tap %d %d" % LAUNCH)
    fs_ev, h_detect = _wait_for_event("flight_start", 8.0, prev_fs)
    fs_host = h_detect - 0.06
    t_fs = float(fs_ev["t"])
    swipes = prof.get("swipes", [])
    threads = []
    for sw in swipes:
        t = threading.Thread(target=swipe_at, args=(fs_host + float(sw["start"]), sw), daemon=True)
        t.start()
        threads.append(t)
    # Visual captures and memory samples run on the main thread; swipe threads stay independent (absolute host times).
    timeline = []
    for offset, path in sorted((float(s.split(":")[0]), s.split(":", 1)[1]) for s in (shots or [])):
        timeline.append(("shot", offset, path))
    for offset in sorted(float(s) for s in (samples or [])):
        timeline.append(("sample", offset, None))
    sample_rows = []
    for kind, offset, arg in sorted(timeline, key=lambda x: x[1]):
        wait_until(fs_host + offset)
        if kind == "shot":
            screencap(arg)
        else:
            d = int(round(offset))
            raw = shell("dumpsys meminfo %s" % PKG, timeout=30)
            parsed = parse_meminfo(raw)
            th = thermal_sample()
            if samples_dir:
                os.makedirs(samples_dir, exist_ok=True)
                prefix = os.path.splitext(os.path.basename(log_path))[0]
                with open(os.path.join(samples_dir, "meminfo_%s_flight_%ds.txt" % (prefix, d)), "w", encoding="utf-8") as f:
                    f.write(raw)
                with open(os.path.join(samples_dir, "thermal_%s_flight_%ds.txt" % (prefix, d)), "w", encoding="utf-8") as f:
                    f.write(th["raw_thermal"] + "\n" + th["raw_battery"])
            parsed.pop("raw", None)
            parsed.update({"offset_s": offset, "thermal_status": th["thermal_status"],
                           "hal_cpu": th["hal_temps"].get("CPU"), "hal_gpu": th["hal_temps"].get("GPU"),
                           "battery_temp_c": th["battery_temp_c"], "battery_level": th["battery_level"]})
            sample_rows.append(parsed)
    # Quiet flight window: do not touch adb/logcat during the flight (only the scheduled swipe commands run).
    # Host-side logcat polling or meminfo/screenshot calls during the flight measurably perturb device frame
    # pacing, so wait out the predicted flight duration + reward delay on the host and read the probe log after.
    expected = float(prof.get("expected_s", 18.0))
    wait_until(fs_host + expected + 2.05)
    tail = get_logcat_tail(300)
    ends = [e for e in parse_events(tail) if e.get("event") == "flight_end" and
            (prev_fe is None or float(e.get("t", "-1")) > prev_fe + 1e-6)]
    if ends:
        fe_ev = ends[-1]
        t_fe = float(fe_ev["t"])
        time.sleep(0.15)
    else:
        fe_ev, _ = _wait_for_event("flight_end", float(prof.get("max_wait", 34.0)), prev_fe)
        t_fe = float(fe_ev["t"])
        time.sleep(1.5)
    for t in threads:
        t.join(timeout=5.0)
    tail = get_logcat_tail(120)
    last = latest_state(parse_events(tail))
    outcome = "auto_return"
    if last and last.get("state") == "Reward":
        outcome = "victory"
        if modal_shot:
            screencap(modal_shot)
        key(4)
        wait_state("Hangar", timeout=8.0, after_t=t_fe)
    else:
        try:
            wait_state("Hangar", timeout=3.0, after_t=t_fe)
        except RuntimeError:
            pass
    final_text = get_logcat_tail(160) if keep_logcat else get_logcat()
    if not keep_logcat:
        os.makedirs(os.path.dirname(os.path.abspath(log_path)), exist_ok=True)
        with open(log_path, "w", encoding="utf-8") as f:
            f.write("--- probe logcat (scripted flight) ---\n" + final_text)
    return {
        "profile": profile_name, "stage": stage, "quality": quality, "fps": fps,
        "outcome": outcome, "flight_start_t": t_fs, "flight_end_t": t_fe,
        "duration_s": round(t_fe - t_fs, 2), "phase_mod5": round(t_fs % 5.0, 2),
        "swipes": len(swipes), "log": log_path, "samples": sample_rows,
        "state_after": latest_state(parse_events(final_text)),
    }


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    p = sub.add_parser("ensure-hangar")
    p = sub.add_parser("launch-app")
    p = sub.add_parser("set-settings")
    p.add_argument("quality", type=int)
    p.add_argument("fps", type=int)
    p = sub.add_parser("deploy")
    p.add_argument("stage", type=int)
    p = sub.add_parser("flight-clean")
    p.add_argument("tag")
    p.add_argument("stage", type=int)
    p.add_argument("quality", type=int)
    p.add_argument("fps", type=int)
    p.add_argument("wait", type=float)
    p.add_argument("log")
    p.add_argument("--no-settings", action="store_true")
    p = sub.add_parser("flight-capture")
    p.add_argument("tag")
    p.add_argument("stage", type=int)
    p.add_argument("quality", type=int)
    p.add_argument("fps", type=int)
    p.add_argument("shots", help="comma list sec:path")
    p.add_argument("wait", type=float)
    p.add_argument("log")
    p.add_argument("--no-settings", action="store_true")
    p.add_argument("--hangar-shot", default=None)
    p = sub.add_parser("memflight")
    p.add_argument("tag")
    p.add_argument("stage", type=int)
    p.add_argument("quality", type=int)
    p.add_argument("fps", type=int)
    p.add_argument("wait", type=float)
    p.add_argument("out_dir")
    p = sub.add_parser("save")
    p = sub.add_parser("meminfo")
    p = sub.add_parser("thermal")
    p = sub.add_parser("flight-scripted")
    p.add_argument("profile")
    p.add_argument("log")
    p.add_argument("--quality", type=int, default=None)
    p.add_argument("--fps", type=int, default=None)
    p.add_argument("--align-boundary", action="store_true")
    p.add_argument("--shots", default="")
    p.add_argument("--hangar-shot", default=None)
    p.add_argument("--modal-shot", default=None)
    p.add_argument("--reuse-stage", action="store_true")
    p.add_argument("--keep-logcat", action="store_true")
    p.add_argument("--samples", default="")
    p.add_argument("--samples-dir", default=None)
    args = ap.parse_args()
    if args.cmd == "status":
        print("pid:", app_pid())
        save = read_save()
        print("save:", {k: save.get(k) for k in ("Cash", "Missile", "Fuel", "Profit", "CurrentStage", "UnlockedStage", "CompletedStages", "Quality", "FrameRate", "Flights")})
        events = parse_events(get_logcat())
        print("last state:", latest_state(events))
    elif args.cmd == "ensure-hangar":
        ensure_hangar()
        print("hangar OK")
    elif args.cmd == "launch-app":
        launch_app()
        print("launched")
    elif args.cmd == "set-settings":
        print(set_settings(args.quality, args.fps))
    elif args.cmd == "deploy":
        print(deploy(args.stage))
    elif args.cmd == "flight-clean":
        print(json.dumps(flight_clean(args.tag, args.stage, args.quality, args.fps, args.wait, args.log, not args.no_settings)))
    elif args.cmd == "flight-capture":
        shots = [s for s in args.shots.split(",") if s.strip()]
        print(json.dumps(flight_capture(args.tag, args.stage, args.quality, args.fps, args.wait, shots, args.log,
                                        not args.no_settings, args.hangar_shot)))
    elif args.cmd == "memflight":
        print(json.dumps(memflight(args.tag, args.stage, args.quality, args.fps, args.wait, args.out_dir)))
    elif args.cmd == "save":
        print(json.dumps(read_save()))
    elif args.cmd == "meminfo":
        d = meminfo()
        d.pop("raw", None)
        print(json.dumps(d))
    elif args.cmd == "thermal":
        t = thermal_sample()
        t.pop("raw_thermal", None)
        t.pop("raw_battery", None)
        print(json.dumps(t))
    elif args.cmd == "flight-scripted":
        shots = [s for s in args.shots.split(",") if s.strip()]
        samples = [float(s) for s in args.samples.split(",") if s.strip()]
        print(json.dumps(run_flight(args.profile, args.log, args.quality, args.fps, args.align_boundary, shots,
                                    args.hangar_shot, args.modal_shot, args.reuse_stage, args.keep_logcat,
                                    samples, args.samples_dir)))


if __name__ == "__main__":
    main()
