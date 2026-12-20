"""A dedicated simulator per name, reused across runs: ios_sim.py ensure <name> [<model>] [<ios-major>]

Prints UDID=<udid> and DEVICE=<model>, iOS <version>. The simulator is called QAProof-<name>; an existing one is
reused. No model: the newest iPhone. A model the newest iOS lacks: the newest iOS that has it; a model no iOS here has: the closest of
the same family (iPhone/iPad).
An iOS major this Mac lacks: the newest runtime. Every fallback is said on stderr.

ios_sim.py reset <udid> --dd <DerivedData> [--bundle <id>]  (settings line `fresh_start on`)
Makes the next test run a first install: terminates and uninstalls the app, resets its permissions and the
simulator keychain. Only on simulators named QAProof-...; anything else is left as is. The bundle id is --bundle,
else the one app (not *-Runner.app) in <DerivedData>/Build/Products/*-iphonesimulator. Prints one line starting
`fresh_start: ` and always exits 0: a skip never fails the test run.
"""
import glob
import json
import os
import plistlib
import subprocess
import sys
import time
from typing import Optional


def simctl(*a):
    return subprocess.run(["xcrun", "simctl", *a], capture_output=True, text=True, check=True).stdout


def _major(rt):
    return rt["version"].split(".")[0]


def _closest(wanted, types):
    fam = "iPad" if wanted.startswith("iPad") else "iPhone"
    same = [t for t in types if t.get("productFamily", fam) == fam or t["name"].startswith(fam)]
    if not same:
        return None
    words = wanted.split()

    def shared(t):
        n = 0
        for a, b in zip(words, t["name"].split()):
            if a != b:
                break
            n += 1
        return n
    return max(same, key=lambda t: (shared(t), -same.index(t)))


def ensure(name, model=None, major=None):
    d = json.loads(simctl("list", "-j", "devicetypes", "runtimes", "devices"))
    rts = sorted((r for r in d["runtimes"] if r.get("isAvailable") and ".iOS-" in r["identifier"]),
                 key=lambda r: [int(x) for x in r["version"].split(".")])
    if not rts:
        sys.exit("No iOS simulator runtime on this Mac")
    rt = rts[-1]
    if model and not major:  # keep the model: the newest runtime that has it, before any model fallback
        has = [r for r in rts if any(t["name"] == model for t in r.get("supportedDeviceTypes") or [])]
        if has:
            rt = has[-1]
    if major:
        match = [r for r in rts if _major(r) == str(major)]
        if match:
            rt = match[-1]
        else:
            print("iOS %s not available: using iOS %s" % (major, rt["version"]), file=sys.stderr)
    types = rt.get("supportedDeviceTypes") or d["devicetypes"]
    by_id = {t["identifier"]: t["name"] for t in d["devicetypes"] + types}
    full = "QAProof-" + name
    for dev in d.get("devices", {}).get(rt["identifier"], []):
        if dev.get("name") == full and dev.get("isAvailable", True):
            if not model or by_id.get(dev.get("deviceTypeIdentifier")) == model:
                print("UDID=" + dev["udid"])
                print("DEVICE=%s, iOS %s" % (by_id.get(dev.get("deviceTypeIdentifier"), "?"), rt["version"]))
                return
    if model:
        t = next((t for t in types if t["name"] == model), None)
        if t is None:
            t = _closest(model, types)
            if t is None:
                sys.exit("No %s simulator type for iOS %s" % (model, rt["version"]))
            print("%s not available for iOS %s: using %s" % (model, rt["version"], t["name"]), file=sys.stderr)
    else:
        t = next((t for t in types if t["name"].startswith("iPhone")), None)
        if t is None:
            sys.exit("No iPhone simulator type for iOS %s" % rt["version"])
    udid = simctl("create", full, t["identifier"], rt["identifier"]).strip()
    print("UDID=" + udid)
    print("DEVICE=%s, iOS %s" % (t["name"], rt["version"]))


def app_bundle_id(dd: str, configured: Optional[str]) -> Optional[str]:
    if configured:
        return configured
    ids = []
    for app in sorted(glob.glob(os.path.join(dd, "Build", "Products", "*-iphonesimulator", "*.app"))):
        if app.endswith("-Runner.app"):
            continue
        try:
            with open(os.path.join(app, "Info.plist"), "rb") as f:
                bid = plistlib.load(f).get("CFBundleIdentifier")
        except Exception:  # a broken plist raises parser errors of many types; a reset must never fail the test run
            continue
        if isinstance(bid, str) and bid and bid not in ids:  # the same app in Debug and Release is one app
            ids.append(bid)
    return ids[0] if len(ids) == 1 else None


def _timeout() -> float:
    try:
        return float(os.environ.get("QA_SIMCTL_TIMEOUT") or 180)
    except ValueError:
        return 180.0


def _try(*a) -> int:
    """simctl exit code; 1 when it cannot run or outlives QA_SIMCTL_TIMEOUT seconds (a hung boot must not stall a run)."""
    try:
        return subprocess.run(["xcrun", "simctl", *a], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                              timeout=_timeout()).returncode
    except (OSError, subprocess.TimeoutExpired):
        return 1


def _name(udid: str) -> str:
    try:
        devs = json.loads(simctl("list", "-j", "devices")).get("devices", {})
    except (subprocess.CalledProcessError, ValueError):
        return udid
    for group in devs.values():
        for dev in group:
            if dev.get("udid") == udid:
                return dev.get("name") or udid
    return udid


def reset(udid: str, bundle: str) -> str:
    name = _name(udid)
    if not name.startswith("QAProof-"):
        line = "fresh_start: skipped (%s is not a QAProof simulator)" % name
    else:
        _try("boot", udid)
        if _try("bootstatus", udid, "-b"):
            line = "fresh_start: skipped (simulator did not boot)"
        else:
            t0 = time.monotonic()  # the boot is not the reset's cost: the test run would have booted it anyway
            _try("terminate", udid, bundle)
            _try("uninstall", udid, bundle)
            _try("privacy", udid, "reset", "all", bundle)
            _try("keychain", udid, "reset")
            line = "fresh_start: %s reset on %s (%ds)" % (bundle, name, round(time.monotonic() - t0))
    print(line)
    return line


def _reset_cli(argv):
    if not argv or argv[0].startswith("-") or "--dd" not in argv[:-1]:
        sys.exit("usage: ios_sim.py reset <udid> --dd <DerivedData> [--bundle <id>]")
    opt = dict(zip(argv[1::2], argv[2::2]))
    udid, dd = argv[0], opt.get("--dd", "")
    name = _name(udid)
    if not name.startswith("QAProof-"):  # say so before anything else: a user's simulator is never ours to reset
        print("fresh_start: skipped (%s is not a QAProof simulator)" % name)
        return
    bundle = app_bundle_id(dd, opt.get("--bundle"))
    if bundle is None:
        n = len([a for a in glob.glob(os.path.join(dd, "Build", "Products", "*-iphonesimulator", "*.app"))
                 if not a.endswith("-Runner.app")])
        print("fresh_start: skipped (set ios_bundle_id: found %d apps)" % n)
        return
    reset(udid, bundle)


def main(argv):
    if argv and argv[0] == "reset":
        _reset_cli(argv[1:])
        return
    if len(argv) < 2 or argv[0] != "ensure":
        sys.exit(__doc__.splitlines()[0])
    ensure(argv[1], argv[2] if len(argv) > 2 and argv[2] else None, argv[3] if len(argv) > 3 else None)


if __name__ == "__main__":
    main(sys.argv[1:])
