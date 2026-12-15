"""Summarises a Phase 0.5 Desert soak from adb logcat probe output and minute-by-minute samples.
Usage: python Tools/RealHardware/analyze_soak.py <soak_logcat.txt> <soak_samples.txt>
"""
import datetime
import re
import sys


def parse_ts(ts):
    return datetime.datetime.strptime("2026-" + ts, "%Y-%m-%d %H:%M:%S.%f")


def main():
    log_path = sys.argv[1] if len(sys.argv) > 1 else r"docs/real-hardware/phase0.5/soak_logcat.txt"
    sample_path = sys.argv[2] if len(sys.argv) > 2 else r"docs/real-hardware/phase0.5/soak_samples.txt"
    log = open(log_path, encoding="utf-8", errors="ignore").read()
    samples = open(sample_path, encoding="utf-8", errors="ignore").read().splitlines()
    t0 = None
    for line in samples:
        m = re.search(r"ts=(\d\d:\d\d:\d\d)", line)
        if m:
            t0 = parse_ts("12-16 " + m.group(1) + ".000")
            break
    probes = re.findall(r"(\d\d-\d\d \d\d:\d\d:\d\d\.\d+).*ROCKET_FRAME_PROBE (.*)", log)
    starts = [p for p in probes if "event=flight_start" in p[1]]
    ends = [p for p in probes if "event=flight_end" in p[1]]
    exceptions = [ln for ln in log.splitlines() if "Exception" in ln and "Unity" in ln]
    rows = []
    for ts, payload in probes:
        if "reason=periodic" not in payload:
            continue
        m = re.search(
            r"context=(\w+) flightPct=([\d.]+) dtAvg=([\d.]+) jank17=([\d.]+) jank33=([\d.]+) jank50=([\d.]+) "
            r"frameN=(\d+) frame=([\d.]+)/([\d.]+)/([\d.]+) cpuN=(\d+) cpu=([\d.]+)/([\d.]+)/([\d.]+)", payload)
        if not m:
            continue
        elapsed = (parse_ts(ts) - t0).total_seconds() if t0 else 0.0
        rows.append({
            "elapsed": elapsed, "context": m.group(1), "flightPct": float(m.group(2)),
            "dtAvg": float(m.group(3)), "jank17": float(m.group(4)), "jank33": float(m.group(5)),
            "jank50": float(m.group(6)), "frameN": int(m.group(7)),
            "p50": float(m.group(8)), "p90": float(m.group(9)), "p99": float(m.group(10)),
            "cpuN": int(m.group(11)), "cpu50": float(m.group(12)), "cpu90": float(m.group(13)), "cpu99": float(m.group(14)),
        })
    print(f"flight_start={len(starts)} flight_end={len(ends)} unity_exceptions={len(exceptions)}")
    clean = [r for r in rows if r["context"] == "flight" and r["flightPct"] == 100.0]
    print(f"clean_full_flight_windows={len(clean)}")
    groups = [("warm-up 0-3min", 0, 180), ("early 3-6min", 180, 360), ("mid 6-7min", 360, 420), ("late 7-10min", 420, 600), ("tail >10min", 600, 9999)]
    total_grouped = 0
    for label, lo, hi in groups:
        sel = [r for r in clean if lo <= r["elapsed"] < hi]
        total_grouped += len(sel)
        if sel:
            print(f"{label}: windows={len(sel)} p50max={max(r['p50'] for r in sel):.1f} p90max={max(r['p90'] for r in sel):.1f} "
                  f"p99max={max(r['p99'] for r in sel):.1f} avgDt={sum(r['dtAvg'] for r in sel)/len(sel):.2f} "
                  f"jank33max={max(r['jank33'] for r in sel):.1f} jank50max={max(r['jank50'] for r in sel):.1f} "
                  f"cpu99max={max(r['cpu99'] for r in sel):.1f}")
        else:
            print(f"{label}: windows=0")
    print(f"grouped_clean_windows={total_grouped} (should equal {len(clean)})")
    if clean:
        print(f"all_clean p50={min(r['p50'] for r in clean):.1f}-{max(r['p50'] for r in clean):.1f} "
              f"p90={min(r['p90'] for r in clean):.1f}-{max(r['p90'] for r in clean):.1f} "
              f"p99={min(r['p99'] for r in clean):.1f}-{max(r['p99'] for r in clean):.1f} "
              f"jank33max={max(r['jank33'] for r in clean):.1f} jank50max={max(r['jank50'] for r in clean):.1f} "
              f"dtAvg={min(r['dtAvg'] for r in clean):.2f}-{max(r['dtAvg'] for r in clean):.2f}")
    print("--- minute samples ---")
    for line in samples:
        print(line)


if __name__ == "__main__":
    main()
