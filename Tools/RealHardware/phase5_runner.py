"""Phase 5 real-device campaign runner (Redmi Note 8 Pro cmkr6px47pugmzlv).

Subcommands:
  matrix       Per-stage x quality-tier clean flight matrix (fresh process per cell; no in-flight probes other than
               the dev-only probe logcat/touch input) -> perf-runs.json + logcat_matrix_*.txt
  mem          Fresh-process per-stage hangar / mid-flight / post-flight memory + thermal samples -> mem_samples.json
  soak20       20-flight mixed-stage soak (victories, crashes/misses, same-stage relaunches, stage transitions)
  thermal      10-minute continuous Megapolis flight thermal/frame/memory soak with minute-by-minute samples
  transitions  20 stage transitions across all four stages with memory sampling
  visuals      Real device screenshot pass for all four stages AUTO + LOW, maps/shop, low settings + restored AUTO
  settings     Set/restore device settings only (e.g. settings 0 0)

All gameplay occurs through real taps/swipes on the installed APK; no gameplay code or save schema is modified.
"""
import json
import os
import re
import sys
import time
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import phase5_device as dev  # noqa: E402
import analyze_phase5 as an  # noqa: E402

P5 = dev.P5
STAGE_NAMES = ["desert", "arctic", "volcanic", "megapolis"]
PROFILES = ["desert_victory", "arctic_victory", "volcanic_victory", "megapolis_victory"]
HIT_TIMES = {0: 10.9, 1: 14.55, 2: 18.1, 3: 22.55}
MODES = [
    ("auto", 0, 0, 1, 60),
    ("low", 1, 0, 0, 30),
    ("fps60", 0, 2, 1, 60),
    ("medium", 2, 0, 1, 60),
    ("high", 3, 0, 2, 60),
]


def rel(path):
    return os.path.relpath(path, dev.ROOT).replace("\\", "/")


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def battery_guard(min_level=10):
    th = dev.thermal_sample()
    print("[battery] level=%s status=%s ac=%s temp=%s" % (th["battery_level"], th["battery_status"], th["ac_powered"], th["battery_temp_c"]), flush=True)
    if th["battery_level"] is not None and th["battery_level"] < min_level:
        raise RuntimeError("Battery level %s%% below guard %s%% - charge the device before continuing" % (th["battery_level"], min_level))
    return th


def save_meminfo_raw(path):
    raw = dev.shell("dumpsys meminfo %s" % dev.PKG, timeout=30)
    with open(path, "w", encoding="utf-8") as f:
        f.write(raw)
    d = dev.parse_meminfo(raw)
    return d


def save_thermal_raw(path):
    th = dev.thermal_sample()
    with open(path, "w", encoding="utf-8") as f:
        f.write(th["raw_thermal"] + "\n" + th["raw_battery"])
    return {k: v for k, v in th.items() if k not in ("raw_thermal", "raw_battery")}


# ------------------------------------------------------------------ matrix
def cmd_matrix():
    runs = []
    out_json = os.path.join(P5, "perf-runs.json")
    for stage in range(4):
        profile = PROFILES[stage]
        for (name, q, f, exp_tier, exp_rate) in MODES:
            battery_guard(10)
            dev.launch_app()
            log = os.path.join(P5, "logcat_matrix_%s_%s.txt" % (STAGE_NAMES[stage], name))
            print("[matrix] stage=%s mode=%s" % (STAGE_NAMES[stage], name), flush=True)
            info = None
            attempts = 0
            for attempt in range(3):
                attempts += 1
                # Boundary-align every cell so the 5 s probe windows are deterministic and guarantee >=2 complete
                # 100%-flight windows for every victory flight (10.9-22.5 s). Quiet mode: no adb polling during flight.
                info = dev.run_flight(profile, log, q, f, align_boundary=True)
                if info["outcome"] == "victory":
                    break
                print("   attempt %d outcome=%s -> retry" % (attempts, info["outcome"]), flush=True)
                time.sleep(1.0)
            run = {
                "tag": "%s_%s" % (STAGE_NAMES[stage], name), "stage": stage, "stage_name": STAGE_NAMES[stage],
                "quality": q, "fps": f, "quality_name": name, "fps_name": "Q=%d F=%d" % (q, f),
                "expected_tier": exp_tier, "expected_rate": exp_rate,
                "profile": profile, "outcome": info["outcome"], "attempts": attempts,
                "flight_start": info["flight_start_t"], "flight_end": info["flight_end_t"],
                "duration_s": info["duration_s"], "phase_mod5": info["phase_mod5"],
                "log": rel(log),
            }
            runs.append(run)
            write_json(out_json, runs)
            print("   ->", json.dumps({k: run[k] for k in ("outcome", "duration_s", "phase_mod5")}), flush=True)
            time.sleep(1.5)
    dev.set_settings(0, 0)
    print("MATRIX DONE:", len(runs), "runs", flush=True)


# ------------------------------------------------------------------ memory
def cmd_mem():
    battery_guard(10)
    summary = []
    sample_offsets = {0: [6.0, 8.5], 1: [6.0, 10.0], 2: [7.0, 12.0, 16.0], 3: [7.0, 12.0, 17.0, 21.0]}
    for stage in range(4):
        name = STAGE_NAMES[stage]
        dev.launch_app()
        dev.set_settings(0, 0)
        dev.deploy(stage)
        time.sleep(1.5)
        hangar = save_meminfo_raw(os.path.join(P5, "meminfo_%s_hangar.txt" % name))
        th_hangar = save_thermal_raw(os.path.join(P5, "thermal_%s_hangar.txt" % name))
        dev.screencap(os.path.join(P5, "device_%s_hangar_auto.png" % name))
        log = os.path.join(P5, "logcat_mem_%s.txt" % name)
        print("[mem] stage=%s hangar PSS=%s Graphics=%s" % (name, hangar.get("pss_kb"), hangar.get("graphics_kb")), flush=True)
        info = dev.run_flight(PROFILES[stage], log, None, None, samples=sample_offsets[stage], samples_dir=P5)
        after = save_meminfo_raw(os.path.join(P5, "meminfo_%s_hangar_after.txt" % name))
        th_after = save_thermal_raw(os.path.join(P5, "thermal_%s_hangar_after.txt" % name))
        summary.append({"stage": name, "profile": PROFILES[stage], "outcome": info["outcome"],
                        "hangar": hangar, "hangar_thermal": th_hangar,
                        "flight_samples": info["samples"], "hangar_after": after, "hangar_after_thermal": th_after})
        write_json(os.path.join(P5, "mem_samples.json"), summary)
        print("   flight samples:", [(s["offset_s"], s["pss_kb"], s.get("graphics_kb")) for s in info["samples"]], "after PSS", after.get("pss_kb"), flush=True)
    lines = ["PHASE 5 PER-STAGE MEMORY (dumpsys meminfo KB; fresh process per stage, AUTO/AUTO, real scripted victory flights)"]
    for row in summary:
        h, a = row["hangar"], row["hangar_after"]
        lines.append("== %s (%s, %s)" % (row["stage"], row["profile"], row["outcome"]))
        lines.append("   hangar: PSS=%s RSS=%s Graphics=%s Java=%s Native=%s" % (h.get("pss_kb"), h.get("rss_kb"), h.get("graphics_kb"), h.get("java_heap_kb"), h.get("native_heap_kb")))
        for s in row["flight_samples"]:
            lines.append("   flight +%ss: PSS=%s RSS=%s Graphics=%s thermalStatus=%s HAL_CPU=%s HAL_GPU=%s battery=%s%%/%sC" % (
                s["offset_s"], s.get("pss_kb"), s.get("rss_kb"), s.get("graphics_kb"), s.get("thermal_status"),
                s.get("hal_cpu"), s.get("hal_gpu"), s.get("battery_level"), s.get("battery_temp_c")))
        lines.append("   hangar_after: PSS=%s RSS=%s Graphics=%s" % (a.get("pss_kb"), a.get("rss_kb"), a.get("graphics_kb")))
    open(os.path.join(P5, "mem_samples.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("MEM DONE", flush=True)


# ------------------------------------------------------------------ soak 20 flights
def cmd_soak20():
    battery_guard(6)
    dev.launch_app()
    dev.set_settings(0, 0)
    plan = [
        (0, "desert_victory"), (0, "desert_miss"), (0, "desert_victory"), (0, "desert_miss"),
        (1, "arctic_victory"), (1, "arctic_miss"), (1, "arctic_victory"), (1, "arctic_miss"),
        (2, "volcanic_victory"), (2, "volcanic_miss"), (2, "volcanic_victory"), (2, "volcanic_miss"),
        (3, "megapolis_victory"), (3, "megapolis_early_crash"), (3, "megapolis_victory"), (3, "megapolis_early_crash"),
        (0, "desert_victory"), (1, "arctic_victory"), (2, "volcanic_victory"), (3, "megapolis_victory"),
    ]
    save_before = dev.read_save()
    rows = []
    exceptions_total = 0
    prev_stage = None
    for i, (stage, profile) in enumerate(plan):
        battery_guard(4)
        before_save = dev.read_save()
        mem_before = save_meminfo_raw(os.path.join(P5, "soak_meminfo_%02d_before.txt" % (i + 1)))
        log = os.path.join(P5, "logcat_soak_flight_%02d_%s.txt" % (i + 1, profile))
        reuse = prev_stage == stage
        print("[soak20] flight %d/20 stage=%s profile=%s reuse=%s" % (i + 1, STAGE_NAMES[stage], profile, reuse), flush=True)
        info = dev.run_flight(profile, log, None, None, align_boundary=False, reuse_stage=reuse)
        # run_flight with reuse_stage checks the saved CurrentStage and deploys if needed; prev_stage update:
        prev_stage = stage
        mem_after = save_meminfo_raw(os.path.join(P5, "soak_meminfo_%02d_after.txt" % (i + 1)))
        after_save = dev.read_save()
        text = open(log, encoding="utf-8", errors="ignore").read()
        exc = len(re.findall(r"Exception|NullReference|FATAL|OutOfMemory", text))
        exceptions_total += exc
        events, windows = an.parse_log(log)
        clean = [w for w in windows if an.is_clean_flight(w)]
        evals = [an.evaluate_window(w) for w in clean]
        row = {
            "flight": i + 1, "stage": STAGE_NAMES[stage], "profile": profile, "reused_stage": reuse,
            "outcome": info["outcome"], "duration_s": info["duration_s"],
            "flights_before": before_save.get("Flights"), "flights_after": after_save.get("Flights"),
            "cash_before": before_save.get("Cash"), "cash_after": after_save.get("Cash"),
            "pss_before_kb": mem_before.get("pss_kb"), "pss_after_kb": mem_after.get("pss_kb"),
            "graphics_after_kb": mem_after.get("graphics_kb"), "exceptions": exc,
            "clean_windows": len(clean), "windows": [{"t": w["t"], "frame": [w["p50"], w["p90"], w["p99"]], "ok": ok, "fails": fails} for (_, _, ok, fails), w in zip(evals, clean)],
            "log": rel(log),
        }
        rows.append(row)
        write_json(os.path.join(P5, "soak_20flights.json"), {"before": save_before, "after": after_save, "flights": rows, "exceptions_total": exceptions_total})
        print("   ->", json.dumps({k: row[k] for k in ("outcome", "duration_s", "flights_after", "cash_after", "pss_after_kb", "exceptions", "clean_windows")}), flush=True)
    after_save = dev.read_save()
    lines = ["PHASE 5 20-FLIGHT MIXED GAMEPLAY SOAK (AUTO/AUTO, real device taps+swipes, existing campaign-complete save)",
             "device=%s serial=%s" % ("Redmi Note 8 Pro", "cmkr6px47pugmzlv"),
             "flights=%d (victories=%d, crashes/misses=%d) same-stage relaunches=%d stage deployments=%d" % (
                 len(rows), sum(1 for r in rows if r["outcome"] == "victory"), sum(1 for r in rows if r["outcome"] != "victory"),
                 sum(1 for r in rows if r["reused_stage"]), sum(1 for r in rows if not r["reused_stage"])),
             "save: Flights %s -> %s (delta %+d); Cash %s -> %s; CompletedStages %s -> %s; CurrentStage %s; Version %s; UnlockedStage %s" % (
                 save_before.get("Flights"), after_save.get("Flights"), (after_save.get("Flights", 0) - save_before.get("Flights", 0)),
                 save_before.get("Cash"), after_save.get("Cash"), save_before.get("CompletedStages"), after_save.get("CompletedStages"),
                 after_save.get("CurrentStage"), after_save.get("Version"), after_save.get("UnlockedStage")),
             "unity_exceptions_total=%d" % exceptions_total, ""]
    for r in rows:
        lines.append("#%02d %-9s %-22s outcome=%-11s dur=%5.2fs flights %s->%s cash %s->%s PSS %s->%s Graphics %sKB windows=%d exc=%d" % (
            r["flight"], r["stage"], r["profile"], r["outcome"], r["duration_s"], r["flights_before"], r["flights_after"],
            r["cash_before"], r["cash_after"], r["pss_before_kb"], r["pss_after_kb"], r["graphics_after_kb"], r["clean_windows"], r["exceptions"]))
        for w in r["windows"]:
            lines.append("     t=%s frame=%s/%s/%s %s" % (w["t"], w["frame"][0], w["frame"][1], w["frame"][2], "PASS" if w["ok"] else "check:" + ",".join(w["fails"])))
    text = "\n".join(lines) + "\n"
    open(os.path.join(P5, "soak_20flights.txt"), "w", encoding="utf-8").write(text)
    print(text[:2500], flush=True)
    print("SOAK20 DONE", flush=True)


# ------------------------------------------------------------------ thermal soak
def cmd_thermal():
    battery_guard(5)
    dev.launch_app()
    dev.set_settings(0, 0)
    dev.deploy(3)
    time.sleep(1.0)
    dev.clear_logcat()
    # wait for a fresh periodic flush to synchronise the probe clock with the soak start
    deadline = time.time() + 6.0
    t_base = None
    while time.time() < deadline:
        ts = dev._periodic_t(dev.get_logcat_tail(60))
        if ts:
            t_base = ts[-1]
            h_base = time.time()
            break
        time.sleep(0.05)
    if t_base is None:
        raise RuntimeError("no periodic probe line before thermal soak")
    soak_start = h_base
    sample_path = os.path.join(P5, "thermal_soak_samples.txt")
    raw_dir = os.path.join(P5, "thermal_soak_raw")
    os.makedirs(raw_dir, exist_ok=True)
    header = ("# PHASE 5 10-MINUTE THERMAL SOAK (Megapolis AUTO/AUTO continuous victory flights, real device)\n"
              "# device=Redmi Note 8 Pro cmkr6px47pugmzlv 1080x2340 Android 16/API36; probe_t_base=%s soak_start_host=%s\n"
              "# columns: minute elapsed_s host_time probe_t thermal_status level ac battery_temp_c hal_temps_nonzero cooling_nonzero pss_kb rss_kb graphics_kb\n" % (
                  t_base, datetime.fromtimestamp(soak_start).strftime("%Y-%m-%d %H:%M:%S")))
    open(sample_path, "w", encoding="utf-8").write(header)
    samples = []
    flights = []

    def take_sample(minute):
        elapsed = time.time() - soak_start
        raw_mem = dev.shell("dumpsys meminfo %s" % dev.PKG, timeout=30)
        mem = dev.parse_meminfo(raw_mem)
        th = dev.thermal_sample()
        with open(os.path.join(raw_dir, "meminfo_min%02d.txt" % minute), "w", encoding="utf-8") as f:
            f.write(raw_mem)
        with open(os.path.join(raw_dir, "thermal_min%02d.txt" % minute), "w", encoding="utf-8") as f:
            f.write(th["raw_thermal"] + "\n" + th["raw_battery"])
        hal = {k: v for k, v in th["hal_temps"].items() if k in ("CPU", "GPU", "NPU", "mtktsAP", "mtktsbattery", "mtktsbtsmdpa")}
        cool = {k: v for k, v in th["cooling"].items() if v != 0}
        ts = dev._periodic_t(dev.get_logcat_tail(80))
        row = {"minute": minute, "elapsed_s": round(elapsed, 1), "host_time": datetime.now().strftime("%H:%M:%S"),
               "probe_t": ts[-1] if ts else None, "thermal_status": th["thermal_status"], "battery_level": th["battery_level"],
               "ac_powered": th["ac_powered"], "battery_status": th["battery_status"], "battery_temp_c": th["battery_temp_c"],
               "hal": hal, "cooling_nonzero": cool, "pss_kb": mem.get("pss_kb"), "rss_kb": mem.get("rss_kb"),
               "graphics_kb": mem.get("graphics_kb")}
        samples.append(row)
        line = "minute=%02d elapsed_s=%.1f host_time=%s probe_t=%s thermal_status=%s level=%s ac=%s battery_temp_c=%s hal=%s cooling=%s PSS=%s RSS=%s Graphics=%s" % (
            minute, elapsed, row["host_time"], row["probe_t"], row["thermal_status"], row["battery_level"], row["ac_powered"],
            row["battery_temp_c"], json.dumps(hal), json.dumps(cool), row["pss_kb"], row["rss_kb"], row["graphics_kb"])
        with open(sample_path, "a", encoding="utf-8") as f:
            f.write(line + "\n")
        print("[thermal]", line, flush=True)
        write_json(os.path.join(P5, "thermal_soak.json"), {"t_base": t_base, "soak_start_host": soak_start, "samples": samples, "flights": flights})

    take_sample(0)
    next_minute = 1
    while True:
        elapsed = time.time() - soak_start
        if elapsed >= 600.0:
            break
        if elapsed >= next_minute * 60.0:
            take_sample(next_minute)
            next_minute += 1
            continue
        info = dev.run_flight("megapolis_victory", os.path.join(P5, "_thermal_tmp.txt"), None, None,
                              align_boundary=False, reuse_stage=True, keep_logcat=True)
        row = {"flight": len(flights) + 1, "outcome": info["outcome"], "duration_s": info["duration_s"],
               "flight_start_t": info["flight_start_t"], "flight_end_t": info["flight_end_t"],
               "elapsed_at_end_s": round(time.time() - soak_start, 1)}
        flights.append(row)
        with open(os.path.join(P5, "thermal_soak_flights.txt"), "a", encoding="utf-8") as f:
            f.write("flight=%d outcome=%s dur=%.2fs start_t=%.2f end_t=%.2f elapsed_end=%.1fs\n" % (
                row["flight"], row["outcome"], row["duration_s"], row["flight_start_t"], row["flight_end_t"], row["elapsed_at_end_s"]))
        write_json(os.path.join(P5, "thermal_soak.json"), {"t_base": t_base, "soak_start_host": soak_start, "samples": samples, "flights": flights})
        print("[thermal] flight %d %s dur=%.2f elapsed=%.1fs" % (row["flight"], row["outcome"], row["duration_s"], row["elapsed_at_end_s"]), flush=True)
        # take any samples whose minute boundary passed during the flight
        elapsed = time.time() - soak_start
        while next_minute <= 10 and elapsed >= next_minute * 60.0:
            take_sample(next_minute)
            next_minute += 1
    if next_minute <= 10:
        take_sample(next_minute)
    log = dev.get_logcat()
    open(os.path.join(P5, "logcat_thermal_soak.txt"), "w", encoding="utf-8").write(log)
    final_mem = save_meminfo_raw(os.path.join(P5, "meminfo_thermal_soak_end_hangar.txt"))
    final_th = save_thermal_raw(os.path.join(P5, "thermal_thermal_soak_end_hangar.txt"))
    write_json(os.path.join(P5, "thermal_soak.json"), {"t_base": t_base, "soak_start_host": soak_start, "samples": samples, "flights": flights, "final_meminfo": final_mem, "final_thermal": final_th})
    tmp = os.path.join(P5, "_thermal_tmp.txt")
    if os.path.exists(tmp):
        os.remove(tmp)
    print("THERMAL DONE flights=%d elapsed=%.1fs" % (len(flights), time.time() - soak_start), flush=True)


# ------------------------------------------------------------------ transitions
def cmd_transitions():
    battery_guard(3)
    dev.launch_app()
    dev.set_settings(0, 0)
    dev.deploy(0)
    time.sleep(1.2)
    # Warm-up round trip through every stage (not counted in the 20) so per-stage asset pools reach steady state,
    # then measure the steady-state pre-transition baseline.
    for warm_target in (1, 2, 3, 0):
        dev.deploy(warm_target)
        time.sleep(0.6)
    time.sleep(1.0)
    baseline = save_meminfo_raw(os.path.join(P5, "transition_baseline_desert_hangar.txt"))
    # steady flight baseline in the same process
    print("[transitions] measuring steady Desert flight PSS baseline", flush=True)
    dev.run_flight("desert_victory", os.path.join(P5, "_transition_warmflight.txt"), None, None, samples=[5.0], samples_dir=P5)
    steady = None
    mem_path = os.path.join(P5, "meminfo__transition_warmflight_flight_5s.txt")
    if os.path.exists(mem_path):
        steady = dev.parse_meminfo(open(mem_path, encoding="utf-8", errors="ignore").read())
    time.sleep(1.2)
    pre_transition = save_meminfo_raw(os.path.join(P5, "transition_baseline_desert_hangar_after_warmflight.txt"))
    # Clear the logcat buffer once before the counted sequence; deploy(keep_logcat=True) preserves the
    # buffer across all 20 transitions so logcat_transitions.txt covers every counted transition.
    dev.clear_logcat()
    seq = [1, 2, 3, 0] * 5
    samples = []
    peak = None
    print("[transitions] 20 transitions sequence=%s" % seq, flush=True)
    for idx, target in enumerate(seq):
        t0 = time.time()
        dev.deploy(target, keep_logcat=True)
        time.sleep(0.7)
        d = save_meminfo_raw(os.path.join(P5, "transition_%02d_%s.txt" % (idx + 1, STAGE_NAMES[target])))
        row = {"transition": idx + 1, "target": STAGE_NAMES[target], "elapsed_s": round(time.time() - t0, 2),
               "pss_kb": d.get("pss_kb"), "rss_kb": d.get("rss_kb"), "graphics_kb": d.get("graphics_kb")}
        samples.append(row)
        if peak is None or (row["pss_kb"] or 0) > (peak["pss_kb"] or 0):
            peak = row
        print("[transitions] %02d -> %s PSS=%s Graphics=%s (%.1fs)" % (idx + 1, STAGE_NAMES[target], row["pss_kb"], row["graphics_kb"], row["elapsed_s"]), flush=True)
        write_json(os.path.join(P5, "transition_memory.json"), {"baseline_hangar": baseline, "steady_flight": steady, "pre_transition_hangar": pre_transition, "samples": samples, "peak": peak})
    final = save_meminfo_raw(os.path.join(P5, "transition_final_desert_hangar.txt"))
    log = dev.get_logcat()
    open(os.path.join(P5, "logcat_transitions.txt"), "w", encoding="utf-8").write(log)
    events = dev.parse_events(log)
    hangs = [e for e in events if e.get("event") == "state" and e.get("state") == "Hangar"]
    hang_order = [e.get("stage") for e in hangs]
    expected_order = [str(s) for s in seq]
    ordered_ok = hang_order == expected_order
    exc = len(re.findall(r"Exception|NullReference|FATAL|OutOfMemory", log))
    base_pss = baseline.get("pss_kb")
    steady_pss = (steady or {}).get("pss_kb")
    peak_pss = peak["pss_kb"]
    final_pss = final.get("pss_kb")
    no_oom = "OutOfMemory" not in log and "FATAL" not in log
    checks = {
        "20 transitions completed": len(samples) == 20,
        "ordered Hangar sequence [1,2,3,0]x5": ordered_ok,
        "peak<=15%": bool(steady_pss) and (peak_pss - steady_pss) / steady_pss <= 0.15,
        "final within 5%": bool(pre_transition.get("pss_kb")) and abs(final_pss - pre_transition["pss_kb"]) / pre_transition["pss_kb"] <= 0.05,
        "exceptions==0": exc == 0,
        "no OOM": no_oom,
    }
    lines = [
        "PHASE 5 STAGE-TRANSITION MEMORY TEST (20 counted transitions, Redmi Note 8 Pro cmkr6px47pugmzlv, AUTO/AUTO)",
        "warm-up round trip through all four stages completed before baseline (steady-state pre-transition baseline)",
        "fresh-event wait per deployment (deploy requires Hangar state event after_t post-deployment-start; logcat preserved across all 20 counted transitions)",
        "sequence=" + "->".join(STAGE_NAMES[s] for s in seq),
        "baseline Desert hangar PSS=%s KB RSS=%s KB Graphics=%s KB" % (baseline.get("pss_kb"), baseline.get("rss_kb"), baseline.get("graphics_kb")),
        "steady Desert flight PSS=%s KB (file meminfo__transition_warmflight_flight_5s.txt)" % steady_pss,
        "pre-transition hangar PSS=%s KB (after warm-up round trip + steady flight returned to hangar)" % pre_transition.get("pss_kb"),
        "peak PSS=%s KB at transition %02d (%s); peak increase vs steady flight=%+.2f%% (threshold <= +15%%)" % (
            peak_pss, peak["transition"], peak["target"], 100.0 * (peak_pss - steady_pss) / steady_pss if steady_pss else float("nan")),
        "final Desert hangar PSS=%s KB; final vs pre-transition baseline=%+.2f%% (threshold within 5%%)" % (
            final_pss, 100.0 * (final_pss - pre_transition.get("pss_kb")) / pre_transition.get("pss_kb") if pre_transition.get("pss_kb") else float("nan")),
        "counted_transitions_completed=%d; hangar_state_events_logged=%d; hangar_stage_sequence=%s; ordered_hangar_sequence_ok=%s; unity_exceptions=%d" % (
            len(samples), len(hangs), ",".join(str(x) for x in hang_order), ordered_ok, exc),
        "PASS/FAIL: " + "; ".join("%s: %s" % (k, "PASS" if v else "FAIL") for k, v in checks.items()),
        "",
    ]
    for row in samples:
        lines.append("transition=%02d target=%-9s PSS=%s RSS=%s Graphics=%s elapsed=%.2fs" % (
            row["transition"], row["target"], row["pss_kb"], row["rss_kb"], row["graphics_kb"], row["elapsed_s"]))
    open(os.path.join(P5, "transition_memory.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    tmp = os.path.join(P5, "_transition_warmflight.txt")
    if os.path.exists(tmp):
        os.remove(tmp)
    print("\n".join(lines[:10]), flush=True)
    print("TRANSITIONS DONE", flush=True)


# ------------------------------------------------------------------ visuals
def cmd_visuals():
    battery_guard(2)

    def settings_shot(path):
        dev.tap(*dev.SET_BUTTON, pause=0.8)
        dev.screencap(path)
        dev.tap(*dev.SET_BUTTON, pause=0.6)

    dev.launch_app()
    dev.set_settings(0, 0)
    # Maps + Shop screens (hardware thumbnails / item art)
    dev.tap(420, 2250, pause=0.9)
    dev.screencap(os.path.join(P5, "device_maps_final.png"))
    dev.tap(945, 2250, pause=0.9)
    dev.screencap(os.path.join(P5, "device_shop_final.png"))
    dev.tap(135, 2250, pause=0.8)
    for stage in range(4):
        name = STAGE_NAMES[stage]
        T = HIT_TIMES[stage]
        # AUTO visuals: hangar, mid-corridor, target approach, destruction frame, reward modal.
        dev.set_settings(0, 0)
        dev.launch_app()
        dev.set_settings(0, 0)
        offsets = sorted(set([min(4.0, T * 0.4), max(1.0, T - 1.4), max(1.2, T - 0.6), T + 0.25]))
        shots = ["%.2f:%s" % (o, os.path.join(P5, "device_%s_auto_%04.1fs.png" % (name, o))) for o in offsets]
        log = os.path.join(P5, "logcat_visual_%s_auto.txt" % name)
        info = dev.run_flight(PROFILES[stage], log, None, None, align_boundary=False, shots=shots,
                              hangar_shot=os.path.join(P5, "device_%s_hangar_auto.png" % name),
                              modal_shot=os.path.join(P5, "device_%s_victory_modal_auto.png" % name))
        print("[visuals] %s AUTO %s dur=%s" % (name, info["outcome"], info["duration_s"]), flush=True)
        # LOW visuals: settings screen proof, hangar, mid-flight, target approach (Low readability), modal.
        dev.set_settings(1, 0)
        settings_shot(os.path.join(P5, "device_settings_low_quality.png"))
        dev.launch_app()
        dev.set_settings(1, 0)
        low_offsets = sorted(set([min(5.0, T * 0.4), max(1.0, T - 1.5), max(1.2, T - 0.5)]))
        shots = ["%.2f:%s" % (o, os.path.join(P5, "device_%s_low_quality_%04.1fs.png" % (name, o))) for o in low_offsets]
        log = os.path.join(P5, "logcat_visual_%s_low.txt" % name)
        info = dev.run_flight(PROFILES[stage], log, None, None, align_boundary=False, shots=shots,
                              hangar_shot=os.path.join(P5, "device_%s_low_quality_hangar.png" % name),
                              modal_shot=os.path.join(P5, "device_%s_low_quality_victory_modal.png" % name))
        print("[visuals] %s LOW %s dur=%s" % (name, info["outcome"], info["duration_s"]), flush=True)
    # restore AUTO/AUTO and capture settings proof
    dev.set_settings(0, 0)
    settings_shot(os.path.join(P5, "device_settings_auto_restored.png"))
    dev.launch_app()
    dev.tap(420, 2250, pause=0.9)
    dev.screencap(os.path.join(P5, "device_maps_final_after.png"))
    print("VISUALS DONE", flush=True)


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "matrix":
        cmd_matrix()
    elif cmd == "mem":
        cmd_mem()
    elif cmd == "soak20":
        cmd_soak20()
    elif cmd == "thermal":
        cmd_thermal()
    elif cmd == "transitions":
        cmd_transitions()
    elif cmd == "visuals":
        cmd_visuals()
    elif cmd == "settings":
        dev.set_settings(int(sys.argv[2]), int(sys.argv[3]))
        print("settings set")
    else:
        print(__doc__)


if __name__ == "__main__":
    main()





