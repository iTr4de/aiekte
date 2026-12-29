import os, shutil, tempfile, unittest
from pathlib import Path

class T(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(); src = Path(__file__).resolve().parents[1]
        for x in ("wiki", "eval"): shutil.copytree(src / x, Path(self.d) / x)
        shutil.copy2(src / "sources.jsonl", self.d)
        os.environ["EXPERTWIKI_ROOT"] = self.d
        import importlib, expertwiki.core as c; self.c = importlib.reload(c)
    def tearDown(self): shutil.rmtree(self.d)
    def test_lint_clean(self): self.assertEqual(self.c.lint(), [])
    def test_search(self):
        self.c.index(); self.assertEqual(self.c.search("backlinks")[0][0], "concepts/llm-wiki")
    def test_eval(self):
        r = self.c.evaluate(Path(self.d) / "eval/questions.jsonl"); self.assertEqual(r["coverage"], 1.0); self.assertEqual(r["retrieval"], 1.0)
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
