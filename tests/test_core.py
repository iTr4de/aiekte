import os, shutil, tempfile, unittest
from pathlib import Path

class T(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(); src = Path(__file__).resolve().parents[1]
        for x in ("wiki", "eval"): shutil.copytree(src / x, Path(self.d) / x)
        shutil.copy2(src / "sources.jsonl", self.d)
        os.environ["AIEKTE_ROOT"] = self.d
        import importlib, aiekte.core as c; self.c = importlib.reload(c)
    def tearDown(self): shutil.rmtree(self.d)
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

if __name__ == "__main__": unittest.main()
