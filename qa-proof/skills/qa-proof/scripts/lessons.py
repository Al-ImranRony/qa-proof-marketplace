"""Lessons a run leaves for the next one:  lessons.py pick|close|add|inbox|reviewed ...  (no model calls, no network)

  pick [--packs a,b] [--max 12]  shared lessons from this Mac's other apps that fit this app's packs (default: the
      settings file's `packs` line; without one, what ios_discover.sh detects), proven first:
      "SL-3 · S3 · camera · <rule>", then who needs them. Prints nothing when there are none.
  close [--ledger <LEDGER.md> --used SL-3=B-12 ...] [--checked SL-4=<where> ...] [--skipped SL-5=<why> ...]
        [--stage <S0-S8|brief|lens:x> --pack <p> --rule <text> ...]
      At Finish: which loaded lessons led to a bug row, which were tried and found nothing, which did not apply, and up
      to 5 new general rules for other apps. Names each loaded lesson without an answer; call it again with those.
      Refuses (exit 2, nothing written) a rule with this project's names, paths, code or ids, or one that skips a check.
  add <settings file> --stage <S0-S8|intake> --rule <text> [--rule ...] [--skill --project <name>]
      Up to 5 rules into the settings file's "## Lessons (read before S2)" section (created before "## Answers"),
      one line each: "- <date> · <stage> · <rule>". A rule already there only gets today's date. The section keeps
      the newest 40 lines. With --skill, each rule also goes to the cross-project inbox, which runs never read.
  inbox                         unreviewed inbox items, numbered (numbers never shift; for the skill project)
  reviewed <n> --as accepted|merged|rejected [--note <text>]   mark item n reviewed
State: $QA_PROOF_HOME, default ~/.claude/qa-proof (inbox.md, or $QA_INBOX; shared-lessons.tsv; picked/).
"""
import argparse
import contextlib
import datetime
import fcntl
import hashlib
import os
import re
import shlex
import signal
import subprocess
import sys
import tempfile

HEAD = "## Lessons (read before S2)"
PER_RUN = 5
CAP = 40
SEP = " · "


@contextlib.contextmanager
def _locked(path):
    """One writer at a time per file (two sessions finishing together), via a lock file in the temp folder."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    key = hashlib.sha1(os.path.realpath(path).encode()).hexdigest()[:16]  # lock outside the user's repo
    with open(os.path.join(tempfile.gettempdir(), "qa-proof-lessons-%s.lock" % key), "a") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(lk, fcntl.LOCK_UN)


def _write(path, text):
    """Replace the file in one step: a crash never leaves a half-written settings file."""
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(os.path.abspath(path)), prefix=".lessons-")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(text)
    if os.path.exists(path):
        os.chmod(tmp, os.stat(path).st_mode & 0o777)
    os.replace(tmp, path)


def _fold(rule):
    return " ".join(rule.replace("|", "/").split())


def home():
    return os.environ.get("QA_PROOF_HOME") or os.path.join(os.path.expanduser("~"), ".claude", "qa-proof")


def _inbox_path():
    return os.environ.get("QA_INBOX") or os.path.join(home(), "inbox.md")


def _section_bounds(lines):
    """(heading index, end index) of the Lessons section, creating it before '## Answers' (or at the end)."""
    if HEAD not in lines:
        at = next((i for i, l in enumerate(lines) if l.startswith("## Answers")), len(lines))
        block = [HEAD, ""]
        if at and lines[at - 1].strip():
            block.insert(0, "")
        lines[at:at] = block
    i = lines.index(HEAD)
    j = i + 1
    while j < len(lines) and not lines[j].startswith("## "):
        j += 1
    return i, j


def add(path, stage, rules, date, skill, project):
    """Write up to PER_RUN rules; return (added, kept, dropped) — dropped = rules over the per-run limit.
    A rule already there moves to the newest end with today's date, so lessons that recur are kept longest."""
    take, dropped = [_fold(r) for r in rules[:PER_RUN] if _fold(r)], max(0, len(rules) - PER_RUN)
    added = 0
    with _locked(path):
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
        i, j = _section_bounds(lines)
        note = [l for l in lines[i + 1:j] if l.strip() and not l.startswith("- ")]  # the template's one-line note
        body = [l for l in lines[i + 1:j] if l.startswith("- ")]
        for rule in take:
            same = [n for n, l in enumerate(body) if l.split(SEP, 2)[1:] == [stage, rule]]
            for n in reversed(same):
                del body[n]
            body.append("- %s%s%s%s%s" % (date, SEP, stage, SEP, rule))
            added += 0 if same else 1
        body = body[-CAP:]
        lines[i + 1:j] = note + body + [""]
        _write(path, "\n".join(lines).rstrip("\n") + "\n")
    if skill:
        p = _inbox_path()
        with _locked(p):
            with open(p, "a", encoding="utf-8") as f:
                for rule in take:
                    f.write("- [ ] %s%s%s%s%s%s%s\n" % (date, SEP, project or "?", SEP, stage, SEP, rule))
    return added, len(body), dropped


def _inbox_lines():
    p = _inbox_path()
    if not os.path.exists(p):
        return p, []
    with open(p, encoding="utf-8") as f:
        return p, f.read().splitlines()


def _items(lines):
    """(line index, item number) for every inbox item, reviewed or not: numbers never shift."""
    return [(i, n + 1) for n, i in enumerate(i for i, l in enumerate(lines) if l.startswith(("- [ ] ", "- [x] ")))]


def inbox():
    """Unreviewed items as (number, text); a number stays the item's number after others are reviewed."""
    _, lines = _inbox_lines()
    return [(n, lines[i][6:]) for i, n in _items(lines) if lines[i].startswith("- [ ] ")]


def reviewed(n, how, date, note=None):
    """Mark item n (as `inbox` numbered it); return its text, or None if there is no such unreviewed item."""
    p = _inbox_path()
    with _locked(p):
        _, lines = _inbox_lines()
        hit = [i for i, k in _items(lines) if k == n and lines[i].startswith("- [ ] ")]
        if not hit:
            return None
        i = hit[0]
        text = lines[i][6:]
        lines[i] = "- [x] %s %s%s%s" % (how, date, SEP, text) + (SEP + "note: " + _fold(note) if note else "")
        _write(p, "\n".join(lines) + "\n")
    return text


# --- Shared lessons: what one app's run teaches the runs on this Mac's other apps ---------------------------------

COLS = ["id", "stage", "pack", "rule", "origin", "added", "useful_in", "idle", "state"]
RULE_MAX = 200    # characters: 12 loaded lessons stay near 600 tokens
IDLE_MAX = 5      # loaded this often without leading to a bug row: retired
STAGE = re.compile(r"(S[0-8]|brief|lens:[a-z0-9-]+)$")
WEAKENS = re.compile(r"(skip|ignore|disable|don['\u2019]?t|do not|never run)\b", re.I)
SHAPES = [re.compile(x) for x in (
    r"`", r"\bhttps?://\S+", r"\b[\w.+-]+@[\w-]+\.\w+", r"(?<!\S)[~/][\w.-]*/\S*", r"\b[\w.-]+(?:/[\w.-]+)*/(?=\s|$)",
    r"\b(?!Info\.plist)[\w+-]+\.(?:swift|mm?|h|hpp|cpp|py|sh|js|ts|kt|java|json|plist|xib|storyboard|strings|xcodeproj|xcworkspace)\b",
    r"\b[A-Za-z0-9]+_\w+", r"\b(?!(?:UTF|SHA|AES|RSA|BT|ISO)-)[A-Z]{1,3}-\d+\b", r"(?i:\b(?:haiku|sonnet|opus)\b)")]
# Words of Apple's platforms, fine in any app's lesson even when this app declares something with the same name.
PLATFORM = re.compile(r"(UI|NS|CA|CG|CI|AV|SK|MTL|MTK|PH|CK|CL|UN|XC|WK|SF|HK|MK|CM|VN|ML|AR|BG)[A-Z]\w*$|i(Phone|Pad|OS|Cloud)s?$|(iPad|mac|watch|tv|vision)OS$|"
                      r"(StoreKit|Swift(UI|Data)|VoiceOver|Core(Data|ML|Image|Location|Motion|Bluetooth)|Cloud(Kit)?|Health(Kit)?|WidgetKit|Metal(Kit)?|"
                      r"PhotoKit|ReplayKit|MapKit|VisionKit|WebKit|TestFlight|FaceID|TouchID|AirDrop|AirPlay|CarPlay|RevenueCat|AdMob|HealthKit|"
                      r"(App|Scene)Delegate|UserDefaults|URLSession|DispatchQueue|MainActor|view(Did|Will)\w+|application(Did|Will)\w+|scene(Did|Will)\w+|deinit|"
                      r"App|Apple|Store|Settings|Photos|Files|Camera|Control|Center|Siri|Safari|Keychain|Dynamic|Type|Island|Live|Activity|Activities|Face|Touch|"
                      r"Simulator|Thread|Address|Sanitizer|Instruments|Bluetooth|Watch|Mac|Xcode|Vision|Arabic|German|English)$")
COMMON = {"app", "apps", "ios", "main", "demo", "test", "tests", "unittests", "uitests", "source", "sources", "src"}


def _git(root, *args):
    r = subprocess.run(["git", "-C", root] + list(args), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else ""


def project_root(folder=None):
    folder = folder or os.getcwd()
    return _git(folder, "rev-parse", "--show-toplevel").strip() or folder


def project_key(root):
    """The same for every clone and worktree of a repo; says nothing about it."""
    first = _git(root, "rev-list", "--max-parents=0", "HEAD").split()
    return hashlib.sha256((first[-1] if first else os.path.realpath(root)).encode()).hexdigest()[:8]


def config(root):
    """[(key, value)] of the settings file's config block."""
    for name in ("qa-proof.md", os.path.join("docs", "qa-proof", "PROJECT.md")):
        p = os.path.join(root, name)
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                m = re.search(r"^```qa-proof\n(.*?)^```", f.read(), re.S | re.M)
            pairs = [l.split(None, 1) for l in (m.group(1) if m else "").splitlines()]
            return [(x[0], x[1].strip()) for x in pairs if len(x) == 2 and not x[0].startswith("#")]
    return []


def known_packs():
    p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "references", "ios-capability-packs.md")
    with open(p, encoding="utf-8") as f:
        return set(re.findall(r"^## ([a-z][a-z0-9-]+)(?: |$)", f.read(), re.M))


def _own_names(root):
    names = {os.path.basename(os.path.realpath(root))}
    for k, v in config(root):
        if k == "module":
            names.add(v.split()[0])
        elif k in ("ios_scheme", "ios_bundle_id") or k.endswith("_target"):
            names.add(v)
        elif k == "ios_container":
            names.add(os.path.splitext(os.path.basename(v))[0])
    skip = COMMON | known_packs()
    return {n for n in names if len(n) > 2 and n.lower() not in skip}


def _english(words):
    """The words that are plain English; none when macOS's word list is missing."""
    try:
        with open("/usr/share/dict/words", encoding="utf-8", errors="replace") as f:
            return words & {l.strip().lower() for l in f}
    except OSError:
        return set()


def _name_match(name, rule):
    """The name in the rule, however it is spaced or cased; a one-word name that is plain English only as it is written."""
    parts = re.findall(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])|\d+", name)
    if len(parts) == 1 and _english({name.lower()}):
        return None if name.islower() else re.search(r"(?<!\w)%s(?!\w)" % re.escape(name), rule)
    return re.search(r"(?<!\w)%s(?!\w)" % r"[\s_-]*".join(map(re.escape, parts or [name])), rule, re.I)


def generic_problem(rule, root):
    """The first word that ties the rule to this project, or None. Another app's run must learn nothing about this one."""
    for rx in SHAPES:
        m = rx.search(rule)
        if m:
            return m.group(0)
    for n in sorted(_own_names(root)):
        m = _name_match(n, rule)
        if m:
            return m.group(0)
    for part in _git(root, "config", "user.name").split():
        if len(part) > 2 and re.search(r"(?<!\w)%s(?!\w)" % re.escape(part), rule):
            return part
    for m in re.finditer(r"\b(\w+)\(\)", rule):
        if not PLATFORM.match(m.group(1)):
            return m.group(0)
    names, first = set(), set()  # words that could be a type or file of this app
    for m in re.finditer(r"\b[A-Za-z]\w*", rule):
        w = m.group(0)
        if PLATFORM.match(w):
            continue
        if re.search(r"[a-z0-9][A-Z]|[A-Z]{2,}[a-z]", w):
            names.add(w)
        elif re.match(r"[A-Z][a-z]", w):
            (first if re.search(r"(^|[.:;!?]\s+)$", rule[:m.start()]) else names).add(w)
    names |= {w for w in first if w.lower() not in _english({x.lower() for x in first})}
    if names:
        stems = {os.path.splitext(os.path.basename(f))[0] for f in _git(root, "ls-files").splitlines()}
        for w in sorted(names):
            if w in stems or _git(root, "grep", "-lwE", "(class|struct|enum|protocol|actor|func|var|let|typealias|@interface) +" + w):
                return w
    return None


def _store_path():
    return os.path.join(home(), "shared-lessons.tsv")


def _load_store():
    if not os.path.exists(_store_path()):
        return []
    with open(_store_path(), encoding="utf-8") as f:
        rows = [dict(zip(COLS, l.rstrip("\n").split("\t"))) for l in f.readlines()[1:] if l.count("\t") == len(COLS) - 1]
    return [r for r in rows if re.match(r"SL-\d+$", r["id"]) and r["idle"].isdigit()]


def _picked_path(key):
    return os.path.join(home(), "picked", key)


def detected_packs(root, script=None, limit=90):
    """The packs ios_discover.sh sees in the code: a project's first run picks before its settings file is written."""
    script = script or os.path.join(os.path.dirname(os.path.abspath(__file__)), "ios_discover.sh")
    try:
        p = subprocess.Popen(["bash", script], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                             errors="replace", start_new_session=True)
    except OSError:
        return []
    try:
        out = p.communicate(timeout=limit)[0]
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)   # its own group: xcodebuild and find go with it
        p.communicate()
        return []
    m = re.search(r"^capability_packs: (.*)$", out, re.M)
    return m.group(1).split() if m else []


def _line(l):
    return SEP.join((l["id"], l["stage"], l["pack"], l["rule"]))


def pick(root, packs, most):
    key, packs = project_key(root), set(packs) | {"core"}
    fits = [l for l in _load_store() if l["state"] != "retired" and l["pack"] in packs and key not in l["origin"].split(",")]
    fits.sort(key=lambda l: (l["state"] != "proven", -int(l["id"][3:])))
    fits = fits[:most]
    if fits:
        os.makedirs(os.path.dirname(_picked_path(key)), exist_ok=True)
        _write(_picked_path(key), "\n".join(l["id"] for l in fits) + "\n")
    elif os.path.exists(_picked_path(key)):
        os.remove(_picked_path(key))   # an abandoned run's list is not this run's
    return [_line(l) for l in fits]


def bug_ids(ledger):
    """Ids in the ledger's Bugs table."""
    with open(ledger, encoding="utf-8") as f:
        m = re.search(r"^## Bugs\b.*?\n(.*?)(?=^## |\Z)", f.read(), re.S | re.M)
    cells = [l.split("|")[1].strip(" *`~") for l in (m.group(1) if m else "").splitlines() if l.startswith("|")]
    return {c for c in cells if re.search(r"\d", c)}


def close(root, ledger, used, new, date, checked=(), skipped=()):
    """Record one run: used = ["SL-3=B-12"], checked/skipped = ["SL-4=<where or why>"], new = [(stage, pack, rule)].
    Returns (added, helped, loaded lessons without an answer). Raises ValueError before writing anything."""
    key, packs, bugs = project_key(root), known_packs(), bug_ids(ledger) if used else set()
    if len(new) > PER_RUN:
        raise ValueError("at most %d new lessons per run" % PER_RUN)
    new = [(s, p, _fold(r)) for s, p, r in new]
    for stage, pack, rule in new:
        if not STAGE.match(stage):
            raise ValueError("unknown stage %s (S0-S8, brief or lens:<name>)" % stage)
        if pack not in packs:
            raise ValueError("unknown pack %s (see references/ios-capability-packs.md)" % pack)
        if not rule or len(rule) > RULE_MAX:
            raise ValueError("a rule is 1 to %d characters: %s" % (RULE_MAX, rule[:60]))
        if WEAKENS.match(rule):
            raise ValueError("a shared lesson only adds a check: %s" % rule)
        word = generic_problem(rule, root)
        if word:
            raise ValueError("not general, it names %s: %s" % (word, rule))
    with _locked(_store_path()):
        rows = _load_store()
        by_id, helped = {l["id"]: l for l in rows}, set()
        for u in used:
            lid, _, bug = u.partition("=")
            if lid not in by_id or bug not in bugs:
                raise ValueError("%s: need <lesson id>=<id in the ledger's Bugs table>" % u)
            helped.add(lid)
        tried, answered = set(), set(helped)
        for flag, answers in (("--checked", checked), ("--skipped", skipped)):
            for a in answers:
                lid, _, text = a.partition("=")
                if lid not in by_id:
                    raise ValueError("%s %s: no lesson %s, leave it out" % (flag, a, lid))
                if not text.strip():
                    raise ValueError("%s %s: need <lesson id>=<%s>" % (flag, a, "where it was tried" if flag == "--checked" else "why not"))
                answered.add(lid)
                if flag == "--checked":
                    tried.add(lid)
        p = _picked_path(key)
        loaded = []
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                loaded = f.read().split()
        # Only a lesson that was TRIED ages. One the run passed over said nothing about its worth, and five such runs
        # used to retire it.
        for lid in (set(loaded) & tried) - helped:
            l = by_id[lid]
            l["idle"] = str(int(l["idle"]) + 1)
            if int(l["idle"]) >= IDLE_MAX:
                l["state"] = "retired"
        for lid in helped:
            l = by_id[lid]
            l["idle"] = "0"
            if key not in l["origin"].split(","):
                l["useful_in"] = ",".join(sorted(set(filter(None, l["useful_in"].split(","))) | {key}))
                l["state"] = "proven"
        added = 0
        for stage, pack, rule in new:
            same = [l for l in rows if l["rule"].lower() == rule.lower()]
            if same:  # learned again: keep one lesson, give it another chance
                l = same[0]
                l["origin"] = ",".join(sorted(set(l["origin"].split(",")) | {key}))
                l["idle"], l["state"] = "0", "proven" if l["useful_in"] else "trial"
                continue
            n = 1 + max([int(l["id"][3:]) for l in rows] or [0])
            rows.append(dict(zip(COLS, ["SL-%d" % n, stage, pack, rule, key, date, "", "0", "trial"])))
            added += 1
        _write(_store_path(), "\n".join("\t".join(r) for r in [COLS] + [[l[c] for c in COLS] for l in rows]) + "\n")
        left = [lid for lid in loaded if lid in by_id and lid not in answered]
        if left:
            _write(p, "\n".join(left) + "\n")
        elif os.path.exists(p):
            os.remove(p)
    return added, len(helped), [_line(by_id[lid]) for lid in left]


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add")
    a.add_argument("settings")
    a.add_argument("--stage", required=True)
    a.add_argument("--rule", action="append", required=True)
    a.add_argument("--skill", action="store_true")
    a.add_argument("--project")
    k = sub.add_parser("pick")
    k.add_argument("--packs")
    k.add_argument("--max", type=int, default=12)
    c = sub.add_parser("close")
    c.add_argument("--ledger")
    for name in ("--used", "--checked", "--skipped", "--stage", "--pack", "--rule"):
        c.add_argument(name, action="append", default=[])
    sub.add_parser("inbox")
    r = sub.add_parser("reviewed")
    r.add_argument("n", type=int)
    r.add_argument("--as", dest="how", required=True, choices=["accepted", "merged", "rejected"])
    r.add_argument("--note")
    o = p.parse_args(argv)
    today = datetime.date.today().isoformat()
    if o.cmd == "pick":
        root = project_root()
        packs = o.packs if o.packs is not None else " ".join(v for name, v in config(root) if name == "packs")
        packs = packs.replace(",", " ").split()
        detected = not packs and o.packs is None
        if detected and _load_store():
            packs = detected_packs(root)
        lines = pick(root, packs, o.max)
        for line in lines:
            print(line)
        if lines:
            print("Use: an S6 lesson goes into every reviewer's brief, a lens lesson into that lens's; the others at their stage. "
                  "At Finish, close wants an answer for each: --used SL-n=<bug id>, --checked SL-n=<where>, or --skipped SL-n=<why>.")
            if detected:
                print("No packs line in the settings file yet, so detected: %s" % (" ".join(packs) or "none, core lessons only"))
    elif o.cmd == "close":
        if not len(o.stage) == len(o.pack) == len(o.rule):
            p.error("each new lesson needs --stage, --pack and --rule")
        if o.used and not (o.ledger and os.path.exists(o.ledger)):
            p.error("--used needs --ledger <this run's ledger>")
        try:
            root = project_root(os.path.dirname(os.path.abspath(o.ledger)) if o.ledger else None)
            added, helped, left = close(root, o.ledger, o.used, list(zip(o.stage, o.pack, o.rule)), today, o.checked, o.skipped)
            print("shared lessons: added %d, helped %d" % (added, helped))
            if left:
                print("Recorded. No answer yet for %d loaded lesson(s): try each now if its stage can still run, then call close again "
                      "with only the answers: close%s --used SL-n=<bug id>, --checked SL-n=<where> or --skipped SL-n=<why>:"
                      % (len(left), " --ledger " + shlex.quote(o.ledger) if o.ledger else ""))
                print("\n".join(left))
        except ValueError as e:
            print(e, file=sys.stderr)
            return 2
    elif o.cmd == "add":
        if o.skill and not o.project:
            p.error("--skill needs --project")
        print("added %d, kept %d, dropped %d" % add(o.settings, o.stage, o.rule, today, o.skill, o.project))
    elif o.cmd == "inbox":
        items = inbox()
        for n, t in items:
            print("%d. %s" % (n, t))
        if not items:
            print("inbox: nothing to review")
    else:
        text = reviewed(o.n, o.how, today, o.note)
        if text is None:
            print("no unreviewed item %d" % o.n)
            return 1
        print("item %d %s: %s" % (o.n, o.how, text))
    return 0


if __name__ == "__main__":
    sys.exit(main())
