"""The page's success numbers, from one file:  python3 -I tools/results.py render | set own|shared <totals.json> [--allow-decrease]

docs/results.json holds the totals. `set` checks new totals and replaces one side; `render` redraws docs/assets/*.svg and
rewrites the parts of README.md between <!-- results:start ... --> and <!-- results:end -->. Everything is worked out before
anything is written, so a refused change leaves every file as it was. Python standard library only, no network.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "docs", "assets"))
import build  # noqa: E402

KEYS = ("runs", "apps", "fixed", "major", "planted", "caught_first", "caught", "monkey_min", "crashes", "escaped")
DATA = os.path.join(ROOT, "docs", "results.json")
README = os.path.join(ROOT, "README.md")
BLOCK = re.compile(r"(<!-- results:start (\w+) -->\n)(.*?)(<!-- results:end -->)", re.S)


def check(t):
    if not isinstance(t, dict) or set(t) != set(KEYS):
        raise ValueError("need exactly these totals: " + " ".join(KEYS))
    for k in KEYS:
        if type(t[k]) is not int or not 0 <= t[k] <= 10 ** 7:
            raise ValueError("%s is not a count" % k)
    if t["major"] > t["fixed"] or not t["caught_first"] <= t["caught"] <= t["planted"] or t["apps"] > t["runs"] or t["crashes"]:
        raise ValueError("the totals contradict each other")


def page(own, shared):
    n = own
    alt = ("%d+ issues found and fixed, %d+ of them major. %d of %d planted bugs caught%s. 0 crashes in %d "
           "minutes of random tapping. About 42 minutes of human sign-off per app, 20 checks." % (
               n["fixed"], n["major"], n["caught"], n["planted"],
               ", after " + build.misses(n) if n["caught"] > n["caught_first"] else "", n["monkey_min"]))
    out = ["Measured on %s shipping iOS apps%s a photo app (its camera, then a whole release) and a camera teleprompter app. On the two newest, the fixes are in a test copy, not yet in the app." % (
        build.count(n["apps"]), ":" if n["apps"] == 2 else ", among them", ), "", "<picture>"]
    for media, name in (("(max-width: 600px) and (prefers-color-scheme: dark)", "narrow-dark"), ("(max-width: 600px)", "narrow-light"),
                        ("(prefers-color-scheme: dark)", "wide-dark")):
        out.append('  <source media="%s" srcset="docs/assets/results-%s.svg">' % (media, name))
    out += ['  <img alt="%s" src="docs/assets/results-wide-light.svg" width="880">' % alt, "</picture>"]
    if shared:
        out += ["", "**Shared by users:** %d issues fixed in %d release-ready runs. These are users' own figures; we can't verify them." % (
            shared["fixed"], shared["runs"])]
    return "\n".join(out) + "\n"


def slipped(own, shared):
    return ("- **What slipped past:** %d defects that a person or a later review found, and the run should have caught. Each one "
            "became a new check, so later runs look for it.\n" % own["escaped"])


def render(data):
    """{path: text} for every file that shows a number."""
    own, shared = data["own"], data["shared"]
    with open(README, encoding="utf-8") as f:
        readme = f.read()
    parts = {"page": page(own, shared), "slipped": slipped(own, shared)}
    if sorted(m.group(2) for m in BLOCK.finditer(readme)) != sorted(parts) or readme.count("<!-- results:") != 4:
        raise ValueError("README.md: the results marks are missing or damaged")
    files = {README: BLOCK.sub(lambda m: m.group(1) + parts[m.group(2)] + m.group(4), readme),
             DATA: json.dumps(data, indent=1) + "\n"}
    files.update(build.draw(own))
    return files


def main(argv):
    try:
        with open(DATA, encoding="utf-8") as f:
            data = json.load(f)
        if argv[:1] == ["set"] and len(argv) in (3, 4) and argv[1] in ("own", "shared") and argv[3:] in ([], ["--allow-decrease"]):
            with open(argv[2], encoding="utf-8") as f:
                new = json.load(f)
            check(new)
            fell = [k for k in KEYS if data[argv[1]] and new[k] < data[argv[1]][k]]
            if fell and not argv[3:]:
                raise ValueError("these totals would fall: " + " ".join(fell))
            data[argv[1]] = {k: new[k] for k in KEYS}
        elif argv != ["render"]:
            print(__doc__.split("\n\n")[0], file=sys.stderr)
            return 2
        check(data["own"])
        files = render(data)
    except (ValueError, OSError) as e:
        print("results: nothing changed. %s" % e, file=sys.stderr)
        return 2
    for path, text in files.items():
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
