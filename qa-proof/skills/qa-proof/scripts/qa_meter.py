"""Tokens, dollars and machine minutes of a qa-proof run, read from Claude Code's own transcripts. No model calls.

Usage (times are ISO 8601; without a zone they are local time):
  qa_meter.py window --from T --to T [--dir D] [--main-only]     totals as JSON
  qa_meter.py stage <ledger> <stage> --from T --to T [--dir D]   append one row to the ledger's Cost table
  qa_meter.py close <ledger> --module M --tier T --from T --to T [--dir D]
                                                                 total row + one line in docs/qa-proof/history.tsv
  qa_meter.py agents --from T --to T [--dir D]                   per subagent: prompt start, tool calls, start, end
--dir defaults to ~/.claude/projects/<slug of the current folder>. Machine minutes come from
docs/qa-proof/logs/timings.tsv (written by ios_test.sh and quiet_run.sh when the settings say `meter on`).
"""
import argparse
import glob
import json
import os
import re
import sys
from collections import namedtuple
from datetime import datetime

# USD per million tokens: (input, output, cache read). Cache writes: 1.25x input (5-minute), 2x input (1-hour).
PRICES = {
    "fable": (8.00, 40.00, 0.20),
    "mythos": (8.00, 40.00, 0.20),
    "opus": (4.00, 20.00, 0.20),
    "sonnet": (2.00, 10.00, 0.10),
    "haiku": (0.10, 0.50, 0.005),
}
HAIKU_LONG = (0.50, 2.50, 0.025)  # Haiku requests whose prompt is over 100k tokens
HAIKU_LONG_AT = 100_000

Msg = namedtuple("Msg", "id model ts usage is_subagent agent_file tool_calls")
Usage = namedtuple("Usage", "fresh cache_write_5m cache_write_1h cache_read output")

COST_HEADER = ("## Cost\n\n| Stage | From | To | Wall min | Machine min | Opus fresh/write/read/out | "
               "Sonnet fresh/write/read/out | Haiku fresh/write/read/out | USD |\n|---|---|---|---|---|---|---|---|---|\n")


def project_slug(path):
    return re.sub(r"[^A-Za-z0-9]", "-", path)


def parse_time(s):
    d = datetime.fromisoformat(s.strip().replace("Z", "+00:00"))
    return d if d.tzinfo else d.astimezone()


def _files(dirs, main_only):
    out = []
    for d in dirs:
        out += [(p, False) for p in sorted(glob.glob(os.path.join(d, "*.jsonl")))]
        if not main_only:
            out += [(p, True) for p in sorted(glob.glob(os.path.join(d, "*", "subagents", "*.jsonl")))]
    return out


def load_messages(dirs, start, end, main_only=False):
    """Assistant messages in [start, end). One message can span several lines with the same id and usage:
    usage is counted once per id, tool calls are counted over all its lines."""
    seen = {}
    for path, sub in _files(dirs, main_only):
        with open(path, errors="replace") as f:
            for raw in f:
                try:
                    d = json.loads(raw)
                except ValueError:
                    continue
                m = d.get("message") if d.get("type") == "assistant" else None
                if not isinstance(m, dict) or "usage" not in m or not m.get("id") or not d.get("timestamp"):
                    continue
                ts = parse_time(d["timestamp"])
                if not (start <= ts < end):
                    continue
                tools = sum(1 for b in m.get("content") or [] if isinstance(b, dict) and b.get("type") == "tool_use")
                if m["id"] in seen:
                    seen[m["id"]] = seen[m["id"]]._replace(tool_calls=seen[m["id"]].tool_calls + tools)
                else:
                    seen[m["id"]] = Msg(m["id"], m.get("model") or "unknown", ts, m["usage"], sub, path, tools)
    return sorted(seen.values(), key=lambda x: x.ts)


def _split(u):
    total_w = u.get("cache_creation_input_tokens") or 0
    cc = u.get("cache_creation") or {}
    if cc:
        w5, w1 = cc.get("ephemeral_5m_input_tokens") or 0, cc.get("ephemeral_1h_input_tokens") or 0
    else:
        w5, w1 = 0, total_w  # no split recorded: in-session runs use the 1-hour cache
    return Usage(u.get("input_tokens") or 0, w5, w1, u.get("cache_read_input_tokens") or 0, u.get("output_tokens") or 0)


def sum_usage(msgs):
    out = {}
    for m in msgs:
        a = _split(m.usage)
        b = out.get(m.model, Usage(0, 0, 0, 0, 0))
        out[m.model] = Usage(*[x + y for x, y in zip(a, b)])
    return out


def _family(model):
    for k in PRICES:
        if k in model:
            return k
    return None


def _msg_cost(m):
    fam = _family(m.model)
    if fam is None:
        return 0.0
    u = _split(m.usage)
    inp, out, read = PRICES[fam]
    if fam == "haiku" and u.fresh + u.cache_write_5m + u.cache_write_1h + u.cache_read > HAIKU_LONG_AT:
        inp, out, read = HAIKU_LONG
    return (u.fresh * inp + u.cache_write_5m * inp * 1.25 + u.cache_write_1h * inp * 2
            + u.cache_read * read + u.output * out) / 1e6


def cost_usd(msgs):
    """Dollars at list prices. Takes messages, not sums: Haiku's long-prompt rate applies per request."""
    return sum(_msg_cost(m) for m in msgs)


def machine_minutes(timings_tsv, start, end):
    """Sum of row durations clipped to the window: simulator-minutes, so parallel runs add up."""
    if not os.path.exists(timings_tsv):
        return 0.0
    total = 0.0
    with open(timings_tsv) as f:
        for row in f:
            parts = row.rstrip("\n").split("\t")
            if len(parts) < 2:
                continue
            try:
                a, b = max(parse_time(parts[0]), start), min(parse_time(parts[1]), end)
            except ValueError:
                continue
            if b > a:
                total += (b - a).total_seconds() / 60
    return total


def totals(dirs, start, end, main_only=False, timings="docs/qa-proof/logs/timings.tsv"):
    msgs = load_messages(dirs, start, end, main_only)
    by = sum_usage(msgs)
    return {
        "from": start.isoformat(), "to": end.isoformat(),
        "wall_min": round((end - start).total_seconds() / 60, 1),
        "machine_min": round(machine_minutes(timings, start, end), 1),
        "models": {k: v._asdict() for k, v in by.items()},
        "tokens": sum(sum(v) for v in by.values()),
        "usd": round(cost_usd(msgs), 2),
        "messages": len(msgs),
        "unpriced_models": sorted({m.model for m in msgs if _family(m.model) is None}),
    }


def _cell(t, fam):
    v = [Usage(**u) for k, u in t["models"].items() if _family(k) == fam]
    if not v:
        return "-"
    s = Usage(*[sum(x) for x in zip(*v)])
    return "%d/%d/%d/%d" % (s.fresh, s.cache_write_5m + s.cache_write_1h, s.cache_read, s.output)


def _row(name, t):
    return "| %s | %s | %s | %s | %s | %s | %s | %s | %.2f |" % (
        name, t["from"][:16], t["to"][:16], t["wall_min"], t["machine_min"],
        _cell(t, "opus"), _cell(t, "sonnet"), _cell(t, "haiku"), t["usd"])


def append_cost_row(ledger, row):
    with open(ledger) as f:
        text = f.read()
    if "## Cost" not in text:
        text = text.rstrip("\n") + "\n\n" + COST_HEADER
    lines = text.splitlines()
    i = next(n for n, l in enumerate(lines) if l.startswith("## Cost"))
    j = i + 1
    while j < len(lines) and not lines[j].startswith("|"):
        j += 1
    while j < len(lines) and lines[j].startswith("|"):
        j += 1
    lines.insert(j, row)
    with open(ledger, "w") as f:
        f.write("\n".join(lines) + "\n")


STAGE_CELL = re.compile(r"^\|\s*(S\d)\s*\|\s*([^|]*?)\s*\|", re.M)


def stage_windows(dirs, start, end, ledger_name="LEDGER.md"):
    """(stage, start, end) per stage, from the run's own edits of its ledger's stage table: a stage starts the first
    time its row shows a status other than `not run`/`pending`, and ends the first time it shows `done`.
    No extra work for the orchestrator: it updates the stage table anyway."""
    first, done = {}, {}
    for path, _ in _files(dirs, False):
        with open(path, errors="replace") as f:
            for raw in f:
                if ledger_name not in raw or '"tool_use"' not in raw:
                    continue
                try:
                    d = json.loads(raw)
                    ts = parse_time(d.get("timestamp") or "")
                except (ValueError, AttributeError):
                    continue
                if not (start <= ts < end):
                    continue
                for b in (d.get("message") or {}).get("content") or []:
                    if not (isinstance(b, dict) and b.get("type") == "tool_use"):
                        continue
                    inp = b.get("input") or {}
                    if not str(inp.get("file_path", "")).endswith(ledger_name):
                        continue
                    text = inp.get("new_string") or inp.get("content") or ""
                    for st, status in STAGE_CELL.findall(text):
                        status = status.lower()
                        if status in ("", "not run", "pending") or status.startswith("not run"):
                            continue
                        if st not in first or ts < first[st]:
                            first[st] = ts
                        if status.startswith("done") and (st not in done or ts < done[st]):
                            done[st] = ts
    # a stage set straight to `done` (never `running`) has no measurable window: no row rather than a 0-minute one
    return sorted(((st, first[st], done[st]) for st in done if st in first and first[st] < done[st]),
                  key=lambda w: w[1])


def agents(dirs, start, end):
    out = []
    every = load_messages(dirs, start, end)
    for path, sub in _files(dirs, False):
        if not sub:
            continue
        first = ""
        with open(path, errors="replace") as f:
            for raw in f:
                try:
                    d = json.loads(raw)
                except ValueError:
                    continue
                if d.get("type") == "user":
                    c = (d.get("message") or {}).get("content")
                    first = c if isinstance(c, str) else " ".join(
                        b.get("text", "") for b in c or [] if isinstance(b, dict))
                    break
        msgs = [m for m in every if m.agent_file == path]
        if not msgs:
            continue
        out.append({"file": os.path.basename(path), "prompt": first.strip()[:80],
                    "tool_calls": sum(m.tool_calls for m in msgs),
                    "start": msgs[0].ts.isoformat(), "end": msgs[-1].ts.isoformat(),
                    "usd": round(cost_usd(msgs), 4)})
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("cmd", choices=["window", "stage", "close", "agents"])
    p.add_argument("args", nargs="*")
    p.add_argument("--from", dest="start", required=True)
    p.add_argument("--to", dest="end", required=True)
    p.add_argument("--dir", default=os.path.join(os.path.expanduser("~"), ".claude", "projects",
                                                 project_slug(os.getcwd())))
    p.add_argument("--main-only", action="store_true")
    p.add_argument("--module")
    p.add_argument("--tier")
    a = p.parse_args(argv)
    start, end = parse_time(a.start), parse_time(a.end)
    if a.cmd == "window":
        print(json.dumps(totals([a.dir], start, end, a.main_only), indent=1))
    elif a.cmd == "agents":
        print(json.dumps(agents([a.dir], start, end), indent=1))
    elif a.cmd == "stage":
        if len(a.args) != 2:
            p.error("stage needs <ledger> <stage>")
        append_cost_row(a.args[0], _row(a.args[1], totals([a.dir], start, end)))
    elif a.cmd == "close":
        if len(a.args) != 1 or not a.module or not a.tier:
            p.error("close needs <ledger> --module --tier")
        for st, s0, s1 in stage_windows([a.dir], start, end):
            append_cost_row(a.args[0], _row(st, totals([a.dir], s0, s1)))
        t = totals([a.dir], start, end)
        append_cost_row(a.args[0], _row("total", t))
        os.makedirs("docs/qa-proof", exist_ok=True)
        row = "%s\t%s\t%s\t%d\t%.2f\t%.1f\n" % (a.module, a.tier, end.date().isoformat(), t["tokens"],
                                                t["usd"], t["wall_min"] / 60)
        hist = "docs/qa-proof/history.tsv"
        old = []
        if os.path.exists(hist):
            with open(hist) as f:
                old = f.read().splitlines(True)
        if row not in old:  # closing the same run twice must not count it twice in the estimate
            with open(hist, "a") as f:
                f.write(row)
    return 0


if __name__ == "__main__":
    sys.exit(main())
