"""python3 -I tools/test_results.py: one numbers file feeds every place on the page."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = dict(runs=3, apps=2, fixed=67, major=27, planted=30, caught_first=28, caught=30, monkey_min=90, crashes=0, escaped=11)
NEXT = dict(TODAY, runs=4, apps=3, fixed=76, major=30, planted=40, caught_first=37, caught=40, monkey_min=105)


class ResultsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = os.path.join(self.tmp.name, "r")
        shutil.copytree(ROOT, self.d, ignore=shutil.ignore_patterns(".git"))
        self.put("docs/results.json", json.dumps({"own": TODAY, "shared": None}))
        self.run_tool("render")

    def tearDown(self):
        self.tmp.cleanup()

    def get(self, p):
        with open(os.path.join(self.d, p), encoding="utf-8") as f:
            return f.read()

    def put(self, p, t):
        with open(os.path.join(self.d, p), "w", encoding="utf-8") as f:
            f.write(t)

    def run_tool(self, *args, ok=True):
        r = subprocess.run([sys.executable, "-I", "tools/results.py"] + list(args), cwd=self.d, capture_output=True, text=True)
        self.assertEqual(r.returncode == 0, ok, r.stderr)
        return r

    def set(self, who, totals, *extra, ok=True):
        self.put("new.json", json.dumps(totals))
        return self.run_tool("set", who, "new.json", *extra, ok=ok)

    def everything(self):
        return {p: self.get(p) for p in ["README.md", "docs/results.json"] + ["docs/assets/" + n for n in sorted(os.listdir(os.path.join(self.d, "docs/assets"))) if n.endswith(".svg")]}

    def test_todays_numbers_draw_todays_pictures(self):
        base = subprocess.run(["git", "show", "e266fbf:docs/assets/results-wide-light.svg"], cwd=ROOT, capture_output=True, text=True).stdout
        base = base.replace("major, none left open", "of them major")
        self.assertEqual(self.get("docs/assets/results-wide-light.svg"), base)

    def test_one_change_reaches_every_place(self):
        self.set("own", NEXT)
        for text in (self.get("README.md"), self.get("docs/assets/results-wide-light.svg"), self.get("docs/assets/results-narrow-dark.svg")):
            for part in ("76+", "30+", "105 min", "3 early misses became tests", "three shipping iOS apps"):
                self.assertTrue(part in text, part)
        self.assertIn("40 of 40 planted bugs", self.get("README.md"))
        self.assertIn("40 / 40", self.get("docs/assets/results-wide-dark.svg"))
        self.assertNotIn("67+", self.get("README.md"))

    def test_big_numbers_stay_inside_their_card(self):
        self.set("own", dict(NEXT, planted=1200, caught=1200, caught_first=1100, fixed=1500))
        for name, width in (("wide", 211 - 18), ("narrow", 194 - 14)):
            size = float(re.search(r'font-size="([\d.]+)"[^>]*>1200 / 1200<', self.get("docs/assets/results-%s-light.svg" % name)).group(1))
            self.assertLess(size * 0.56 * len("1200 / 1200"), width)

    def test_a_falling_total_changes_nothing(self):
        before = self.everything()
        r = self.set("own", dict(NEXT, fixed=66), ok=False)
        self.assertIn("fixed", r.stderr)
        self.assertEqual(self.everything(), before)
        self.set("own", dict(NEXT, fixed=66), "--allow-decrease")
        self.assertIn("66+", self.get("README.md"))

    def test_bad_numbers_change_nothing(self):
        before = self.everything()
        for bad in (dict(NEXT, fixed="76"), dict(NEXT, fixed=True), dict(NEXT, note="x"), {"fixed": 80}, dict(NEXT, major=99), [], dict(NEXT, crashes=1)):
            self.set("own", bad, ok=False)
        self.assertEqual(self.everything(), before)

    def test_only_the_marked_parts_of_the_readme_change(self):
        def outside(t):
            out, keep = [], True
            for l in t.splitlines():
                if "<!-- results:start" in l:
                    keep = False
                if keep:
                    out.append(l)
                if "<!-- results:end" in l:
                    keep = True
            return out
        before = outside(self.get("README.md"))
        self.set("own", NEXT)
        self.assertEqual(outside(self.get("README.md")), before)
        self.assertGreater(len(before), 200)

    def test_missing_marks_stop_before_anything_is_written(self):
        self.put("README.md", self.get("README.md").replace("<!-- results:end -->", "", 1))
        before = self.everything()
        self.set("own", NEXT, ok=False)
        self.assertEqual(self.everything(), before)

    def test_shared_runs_have_their_own_line_only_when_there_are_some(self):
        self.assertNotIn("Shared by users", self.get("README.md"))
        self.set("shared", dict(NEXT, runs=5, fixed=41))
        self.assertIn("**Shared by users:** 41 issues fixed in 5 release-ready runs", self.get("README.md"))
        self.assertIn("67+", self.get("README.md"))


if __name__ == "__main__":
    unittest.main()
