import os, re, shutil, tempfile, unittest
from pathlib import Path

class Base(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(); src = Path(__file__).resolve().parents[1]
        for x in ("wiki", "eval"): shutil.copytree(src / x, Path(self.d) / x)
        for x in ("sources.jsonl", "REVIEWS.md", "reviews.jsonl"):
            if (src / x).exists(): shutil.copy2(src / x, self.d)
        os.environ["AIEKTE_ROOT"] = self.d
        import importlib, aiekte.core as c; self.c = importlib.reload(c)
    def tearDown(self): shutil.rmtree(self.d)

class T(Base):
    def test_lint_clean(self): self.assertEqual(self.c.lint(), [])
    def test_search(self):
        self.c.index(); self.assertEqual(self.c.search("backlinks")[0][0], "concepts/llm-wiki")
    def test_search_sees_added_edited_and_deleted_pages(self):
        found = lambda q: [h[0] for h in self.c.search(q)]
        self.c.index(); p = Path(self.d) / "wiki/concepts/new.md"
        head = "---\ntitle: New\ntype: concept\nsources: []\n---\n"
        p.write_text(head + "zebrafish"); self.assertEqual(found("zebrafish"), ["concepts/new"])
        p.write_text(head + "marmalade"); self.assertEqual(found("zebrafish"), []); self.assertEqual(found("marmalade"), ["concepts/new"])
        p.rename(p.with_name("moved.md")); self.assertEqual(found("marmalade"), ["concepts/moved"])
        p.with_name("moved.md").unlink(); self.assertEqual(found("marmalade"), [])
    def test_search_rebuilds_old_format_index(self):
        import sqlite3
        c = sqlite3.connect(self.c.DB); c.execute("CREATE VIRTUAL TABLE p USING fts5(slug, title, body)"); c.commit(); c.close()
        self.assertEqual(self.c.search("backlinks")[0][0], "concepts/llm-wiki")
    def test_search_reuses_current_index(self):
        from unittest import mock
        self.c.index()
        with mock.patch.object(self.c, "index") as rebuild: self.c.search("backlinks")
        rebuild.assert_not_called()
    def test_eval(self):
        r = self.c.evaluate(Path(self.d) / "eval/questions.jsonl"); self.assertEqual(r["coverage"], 1.0); self.assertEqual(r["retrieval"], 1.0)
    def test_eval_command_fails_when_an_answer_disappears(self):
        import contextlib, io
        from aiekte import cli
        q = str(Path(self.d) / "eval/questions.jsonl"); p = Path(self.d) / "wiki/concepts/comparing-quantized-models.md"
        def run(*gate):
            with contextlib.redirect_stdout(io.StringIO()): return cli.main(["eval", "--file", q, *gate])
        gate = ("--min-retrieval", "0.8", "--min-coverage", "1.0")
        self.assertEqual(run(*gate), 0)
        p.write_text(p.read_text().replace("969", "many"))
        self.assertEqual(run("--min-retrieval", "0.8"), 0)  # the right page is still found
        self.assertEqual(run(*gate), 1)
    def test_ingest_dedup(self):
        f = Path(self.d) / "x.txt"; f.write_text("hello")
        self.assertEqual(self.c.ingest([f]), ["x.txt"]); self.assertEqual(self.c.ingest([f]), [])
    def test_ingest_registers_and_lint_requires_license(self):
        f = Path(self.d) / "x.txt"; f.write_text("hello")
        self.c.ingest([f], url="https://example.com/x")
        self.assertEqual(self.c.register()["x.txt"]["url"], "https://example.com/x")
        self.assertEqual(self.c.lint(), ["sources.jsonl: x.txt: missing license"])
    def test_ingest_rejects_name_collision(self):
        f = Path(self.d) / "x.txt"; f.write_text("one"); self.c.ingest([f])
        f.write_text("two")
        with self.assertRaises(ValueError): self.c.ingest([f])
        self.assertEqual((Path(self.d) / "raw/x.txt").read_text(), "one")
    def test_ingest_restores_missing_local_copy(self):
        f = Path(self.d) / "x.txt"; f.write_text("hello"); self.c.ingest([f])
        shutil.rmtree(Path(self.d) / "raw")
        self.assertEqual(self.c.ingest([f]), [])
        self.assertEqual((Path(self.d) / "raw/x.txt").read_text(), "hello")
    def test_lint_catches_broken(self):
        (Path(self.d) / "wiki/concepts/bad.md").write_text("---\ntitle: B\ntype: concept\nsources: [nope.md]\n---\n[[missing]]")
        txt = "\n".join(self.c.lint())
        for s in ("source not in sources.jsonl", "broken link", "orphan"): self.assertIn(s, txt)

class ReviewT(Base):
    """Runs on its own page and an empty registry, so real reviews and page edits cannot break it."""
    PAGE = "concepts/fixture"
    def setUp(self):
        super().setUp(); self.c.REVIEWS.unlink(missing_ok=True)
        for p in self.c.pages(): p.write_text(re.sub(r"^confidence: \w+$", "confidence: low", p.read_text(), count=1, flags=re.M))
        self.path = Path(self.d) / f"wiki/{self.PAGE}.md"
        self.path.write_text("---\ntitle: Fixture\ntype: concept\nsources: [arxiv-2609.02899]\nconfidence: low\n---\n# Fixture\n\n## First\n\nalpha\n\n## Second\n\nbeta\n")
        with open(Path(self.d) / "wiki/index.md", "a") as f: f.write(f"- [[{self.PAGE}]]\n")
        self.c.write_reviews()
    def review(self, **kw):
        args = {"page": self.PAGE, "reviewer": "Test Reviewer", "permission": "2026-01-02", "interest": "none declared", "on": "2026-01-02"}
        return self.c.add_review(**{**args, **kw})
    def edit(self, old, new):
        t = self.path.read_text(); self.assertIn(old, t); self.path.write_text(t.replace(old, new, 1))
    def blocked(self): self.c.write_reviews(); return any("needs a current whole-page" in i for i in self.c.lint())
    def test_section_review_is_outdated_only_when_its_section_changes(self):
        r = self.review(section="Second", source="arxiv-2609.02899", version="v2"); self.assertEqual(self.c.lint(), [])
        self.assertIn("arxiv-2609.02899 v2", self.c.REVIEWS_MD.read_text())
        self.edit("alpha", "changed"); self.assertTrue(self.c.is_current(r))
        self.edit("beta", "changed"); self.assertFalse(self.c.is_current(r))
        self.assertIn("REVIEWS.md: out of date, run: python -m aiekte reviews", self.c.lint())
        self.c.write_reviews(); self.assertEqual(self.c.lint(), [])
        self.assertIn("outdated: text changed since", self.c.REVIEWS_MD.read_text())
    def test_confidence_needs_a_current_whole_page_review(self):
        self.edit("confidence: low", "confidence: medium"); self.assertTrue(self.blocked())
        self.review(section="Second"); self.assertTrue(self.blocked())
        self.review(); self.assertFalse(self.blocked())
        self.review(reviewer="Second Reviewer", result="changes-requested"); self.assertTrue(self.blocked())
        self.review(reviewer="Second Reviewer"); self.assertFalse(self.blocked())
        self.edit("alpha", "changed"); self.assertTrue(self.blocked())
    def test_latest_review_is_chosen_by_date_not_by_order_of_entry(self):
        self.edit("confidence: low", "confidence: medium")
        self.review(on="2026-01-05", result="changes-requested")
        self.review(on="2026-01-04"); self.assertTrue(self.blocked())
        self.review(on="2026-01-06"); self.assertFalse(self.blocked())
    def test_review_rejects_bad_records(self):
        for kw in ({"permission": ""}, {"permission": "yes"}, {"interest": ""}, {"section": "No such section"}, {"page": "concepts/none"},
                   {"page": "../README"}, {"source": "none"}, {"result": "great"}, {"note": "write to a@example.com"}):
            with self.subTest(kw), self.assertRaises(ValueError): self.review(**kw)
        self.assertEqual(self.c.reviews(), [])
    def test_lint_reports_hand_edited_review(self):
        self.c.REVIEWS.write_text('{"page": "concepts/llm-wiki"}\n')
        self.assertIn("reviews.jsonl: line 1: missing permission", self.c.lint())

if __name__ == "__main__": unittest.main()
