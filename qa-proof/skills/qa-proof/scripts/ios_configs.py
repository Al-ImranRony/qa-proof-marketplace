"""Run the project's existing UI tests under several device setups, model-free, in parallel, within a deadline.

  ios_configs.py run --deadline-min N [--parallel K] [--only Target/Suite ...]

Needs `configs on` in the settings file and the test products of S1's build (ios_test.sh's DerivedData); it never
builds. Setups come from `config <name> <model, - for spaces> [content_size=<v>] [lang=<l>] [region=<r>]
[appearance=dark]` lines; with none, the five defaults below. Each setup gets its own simulator (ios_sim.py).
Status per setup: pass, fail (tests ran and some failed), error (tests never ran: infra), skipped (deadline).
Writes docs/qa-proof/logs/configs/<name>/ and summary.tsv; prints one line per setup plus failure lines.
"""
import argparse
import glob
import os
import re
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULTS = [
    ("xxxl", "iPhone SE (3rd generation)", {"content_size": "accessibility-extra-extra-extra-large"}),
    ("rtl", "iPhone 16", {"lang": "ar", "region": "SA"}),
    ("de", "iPhone 16", {"lang": "de", "region": "DE"}),
    ("ipad", "iPad mini (A17 Pro)", {}),
    ("dark", "iPhone 16", {"appearance": "dark"}),
]
FAIL_RE = re.compile(r": error: |Test Case .* failed|crashed|Fatal error")


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read_settings(root):
    for f in ("qa-proof.md", os.path.join("docs", "qa-proof", "PROJECT.md")):
        p = os.path.join(root, f)
        if os.path.exists(p):
            block, on = [], False
            for line in open(p):
                if line.startswith("```qa-proof"):
                    on = True
                elif line.startswith("```"):
                    on = False
                elif on and line.strip() and not line.lstrip().startswith("#"):
                    block.append(line.strip())
            return block
    return []


def get(block, key):
    for l in block:
        parts = l.split(None, 1)
        if parts[0] == key:
            return parts[1] if len(parts) > 1 else ""
    return None


def setups(block):
    out = []
    for l in block:
        parts = l.split()
        if parts[0] == "config" and len(parts) >= 3:
            opts = dict(p.split("=", 1) for p in parts[3:] if "=" in p)
            out.append((parts[1], parts[2].replace("-", " "), opts))
    return out or DEFAULTS


def run(cmd, log=None):
    if log:
        with open(log, "a") as f:
            return subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT).returncode
    return subprocess.run(cmd, capture_output=True, text=True)


class Setup:
    def __init__(self, name, model, opts):
        self.name, self.model, self.opts = name, model, opts
        self.status, self.proc, self.device, self.note = "queued", None, model, ""
        self.start = self.end = None


def prepare(s, logdir):
    r = run([sys.executable, "-I", os.path.join(HERE, "ios_sim.py"), "ensure", s.name, s.model])
    udid = next((l[5:] for l in r.stdout.splitlines() if l.startswith("UDID=")), None)
    s.device = next((l[7:] for l in r.stdout.splitlines() if l.startswith("DEVICE=")), s.model)
    if not udid:
        return None
    log = os.path.join(logdir, "setup.log")
    run(["xcrun", "simctl", "boot", udid], log)
    run(["xcrun", "simctl", "bootstatus", udid, "-b"], log)
    run(["xcrun", "simctl", "ui", udid, "content_size", s.opts.get("content_size", "large")], log)
    run(["xcrun", "simctl", "ui", udid, "appearance", s.opts.get("appearance", "light")], log)
    return udid


def classify(log, rc):
    text = open(log, errors="replace").read() if os.path.exists(log) else ""
    labels = subprocess.run(["bash", os.path.join(HERE, "infra_label.sh"), log], capture_output=True,
                            text=True).stdout.strip()
    ex = re.findall(r"Executed (\d+) tests?, with (\d+) failures?", text)
    n, f = map(int, ex[-1]) if ex else (0, 0)
    if f:  # tests ran and failed: an app result, whatever else the log says
        return "fail", "%d tests, %d failures" % (n, f) + (" · " + labels if labels else "")
    if labels or not ex:
        return "error", labels
    if rc:  # nothing failed, yet xcodebuild did not succeed: the environment, not the app
        return "error", "exit %d with no failing test" % rc
    return "pass", "%d tests, %d failures" % (n, f)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("cmd", choices=["run"])
    p.add_argument("--deadline-min", type=float, required=True)
    p.add_argument("--parallel", type=int)
    p.add_argument("--only", nargs="*", default=[])
    a = p.parse_args(argv)
    root = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip() \
        or os.getcwd()
    os.chdir(root)
    block = read_settings(root)
    if get(block, "configs") != "on":
        print("device setups are off: add `configs on` to the settings file's config block")
        return 0
    cont, scheme = get(block, "ios_container"), get(block, "ios_scheme")
    if not cont or not scheme:
        print("set ios_container and ios_scheme in the settings file")
        return 2
    dd = os.environ.get("QA_DD") or os.path.expanduser(
        "~/Library/Developer/Xcode/DerivedData/QAProof-" + re.sub(r"[^A-Za-z0-9]", "-", scheme))
    if not glob.glob(os.path.join(dd, "Build", "Products", "*.xctestrun")):
        print("no test products in %s: run S1's build-for-testing (ios_test.sh) first" % dd)
        return 2
    kind = "-workspace" if cont.endswith(".xcworkspace") else "-project"
    target = get(block, "ios_uitest_target")
    sel = ["-only-testing:" + (o if "/" in o or not target else target + "/" + o) for o in a.only] or \
        (["-only-testing:" + target] if target else [])
    plan = get(block, "ios_testplan")
    k = a.parallel or int(get(block, "config_parallel") or 3)
    meter = get(block, "meter") == "on"
    base = os.path.join("docs", "qa-proof", "logs", "configs")
    todo = [Setup(*s) for s in setups(block)]
    lock, sem = threading.Lock(), threading.Semaphore(k)
    deadline = time.time() + a.deadline_min * 60
    stop = threading.Event()

    def work(s):
        with sem:
            if stop.is_set():
                return
            d = os.path.join(base, s.name)
            os.makedirs(d, exist_ok=True)
            log = os.path.join(d, "xcodebuild.log")
            open(log, "w").close()
            udid = prepare(s, d)
            if udid is None:
                s.status, s.note = "error", "no simulator"
                return
            if get(block, "fresh_start") == "on":  # first-install start state, on this setup's own simulator
                bid = get(block, "ios_bundle_id")
                run([sys.executable, "-I", os.path.join(HERE, "ios_sim.py"), "reset", udid, "--dd", dd]
                    + (["--bundle", bid] if bid else []), os.path.join(d, "setup.log"))
            cmd = ["xcodebuild", kind, cont, "-scheme", scheme, "-destination", "platform=iOS Simulator,id=" + udid,
                   "-derivedDataPath", dd] + (["-testPlan", plan] if plan else [])
            if "lang" in s.opts:
                cmd += ["-testLanguage", s.opts["lang"]]
            if "region" in s.opts:
                cmd += ["-testRegion", s.opts["region"]]
            rb = os.path.join(d, "result.xcresult")
            subprocess.run(["rm", "-rf", rb])
            cmd += sel + ["-resultBundlePath", rb, "test-without-building"]
            with lock:
                if stop.is_set():
                    return
                s.start, s.status = now(), "running"
                s.proc = subprocess.Popen(cmd, stdout=open(log, "a"), stderr=subprocess.STDOUT)
            rc = s.proc.wait()
            s.end = now()
            if s.status == "running":
                s.status, s.note = classify(log, rc)

    threads = [threading.Thread(target=work, args=(s,), daemon=True) for s in todo]
    for t in threads:
        t.start()
    while any(t.is_alive() for t in threads):
        if time.time() > deadline:
            with lock:
                stop.set()
                for s in todo:
                    if s.status in ("queued", "running"):
                        s.status = "skipped (deadline)"
                        if s.proc and s.proc.poll() is None:
                            s.proc.terminate()
            break
        time.sleep(0.2)
    for t in threads:
        t.join(timeout=10)
    os.makedirs(base, exist_ok=True)
    with open(os.path.join(base, "summary.tsv"), "w") as f:
        for s in todo:
            f.write("%s\t%s\t%s\t%s\n" % (s.name, s.status, s.device, s.note))
    if meter:
        with open(os.path.join("docs", "qa-proof", "logs", "timings.tsv"), "a") as f:
            for s in todo:
                if s.start:
                    f.write("%s\t%s\tconfig-%s\n" % (s.start, s.end or now(), s.name))
    for s in todo:
        print("%s: %s (%s)%s" % (s.name, s.status, s.device, " · " + s.note if s.note else ""))
        log = os.path.join(base, s.name, "xcodebuild.log")
        if s.status == "fail" and os.path.exists(log):
            lines = sorted({l.strip()[:300] for l in open(log, errors="replace") if FAIL_RE.search(l)})
            for l in lines[:20]:
                print("  " + l)
    print("summary: " + os.path.join(base, "summary.tsv"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
