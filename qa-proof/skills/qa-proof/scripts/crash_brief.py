#!/usr/bin/env python3
"""The cause of app crashes from macOS crash reports written since a time (no model calls, no network).

crash_brief.py --since <ISO-8601 UTC> [--sim <simulator UDID>] [--dir <folder>] [--max N]

A crashed test host only shows up in the xcodebuild log as "Restarting after unexpected exit"; the cause is in a
crash report (.ips) in ~/Library/Logs/DiagnosticReports (simulator apps report there too). For each report newer
than --since, newest first: the exception, the crashing thread's queue and its top frames. With --sim, only apps that
ran on that simulator (other crashes on the Mac are left out).
"""
import argparse
import datetime
import glob
import json
import os
import sys

FRAMES = 8


def _since(text):
    t = datetime.datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ")
    return t.replace(tzinfo=datetime.timezone.utc).timestamp()


def _read(path):
    """(header, body) of an .ips crash report, or None if it is not one."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            first, rest = f.readline(), f.read()
        return json.loads(first), json.loads(rest)
    except (OSError, ValueError):
        return None


def brief(path, header, body):
    exc = body.get("exception") or {}
    lines = [("crash: %s · %s %s" % (os.path.basename(path), exc.get("type", "?"), exc.get("signal", ""))).rstrip()]
    why = (body.get("termination") or {}).get("indicator") or exc.get("subtype")
    if why:
        lines.append("  reason: %s" % why)
    threads = body.get("threads") or []
    n = body.get("faultingThread", 0)
    if not isinstance(n, int) or not 0 <= n < len(threads):
        return lines
    thread, images = threads[n], body.get("usedImages") or []
    if thread.get("queue") or thread.get("name"):
        lines.append("  thread: %s" % (thread.get("queue") or thread.get("name")))
    for fr in (thread.get("frames") or [])[:FRAMES]:
        i = fr.get("imageIndex")
        image = images[i].get("name", "?") if isinstance(i, int) and 0 <= i < len(images) else "?"
        lines.append("    %s  %s" % (image, fr.get("symbol", "?")))
    return lines


def main(argv):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--since", required=True)
    p.add_argument("--dir", default=os.path.expanduser("~/Library/Logs/DiagnosticReports"))
    p.add_argument("--max", type=int, default=3)
    p.add_argument("--sim", default="")
    a = p.parse_args(argv)
    since = _since(a.since)
    found = [(os.path.getmtime(f), f) for f in glob.glob(os.path.join(a.dir, "*.ips")) if os.path.getmtime(f) >= since]
    shown = 0
    for _, path in sorted(found, reverse=True):
        got = _read(path)
        if not got or str(got[0].get("bug_type", "309")) != "309":  # 309 = app crash; skip hangs, jetsam, others
            continue
        if a.sim and "/Devices/%s/" % a.sim not in str(got[1].get("procPath", "")):
            continue
        print("\n".join(brief(path, *got)))
        shown += 1
        if shown >= a.max:
            break
    if shown == 0:
        print("crash reports: none written since %s in %s" % (a.since, a.dir))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
