"""Collects Phase 5 release-build facts directly from the final artifacts and device:
- APK/AAB size + SHA-256
- development-only probe string scan (ROCKET_FRAME_PROBE / Phase0FrameProbe) in APK vs release AAB
- APK badging/permissions via aapt2, AAB manifest permissions via apkanalyzer when available
- signing certificate summary (debug/local test key vs owner upload key pending)
- Addressables bundle sizes (per stage) from the APK/aa folder and Library build output
- installed package info from the device
Writes docs/real-hardware/phase5/apk-info.txt and release-build-info.txt.
"""
import hashlib
import os
import re
import subprocess
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
P5 = os.path.join(ROOT, "docs", "real-hardware", "phase5")
APK = os.path.join(ROOT, "Builds", "Android", "RocketGame-Development.apk")
AAB = os.path.join(ROOT, "Builds", "Android", "RocketGame-Release.aab")
ADB = r"C:\Users\rockz\AppData\Local\Android\Sdk\platform-tools\adb.exe"
SERIAL = "cmkr6px47pugmzlv"
AAPT2 = r"C:\Users\rockz\AppData\Local\Android\Sdk\build-tools\36.0.0\aapt2.exe"
APKANALYZER = r"C:\Users\rockz\AppData\Local\Android\Sdk\cmdline-tools\latest\bin\apkanalyzer.bat"
APKSIGNER = r"C:\Users\rockz\AppData\Local\Android\Sdk\build-tools\36.0.0\apksigner.bat"
JAVA_HOME_CANDIDATES = [r"C:\Program Files\Android\Android Studio\jbr",
                        r"C:\Program Files\Unity\Hub\Editor\6000.3.22f1\Editor\Data\PlaybackEngines\AndroidPlayer\OpenJDK"]
for _java_home in JAVA_HOME_CANDIDATES:
    if os.path.isdir(_java_home):
        os.environ["JAVA_HOME"] = _java_home
        break


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run(cmd, timeout=90):
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=timeout)
        out = p.stdout.decode("utf-8", errors="replace") + p.stderr.decode("utf-8", errors="replace")
        return p.returncode, out.strip()
    except Exception as exc:
        return -1, "ERROR: %s" % exc


def scan_zip(path, needles):
    hits = {n: [] for n in needles}
    total_comp = 0
    entries = 0
    with zipfile.ZipFile(path) as z:
        for info in z.infolist():
            entries += 1
            total_comp += info.compress_size
            if info.is_dir():
                continue
            data = z.read(info)
            for n in needles:
                if n in data:
                    hits[n].append((info.filename, data.count(n)))
    return entries, total_comp, hits


def main():
    lines = []
    dev_bytes = os.path.getsize(APK)
    dev_sha = sha256(APK)
    lines.append("FINAL DEVELOPMENT APK (BuildOptions.Development, includes dev-only Phase0FrameProbe diagnostics)")
    lines.append("path=Builds/Android/RocketGame-Development.apk")
    lines.append("bytes=%d (%.2f MiB / %.2f MB)" % (dev_bytes, dev_bytes / 1048576.0, dev_bytes / 1e6))
    lines.append("sha256=%s" % dev_sha)
    lines.append("built=%s" % __import__("datetime").datetime.fromtimestamp(os.path.getmtime(APK)).strftime("%Y-%m-%d %H:%M:%S"))
    entries, comp, hits = scan_zip(APK, [b"ROCKET_FRAME_PROBE", b"Phase0FrameProbe"])
    lines.append("zip_entries=%d sum_compress_bytes=%d" % (entries, comp))
    lines.append("probe_string_scan_APK: ROCKET=%s Phase0FrameProbe=%s" % (hits[b"ROCKET_FRAME_PROBE"][:4], hits[b"Phase0FrameProbe"][:4]))
    lines.append("")
    if os.path.exists(AAB):
        aab_bytes = os.path.getsize(AAB)
        aab_sha = sha256(AAB)
        lines.append("RELEASE AAB (BuildOptions.None, no development-only probe)")
        lines.append("path=Builds/Android/RocketGame-Release.aab")
        lines.append("bytes=%d (%.2f MiB / %.2f MB)" % (aab_bytes, aab_bytes / 1048576.0, aab_bytes / 1e6))
        lines.append("sha256=%s" % aab_sha)
        lines.append("built=%s" % __import__("datetime").datetime.fromtimestamp(os.path.getmtime(AAB)).strftime("%Y-%m-%d %H:%M:%S"))
        entries, comp, hits = scan_zip(AAB, [b"ROCKET_FRAME_PROBE", b"Phase0FrameProbe"])
        lines.append("zip_entries=%d sum_compress_bytes=%d" % (entries, comp))
        lines.append("probe_string_scan_AAB (must be empty): ROCKET=%s Phase0FrameProbe=%s" % (hits[b"ROCKET_FRAME_PROBE"], hits[b"Phase0FrameProbe"]))
        with zipfile.ZipFile(AAB) as z:
            names = z.namelist()
            lines.append("AAB contains base/manifest=%s base/dex=%s lib/arm64-v8a/libil2cpp.so=%s" % (
                any(n.startswith("base/manifest/AndroidManifest.xml") for n in names),
                sum(1 for n in names if n.startswith("base/dex/")),
                "base/lib/arm64-v8a/libil2cpp.so" in names))
        lines.append("")
    # aapt2 badging + permissions (APK)
    for label, args in (("aapt2 dump badging", [AAPT2, "dump", "badging", APK]),
                        ("aapt2 dump permissions", [AAPT2, "dump", "permissions", APK])):
        code, out = run(args)
        relevant = [ln for ln in out.splitlines() if re.search(r"package:|sdkVersion|targetSdkVersion|uses-permission|launchable-activity|native-code|application-label:", ln)]
        lines.append("%s (exit=%s):" % (label, code))
        lines.extend("  " + ln for ln in relevant[:20])
    # signing certificate info
    code, out = run([APKSIGNER, "verify", "--print-certs", APK])
    lines.append("apksigner verify --print-certs APK (exit=%s):" % code)
    lines.extend("  " + ln for ln in out.splitlines()[:12])
    if os.path.exists(AAB):
        with zipfile.ZipFile(AAB) as z:
            sig = [n for n in z.namelist() if n.startswith("META-INF/") and n.endswith((".RSA", ".DSA", ".EC"))]
        lines.append("AAB signature entries (jarsigner/Play upload signing still owner action): %s" % sig)
    lines.append("")
    # Addressables bundles inside APK
    lines.append("ADDRESSABLES BUNDLES IN APK (assets/aa/Android):")
    with zipfile.ZipFile(APK) as z:
        for info in sorted(z.infolist(), key=lambda i: i.filename):
            if info.filename.startswith("assets/aa/Android/") and not info.is_dir():
                lines.append("  %-90s %10d bytes" % (info.filename, info.file_size))
    lines.append("")
    # device installed info
    lines.append("DEVICE INSTALLED PACKAGE (adb -s %s):" % SERIAL)
    for cmd in ("dumpsys package com.RocketArcade.RocketArcade | grep -E 'versionName|versionCode|minSdk|targetSdk|lastUpdateTime|codePath|resourcePath|dataDir|primaryCpuAbi' | head -12",
                "pm path com.RocketArcade.RocketArcade",
                "dumpsys meminfo com.RocketArcade.RocketArcade | grep -E 'TOTAL PSS|TOTAL RSS' | head -2"):
        code, out = run([ADB, "-s", SERIAL, "shell", cmd])
        lines.append("$ " + cmd)
        lines.extend("  " + ln for ln in out.splitlines()[:12])
    # apkanalyzer AAB manifest permissions if supported
    if os.path.exists(AAB):
        code, out = run([APKANALYZER, "manifest", "permissions", AAB], timeout=120)
        lines.append("apkanalyzer manifest permissions AAB (exit=%s): %s" % (code, out.replace("\r", "").replace("\n", " | ")[:500]))
    text = "\n".join(lines) + "\n"
    open(os.path.join(P5, "apk-info.txt"), "w", encoding="utf-8").write(text)
    open(os.path.join(P5, "release-build-info.txt"), "w", encoding="utf-8").write(text)
    print(text)


if __name__ == "__main__":
    main()

