"""One finished run's numbers, read from its ledger:  run_result.py save <LEDGER.md> [--same-run] | seed <LEDGER.md> | seed-app  (no network)

  save   Check the numbers and keep them in $QA_PROOF_HOME/results/<random id>.json. Does nothing unless
         $QA_PROOF_HOME/results.on exists. The first save writes a random run id into the ledger; saving that ledger
         again replaces its numbers. A number that is missing, unfilled or contradictory, or a bug another run already
         counted: exit 2, nothing saved, and the message names it. --same-run: the frozen commit moved, same run.
  seed   Mark this ledger's run, and its app, as already in the starting totals: never counted again.
  seed-app   Mark only this project's app that way: its new runs count, but it adds no new app.
The file holds 13 fields: counts, the tier, the skill's version and two random ids. No names, paths, commits or text.
State: $QA_PROOF_HOME, default ~/.claude/qa-proof.
"""
import hashlib
import json
import os
import re
import secrets
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lessons  # noqa: E402

COUNTS = ("fixed", "major", "planted", "caught_first", "caught", "monkey_min", "crashes", "escaped")
STATUSES = ("fixed", "closed", "dropped", "deferred", "decision", "accepted", "open")
RESULTS = ("Planted", "Caught first", "Caught after new tests", "Exit monkey min", "Exit crashes")


class LedgerError(ValueError):
    def __init__(self, field, why):
        super().__init__("%s: %s" % (field, why))
        self.field = field


def _tables(text):
    """[(section, header cells, [row cells])] for every table in the ledger."""
    out, section, inside = [], "", False
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("## "):
            section = line[3:].strip()
        if not line.startswith("|"):
            inside = False
            continue
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line)[1:-1]]
        if not inside:
            out.append((section, cells, []))
            inside = True
        elif any(c.strip(":- ") for c in cells):
            out[-1][2].append(cells)
    return out


def _table(tables, title):
    """The section's rows as [{column: cell}]; refuses a row whose cells don't line up with the header."""
    hit = [t for t in tables if t[0] == title]
    if len(hit) != 1:
        raise LedgerError(title, "need one table under '## %s', found %d" % (title, len(hit)))
    _, head, rows = hit[0]
    for r in rows:
        if len(r) != len(head):
            raise LedgerError(title, "row %s has %d cells, the header %d (write | inside a cell as \\|)" % (r[0] if r else "?", len(r), len(head)))
    return [dict(zip(head, r)) for r in rows]


def _commit(text, label):
    m = re.search(r"^[\s*_-]*%s at:?[\s*_`]*([0-9a-f]{7,40})\b" % label, text, re.M | re.I)
    if not m:
        raise LedgerError(label, "no commit recorded, so this run does not count yet")
    return m.group(1)[:7]


def _load(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def _word(cell):
    m = re.search(r"[A-Za-z]+", cell or "")
    return m.group(0).lower() if m else ""


def read(path):
    """The run's public numbers; raises LedgerError(field, why) rather than guess."""
    text = _load(path)
    _commit(text, "Release-ready")
    _commit(text, "Frozen")
    m = re.search(r"\btier \**(Light|Standard|Full)\b", text)
    if not m:
        raise LedgerError("tier", "not Light, Standard or Full")
    d = {"schema": 1, "tier": m.group(1)}
    with open(os.path.join(os.path.dirname(HERE), "VERSION"), encoding="utf-8") as f:
        d["skill"] = f.read().strip()

    tables = _tables(text)
    for section, head, _ in tables:
        if section != "Bugs" and {"Id", "Severity", "Status"} <= set(head):
            raise LedgerError("Bugs", "bug rows also stand under '%s': move them to the Bugs table" % section)
    d["fixed"] = d["major"] = 0
    seen = set()
    for b in _table(tables, "Bugs"):
        severity, status, name = _word(b.get("Severity")), b.get("Status", ""), b.get("Id", "").strip("*` ")
        if not name or name in seen:
            raise LedgerError("Bugs", "the id %s is missing or used twice" % (name or "of a row"))
        seen.add(name)
        if severity not in ("critical", "major", "minor", "flaky"):
            raise LedgerError("Bugs", "%s needs a severity: critical, major or minor" % name)
        if _word(status) not in STATUSES or re.search(r"\b(reopen|re-open|not fixed|partly|partially)", status, re.I):
            raise LedgerError("Bugs", "%s: start its status with one of: %s" % (name, ", ".join(STATUSES)))
        if severity in ("critical", "major") and _word(status) not in ("fixed", "closed", "dropped"):
            raise LedgerError("Bugs", "%s is %s and not fixed; the page says none are left open" % (name, severity))
        if _word(status) == "fixed" and severity != "flaky":
            d["fixed"] += 1
            d["major"] += severity != "minor"
    escapes = [e for e in _table(tables, "Escapes") if re.search(r"\d", e.get("Id", ""))]
    for e in escapes:
        if not any(re.search(r"\w", v) for k, v in e.items() if k.startswith("Change made")):
            raise LedgerError("Escapes", "%s has no change recorded" % e["Id"])

    table = _table(tables, "Results")
    if len(table) != 1:
        raise LedgerError("Results", "need one filled row")
    n = {}
    for col in RESULTS:
        if not re.match(r"\d{1,5}$", table[0].get(col, "")):
            raise LedgerError(col, "not a whole number: %s" % (table[0].get(col) or "empty"))
        n[col] = int(table[0][col])
    planted, first, caught = n["Planted"], n["Caught first"], n["Caught after new tests"]
    if not first <= caught <= planted or caught * 10 < planted * 9:
        raise LedgerError("Caught after new tests", "%d first, %d in the end, of %d planted (at least 9 in 10)" % (first, caught, planted))
    if n["Exit crashes"]:
        raise LedgerError("Exit crashes", "a release-ready run has 0")
    d.update(planted=planted, caught_first=first, caught=caught, monkey_min=n["Exit monkey min"], crashes=0,
             escaped=len(escapes))
    return d


def check(d):
    """Raise ValueError unless d is exactly one run's numbers: no other keys, no text where a number belongs."""
    shapes = {"run": r"[0-9a-f]{16}", "app": r"[0-9a-f]{8}", "skill": r"\d{1,3}\.\d{1,3}\.\d{1,3}", "tier": r"Light|Standard|Full"}
    if not isinstance(d, dict) or set(d) != set(shapes) | set(COUNTS) | {"schema"}:
        raise ValueError("not exactly the 13 fields")
    for k in COUNTS + ("schema",):
        if type(d[k]) is not int or not 0 <= d[k] <= 99999:
            raise ValueError("%s is not a count" % k)
    for k, rx in shapes.items():
        if not isinstance(d[k], str) or not re.fullmatch(rx, d[k]):
            raise ValueError("%s has the wrong form" % k)
    if d["schema"] != 1 or d["major"] > d["fixed"] or not d["caught_first"] <= d["caught"] <= d["planted"]:
        raise ValueError("the numbers contradict each other")


RUN_ID = re.compile(r"^Run id `([0-9a-f]{16})`", re.M)


def _app_key(path=None):
    return lessons.project_key(lessons.project_root(os.path.dirname(os.path.abspath(path)) if path else None))


def _bug_marks(text):
    """Local only: a fingerprint of each fixed bug (id and symptom), to notice one that another run already counted."""
    out = {}
    for section, head, rows in _tables(text):
        for r in rows if {"Id", "Status"} <= set(head) else []:
            b = dict(zip(head, r))
            if "fixed" in b.get("Status", "").lower():
                name = b["Id"].strip("*` ")
                out[hashlib.sha256((name + "|" + " ".join(b.get("Symptom", "").lower().split())).encode()).hexdigest()[:16]] = name
    return out


def _escape_ids(text):
    """Ids of the slipped defects a ledger lists, under any '## Escapes…' heading."""
    out = set()
    for section, head, rows in _tables(text):
        if section.startswith("Escapes") and "Id" in head:
            out |= {r[head.index("Id")].strip("*` ") for r in rows if len(r) == len(head)}
    return {e for e in out if re.search(r"\d", e)}


def _index(update):
    """Read the local index, let update(index) change it, write it back; one session at a time."""
    p = os.path.join(lessons.home(), "results-index.json")
    with lessons._locked(p):
        index = {"apps": {}, "runs": {}, "seed_apps": [], "seed_bugs": []}
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                index = json.load(f)
        out = update(index)
        lessons._write(p, json.dumps(index, indent=1, sort_keys=True) + "\n")
    return out


def seed(path=None):
    marks = sorted(_bug_marks(_load(path))) if path else []
    slipped = _escape_ids(_load(path)) if path else set()

    def mark(ix):
        app = ix["apps"].setdefault(_app_key(path), secrets.token_hex(4))
        if app not in ix["seed_apps"]:
            ix["seed_apps"].append(app)
        ix["seed_bugs"] = sorted(set(ix["seed_bugs"]) | set(marks))
        old = ix.setdefault("seed_escapes", {})
        old[app] = sorted(set(old.get(app, [])) | slipped)
    _index(mark)
    return "marked: already in the starting totals" + (" (%d bugs)" % len(marks) if path else "")


def save(path, same_run=False):
    if not os.path.exists(os.path.join(lessons.home(), "results.on")):
        return "results: off"
    text = _load(path)
    if re.search(r"^[\s*_]*Frozen at.*qa-bench/", text, re.M | re.I):
        return "results: a benchmark run is never counted"
    marks = _bug_marks(text)
    d = None

    def ids(ix):
        nonlocal d
        if marks and set(marks) <= set(ix["seed_bugs"]):
            return None
        d = read(path)
        frozen, m = _commit(text, "Frozen"), RUN_ID.search(text)
        run = m.group(1) if m else secrets.token_hex(8)
        old = ix["runs"].get(run)
        if old and old["frozen"] != frozen and not same_run:
            raise LedgerError("Frozen", "was %s, now %s. Same run: add --same-run. A new run: start a new ledger" % (old["frozen"], frozen))
        counted = set(ix["seed_bugs"])
        for other, r in ix["runs"].items():
            if other != run:
                counted |= set(r["bugs"])
        twice = sorted(marks[k] for k in marks if k in counted)
        if twice:
            raise LedgerError("Bugs", "already counted in an earlier run: %s. A new run starts a new ledger" % ", ".join(twice))
        app = ix["apps"].setdefault(_app_key(path), secrets.token_hex(4))
        slipped, before = _escape_ids(text), set(ix.get("seed_escapes", {}).get(app, []))
        for other, r in ix["runs"].items():
            if other != run and r.get("app") == app:
                before |= set(r.get("escapes", []))
        if slipped & before:
            raise LedgerError("Escapes", "already counted for this app: %s. List only this run's new ones there, with ids not used "
                              "before; older ones go in a table under another heading" % ", ".join(sorted(slipped & before)))
        if not m:  # before the index: a stop in between leaves a ledger that still knows its own run
            line = re.search(r"^[\s*_-]*Release-ready at.*$", text, re.M | re.I)
            lessons._write(path, text[:line.end()] + "\nRun id `%s` (written by `run_result.py`; a new run starts a new ledger)." % run + text[line.end():])
        ix["runs"][run] = {"frozen": frozen, "bugs": sorted(marks), "app": app, "escapes": sorted(slipped)}
        return run, app
    got = _index(ids)
    if not got:
        return "results: already in the starting totals"
    d["run"], d["app"] = got
    check(d)
    folder = os.path.join(lessons.home(), "results")
    os.makedirs(folder, exist_ok=True)
    lessons._write(os.path.join(folder, d["run"] + ".json"), json.dumps(d, sort_keys=True) + "\n")
    return "results: saved %d fixed (%d major), planted %d/%d, monkey %d min" % (d["fixed"], d["major"], d["caught"], d["planted"], d["monkey_min"])


def main(argv):
    same = "--same-run" in argv
    argv = [a for a in argv if a != "--same-run"]
    if argv != ["seed-app"] and (len(argv) != 2 or argv[0] not in ("save", "seed")):
        print(__doc__.split("\n\n")[0], file=sys.stderr)
        return 2
    try:
        print(save(argv[1], same) if argv[0] == "save" else seed(*argv[1:]))
    except (LedgerError, OSError) as e:
        print("results: nothing saved. %s" % e, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
