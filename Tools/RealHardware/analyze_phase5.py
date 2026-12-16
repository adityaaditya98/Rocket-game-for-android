"""Phase 5 probe/performance analyzer.

Parses ROCKET_FRAME_PROBE logcat output (deduplicated 5 s windows from the dev-only probe), evaluates
the approved Gate 0 / amended thresholds and rendering/memory budgets, and writes a text + JSON matrix.

Usage:
  python Tools/RealHardware/analyze_phase5.py probe <logcat.txt>
  python Tools/RealHardware/analyze_phase5.py matrix <perf-runs.json> <out.txt> <out.json>
"""
import json
import os
import re
import sys

PROBE_RE = re.compile(r"ROCKET_FRAME_PROBE ([^\r\n]+)")
NUM = r"(-?[\d.]+)"
PAIR = r"([\d.]+|n/a)/([\d.]+|n/a)"


def parse_payload(p):
    d = {"raw": p}
    for key in ("reason", "context"):
        m = re.search(r"\b%s=(\S+)" % key, p)
        if m:
            d[key] = m.group(1)
    for key in ("t", "flightPct", "dtAvg", "jank17", "jank33", "jank50"):
        m = re.search(r"\b%s=%s" % (key, NUM), p)
        if m:
            d[key] = float(m.group(1))
    m = re.search(r"\bframeN=(\d+)\s+frame=([\d.]+)/([\d.]+)/([\d.]+)", p)
    if m:
        d["frameN"] = int(m.group(1))
        d["p50"], d["p90"], d["p99"] = float(m.group(2)), float(m.group(3)), float(m.group(4))
    m = re.search(r"\bcpuN=(\d+)\s+cpu=([\d.]+)/([\d.]+)/([\d.]+)", p)
    if m:
        d["cpuN"] = int(m.group(1))
        d["cpu50"], d["cpu90"], d["cpu99"] = float(m.group(2)), float(m.group(3)), float(m.group(4))
    for key in ("stage", "tier", "rate", "frameN", "cpuN"):
        pass
    for key in ("stage", "tier", "rate"):
        m = re.search(r"\b%s=(-?\d+)" % key, p)
        if m:
            d[key] = int(m.group(1))
    for key in ("draw", "setpass", "tris"):
        m = re.search(r"\b%s=([\d.]+|n/a)/([\d.]+|n/a)" % key, p)
        if m and m.group(1) != "n/a":
            d[key + "_avg"], d[key + "_max"] = float(m.group(1)), float(m.group(2))
    for key, out in (("texMB", "tex_mb"), ("gfxMB", "gfx_mb"), ("unityMB", "unity_mb"), ("reservedMB", "reserved_mb")):
        m = re.search(r"\b%s=%s" % (key, NUM), p)
        if m:
            d[out] = float(m.group(1))
    m = re.search(r"\bspikes=(\S+)", p)
    if m:
        d["spikes"] = m.group(1)
    return d


def parse_log(path):
    text = open(path, encoding="utf-8", errors="ignore").read()
    events, windows = [], []
    for m in PROBE_RE.finditer(text):
        p = m.group(1)
        if p.startswith("event="):
            f = dict(re.findall(r"(\w+)=([^\s]+)", p))
            events.append(f)
        else:
            windows.append(parse_payload(p))
    return events, windows


def is_clean_flight(w):
    return w.get("context") == "flight" and w.get("flightPct", 0) >= 99.5 and "p90" in w


def evaluate_window(w):
    """Returns (mode, checks dict, passed bool, failures list) using approved thresholds."""
    rate = w.get("rate", 60)
    tier = w.get("tier", 1)
    low_mode = (rate == 30) or (tier == 0)
    if low_mode:
        mode = "30fps"
        checks = {
            "p90<=34.0": w["p90"] <= 34.0 + 1e-9,
            "p99<=50.0": w["p99"] <= 50.0 + 1e-9,
            "jank50<1.0%": w.get("jank50", 0.0) < 0.95,
        }
    else:
        mode = "60fps"
        checks = {
            "p90<=17.0": w["p90"] <= 17.0 + 1e-9,
            "p99<=33.3": w["p99"] <= 33.3 + 1e-9,
            "jank33<1.0%": w.get("jank33", 0.0) < 0.95,
            "jank50<1.0%": w.get("jank50", 0.0) < 0.95,
        }
    fails = [k for k, v in checks.items() if not v]
    if w.get("draw_max") is not None and w["draw_max"] > 350:
        fails.append("draw_max<=350")
        checks["draw_max<=350"] = False
    if w.get("tris_max") is not None and w["tris_max"] > 450000:
        fails.append("tris_max<=450000")
        checks["tris_max<=450000"] = False
    if w.get("tex_mb") is not None and w["tex_mb"] > 350.0:
        fails.append("texMB<=350")
        checks["texMB<=350"] = False
    return mode, checks, not fails, fails


def fmt_win(w, compact=False):
    ex = ""
    if w.get("draw_avg") is not None:
        ex = " draw=%d/%d tris=%d/%d tex=%.1f gfx=%.1f" % (
            w["draw_avg"], w["draw_max"], w["tris_avg"], w["tris_max"], w.get("tex_mb", 0), w.get("gfx_mb", 0))
    base = "t=%.2f %s dtAvg=%.2f frame=%.1f/%.1f/%.1f cpu99=%.1f jank17=%.1f jank33=%.1f jank50=%.1f N=%d stage=%s tier=%s rate=%s%s" % (
        w["t"], w["context"], w["dtAvg"], w["p50"], w["p90"], w["p99"], w.get("cpu99", 0),
        w["jank17"], w["jank33"], w["jank50"], w.get("frameN", 0), w.get("stage"), w.get("tier"), w.get("rate"), ex)
    if compact:
        return base
    if w.get("spikes") and w["spikes"] != "none":
        base += "\n      spikes=" + w["spikes"]
    return base


def probe_cmd(path):
    events, windows = parse_log(path)
    print("file:", path)
    print("events:", " ".join("%s@%s" % (e.get("event"), e.get("t", e.get("state", ""))) for e in events))
    for w in windows:
        print(" ", fmt_win(w), "" if not is_clean_flight(w) else ("-> %s PASS" % evaluate_window(w)[0] if evaluate_window(w)[2] else "-> FAIL " + ",".join(evaluate_window(w)[3])))


def matrix_cmd(runs_json, out_txt, out_json):
    runs = json.load(open(runs_json, encoding="utf-8"))
    lines = []
    result = {"runs": [], "summary": {}}
    total_bad = 0
    for run in runs:
        path = run["log"]
        if not os.path.exists(path):
            alt = os.path.join(os.path.dirname(os.path.abspath(runs_json)), os.path.basename(path))
            path = alt if os.path.exists(alt) else path
        if not os.path.exists(path):
            lines.append("MISSING LOG %s (%s)" % (run["log"], run.get("tag")))
            total_bad += 1
            continue
        events, windows = parse_log(path)
        clean = [w for w in windows if is_clean_flight(w)]
        eval_rows = []
        for w in clean:
            mode, checks, ok, fails = evaluate_window(w)
            eval_rows.append({"t": w["t"], "ok": ok, "fails": fails, "window": w})
        passed = sum(1 for e in eval_rows if e["ok"])
        entry = {
            "tag": run["tag"], "stage": run["stage_name"], "quality": run["quality_name"],
            "fps_setting": run.get("fps_name"), "expected_tier": run.get("expected_tier"),
            "expected_rate": run.get("expected_rate"),
            "log": path, "flight_start": run.get("flight_start"), "flight_end": run.get("flight_end"),
            "windows": eval_rows, "passed": passed, "total_windows": len(eval_rows),
            "p90_max": max((e["window"]["p90"] for e in eval_rows), default=None),
            "p99_max": max((e["window"]["p99"] for e in eval_rows), default=None),
            "jank33_max": max((e["window"].get("jank33", 0) for e in eval_rows), default=None),
            "jank50_max": max((e["window"].get("jank50", 0) for e in eval_rows), default=None),
            "draw_max": max((e["window"].get("draw_max", 0) for e in eval_rows), default=0),
            "tris_max": max((e["window"].get("tris_max", 0) for e in eval_rows), default=0),
            "tex_mb_max": max((e["window"].get("tex_mb", 0) for e in eval_rows), default=0),
            "gfx_mb_max": max((e["window"].get("gfx_mb", 0) for e in eval_rows), default=0),
        }
        result["runs"].append(entry)
        # A matrix cell passes when at least 2 complete 5 s flight windows exist and every collected window passes.
        cell_ok = len(eval_rows) >= 2 and passed == len(eval_rows)
        if not cell_ok:
            total_bad += 1
        lines.append("== %s | stage=%s quality=%s fps=%s | windows=%d passed=%d -> %s" % (
            run["tag"], run["stage_name"], run["quality_name"], run.get("fps_name"), len(eval_rows), passed,
            "PASS" if cell_ok else "MISS/CHECK"))
        evstr = " ".join("%s@%s" % (e.get("event"), e.get("t", e.get("state", ""))) for e in events if e.get("event") in ("flight_start", "flight_end") or e.get("state") in ("Reward", "Hangar"))
        lines.append("   events: " + evstr + (" | outcome=" + str(run.get("outcome")) if run.get("outcome") else ""))
        for e in eval_rows:
            w = e["window"]
            lines.append("   [%s] %s" % ("PASS" if e["ok"] else "FAIL:" + ",".join(e["fails"]), fmt_win(w)))
        if entry["draw_max"]:
            lines.append("   budget maxima: draw=%d (<=350, hero<=250) tris=%d (<=450000) tex=%.1f MB (<=350) gfx=%.1f MB" % (
                entry["draw_max"], entry["tris_max"], entry["tex_mb_max"], entry["gfx_mb_max"]))
        lines.append("")
    # stage/mode aggregate
    agg = {}
    for e in result["runs"]:
        key = "%s / %s / %s" % (e["stage"], e["quality"], e["fps_setting"])
        agg[key] = {"windows": e["total_windows"], "passed": e["passed"],
                    "all_pass": e["total_windows"] >= 2 and e["passed"] == e["total_windows"],
                    "worst_p90": e["p90_max"], "worst_p99": e["p99_max"], "worst_jank33": e["jank33_max"],
                    "worst_jank50": e["jank50_max"], "draw_max": e["draw_max"], "tris_max": e["tris_max"],
                    "tex_mb_max": e["tex_mb_max"], "gfx_mb_max": e["gfx_mb_max"]}
    result["summary"] = agg
    lines.append("=== SUMMARY (cell passes when >=2 complete 100%-flight 5 s windows exist and ALL collected windows pass) ===")
    for k, v in agg.items():
        lines.append("%-42s windows=%d passed=%d %s | p90max=%s p99max=%s jank33max=%s jank50max=%s | drawmax=%d trismax=%d tex=%.1f gfx=%.1f" % (
            k, v["windows"], v["passed"], "PASS" if v["all_pass"] else "CHECK",
            v["worst_p90"], v["worst_p99"], v["worst_jank33"], v["worst_jank50"],
            v["draw_max"], v["tris_max"], v["tex_mb_max"], v["gfx_mb_max"]))
    lines.append("MATRIX_RESULT: %s (%d cells not passing)" % ("PASS" if total_bad == 0 else "CHECK", total_bad))
    result["matrix_result"] = "PASS" if total_bad == 0 else "CHECK"
    result["cells_not_passing"] = total_bad
    open(out_txt, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    json.dump(result, open(out_json, "w", encoding="utf-8"), indent=2)
    print("\n".join(lines[-24:]))


def thermal_cmd(log_path, samples_path, out_path=None):
    events, windows = parse_log(log_path)
    log_txt = open(log_path, encoding="utf-8", errors="ignore").read()
    exc = len(re.findall(r"Exception|NullReference|FATAL|OutOfMemory", log_txt))
    samples_txt = open(samples_path, encoding="utf-8", errors="ignore").read()
    m = re.search(r"probe_t_base=([\d.]+)", samples_txt)
    t_base = float(m.group(1))
    # Phase0FrameProbe.Flush() logs t at the END of the 5 s window (it then sets windowStart and clears the
    # accumulators). Reconstruct each window's actual start from the previous periodic probe flush timestamp
    # (fallback t - 5.0 for the first window) so period/sliding calculations select by window START.
    prev_periodic_t = None
    for w in windows:
        start_t = prev_periodic_t if prev_periodic_t is not None else (w["t"] - 5.0)
        w["start"] = start_t - t_base
        w["elapsed_end"] = w["t"] - t_base
        prev_periodic_t = w["t"]
    clean = []
    for w in windows:
        if is_clean_flight(w):
            w["elapsed"] = w["start"]
            clean.append(w)
    def period(lo, hi):
        return [w for w in clean if lo <= w["start"] < hi]
    early = period(180.0, 360.0)
    late = period(420.0, 600.0)
    warm = period(0.0, 180.0)
    def stats(ws):
        if not ws:
            return None
        return {
            "windows": len(ws), "p50": [min(w["p50"] for w in ws), max(w["p50"] for w in ws)],
            "p90": [min(w["p90"] for w in ws), max(w["p90"] for w in ws)],
            "p90_mean": sum(w["p90"] for w in ws) / len(ws),
            "p99": [min(w["p99"] for w in ws), max(w["p99"] for w in ws)],
            "dtAvg": [min(w["dtAvg"] for w in ws), max(w["dtAvg"] for w in ws)],
            "fps_min": min(1000.0 / w["dtAvg"] for w in ws),
            "jank33_max": max(w["jank33"] for w in ws), "jank50_max": max(w["jank50"] for w in ws),
        }
    st_w, st_e, st_l = stats(warm), stats(early), stats(late)
    st_mid, st_tail = stats(period(360.0, 420.0)), stats(period(600.0, 1e9))
    # Sliding 60-second windows over clean 100%-flight windows: for every 1 s start s, average the
    # dtAvg of clean flight windows whose reconstructed 5 s window starts in [s, s+60), then convert to fps.
    # (The fixed-minute buckets below are a display summary only, NOT the rolling 60 s check.)
    sliding = []
    for s in [i * 1.0 for i in range(0, 636)]:
        seg = [w for w in clean if s <= w["start"] < s + 60.0]
        if seg:
            mean_dt = sum(w["dtAvg"] for w in seg) / len(seg)
            sliding.append((1000.0 / mean_dt, s, len(seg)))
    min_slide = min(sliding, key=lambda x: x[0]) if sliding else None
    min_rolling_fps = min_slide[0] if min_slide else None
    buckets = {}
    for w in clean:
        b = int(w["start"] // 60.0)
        buckets.setdefault(b, []).append(w["dtAvg"])
    bucket_fps = {b: 1000.0 / (sum(v) / len(v)) for b, v in sorted(buckets.items())}
    min_bucket_fps = min(bucket_fps.values()) if bucket_fps else None
    passes = []
    if st_e and st_l:
        ratio_max = st_l["p90"][1] / st_e["p90"][1]
        ratio_mean = st_l["p90_mean"] / st_e["p90_mean"]
        passes.append(("late_p90_max<=1.10*early_p90_max", ratio_max <= 1.10, ratio_max))
        passes.append(("late_p90_mean<=1.10*early_p90_mean", ratio_mean <= 1.10, ratio_mean))
    else:
        ratio_max = ratio_mean = None
        passes.append(("early_and_late_windows_present", False, None))
    passes.append(("min_rolling_60s_fps>=27", (min_rolling_fps or 0.0) >= 27.0, min_rolling_fps))
    min_window_fps = min((1000.0 / w["dtAvg"] for w in clean), default=0.0)
    passes.append(("min_window_fps>=30 (±0.5)", min_window_fps >= 29.5, min_window_fps))
    passes.append(("unity_exceptions==0", exc == 0, exc))
    lines = []
    lines.append("PHASE 5 10-MINUTE THERMAL SOAK ANALYSIS")
    intervening = len(period(360.0, 420.0))
    post10 = len(period(600.0, 1e9))
    lines.append("window starts reconstructed from previous periodic flush timestamp (Phase0FrameProbe t = flush/window END)")
    lines.append("windows: total_clean=%d warmup(0-3min)=%d early(3-6min)=%d intervening(6-7min)=%d late(7-10min)=%d post(>=10min)=%d" % (
        len(clean), st_w["windows"] if st_w else 0, st_e["windows"] if st_e else 0,
        intervening, st_l["windows"] if st_l else 0, post10))
    assert ((st_w["windows"] if st_w else 0) + (st_e["windows"] if st_e else 0) + (st_l["windows"] if st_l else 0) + intervening + post10) == len(clean)
    for label, st in (("warmup", st_w), ("early", st_e), ("late", st_l)):
        if st:
            lines.append("  %-6s p50=%s p90=%s p90mean=%.2f p99=%s dtAvg=%s fpsMin=%.1f jank33max=%.1f jank50max=%.1f" % (
                label, st["p50"], st["p90"], st["p90_mean"], st["p99"], st["dtAvg"], st["fps_min"], st["jank33_max"], st["jank50_max"]))
    lines.append("  per-minute bucket avg fps (display only, clean flight windows): " + ", ".join("%d:%.1f" % (b, fps) for b, fps in bucket_fps.items()))
    if min_slide:
        lines.append("  sliding 60s min avg fps (clean flight windows with reconstructed window START in [s,s+60), 1s step): %.3f fps at s=%.0fs (%d windows)" % (
            min_slide[0], min_slide[1], min_slide[2]))
    for name, ok, val in passes:
        lines.append("  CHECK %-40s %s (value=%s)" % (name, "PASS" if ok else "FAIL", ("%.3f" % val) if isinstance(val, float) else val))
    lines.append("THERMAL_RESULT: " + ("PASS" if all(ok for _, ok, _ in passes) else "CHECK"))
    text = "\n".join(lines)
    if out_path:
        open(out_path, "w", encoding="utf-8").write(text + "\n")
    print(text)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    if sys.argv[1] == "probe":
        probe_cmd(sys.argv[2])
    elif sys.argv[1] == "matrix":
        matrix_cmd(sys.argv[2], sys.argv[3], sys.argv[4])
    elif sys.argv[1] == "thermal":
        thermal_cmd(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None)
    else:
        print(__doc__)
