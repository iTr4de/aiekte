"""Core: ingest, index, search, lint, ask, eval. Stdlib only."""
import hashlib, json, os, re, shutil, sqlite3, urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(os.environ.get("EXPERTWIKI_ROOT", "."))
RAW, WIKI, DB = ROOT / "raw", ROOT / "wiki", ROOT / ".index.sqlite"
LINK = re.compile(r"\[\[([^\]|#]+)")
MAX_WORDS = 1200

def init():
    for d in ["raw", "wiki/concepts", "wiki/entities", "wiki/sources", "wiki/analyses", "eval"]:
        (ROOT / d).mkdir(parents=True, exist_ok=True)
    for f, body in [("wiki/index.md", "---\ntitle: Index\ntype: index\nsources: []\n---\n# Index\n"),
                    ("wiki/log.md", "---\ntitle: Log\ntype: log\nsources: []\n---\n# Log\n")]:
        p = ROOT / f
        if not p.exists(): p.write_text(body)

def log(msg):
    with open(WIKI / "log.md", "a") as f: f.write(f"- {date.today()} {msg}\n")

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def ingest(files):
    RAW.mkdir(exist_ok=True)
    known = {sha(p) for p in RAW.iterdir() if p.is_file()}
    added = []
    for f in files:
        h = sha(f)
        if h in known: continue
        dst = RAW / Path(f).name
        shutil.copy2(f, dst); known.add(h); added.append(dst.name)
    if added: log("ingest " + ", ".join(added))
    return added

def parse(path):
    t = Path(path).read_text()
    meta, body = {}, t
    if t.startswith("---\n") and "\n---" in t[4:]:
        head, body = t[4:].split("\n---", 1)
        for line in head.splitlines():
            if ":" in line:
                k, v = line.split(":", 1); v = v.strip()
                if v.startswith("["):
                    v = [x.strip().strip("'\"") for x in v.strip("[]").split(",") if x.strip()]
                meta[k.strip()] = v
    return meta, body

def pages(): return sorted(p for p in WIKI.rglob("*.md"))
def slug(p): return p.relative_to(WIKI).with_suffix("").as_posix()

def index():
    if DB.exists(): DB.unlink()
    c = sqlite3.connect(DB)
    c.execute("CREATE VIRTUAL TABLE p USING fts5(slug, title, body)")
    for p in pages():
        m, b = parse(p)
        c.execute("INSERT INTO p VALUES (?,?,?)", (slug(p), m.get("title", ""), b))
    c.commit(); c.close()
    return len(pages())

def search(q, k=5):
    if not DB.exists(): index()
    terms = " OR ".join(re.findall(r"\w+", q)) or '""'
    c = sqlite3.connect(DB)
    rows = c.execute("SELECT slug, title, body FROM p WHERE p MATCH ? ORDER BY bm25(p) LIMIT ?", (terms, k)).fetchall()
    c.close()
    return rows

def lint():
    issues, slugs = [], {slug(p) for p in pages()}
    names = {s.split("/")[-1] for s in slugs} | slugs
    linked = set()
    for p in pages():
        m, b = parse(p); s = slug(p)
        for k in ("title", "type", "sources"):
            if k not in m: issues.append(f"{s}: missing frontmatter '{k}'")
        for src in m.get("sources", []) or []:
            if not (RAW / src).exists(): issues.append(f"{s}: source not in raw/: {src}")
        for l in LINK.findall(b):
            l = l.strip(); linked.add(l)
            if l not in names: issues.append(f"{s}: broken link [[{l}]]")
        if len(b.split()) > MAX_WORDS: issues.append(f"{s}: over {MAX_WORDS} words")
        if m.get("type") not in ("index", "log") and m.get("type") is not None and not m.get("sources"):
            issues.append(f"{s}: no sources")
    for s in slugs:
        if s in ("index", "log"): continue
        if s not in linked and s.split("/")[-1] not in linked: issues.append(f"{s}: orphan page")
    return issues

def llm(prompt):
    base = os.environ.get("LLM_BASE_URL", "http://localhost:11434/v1").rstrip("/")
    body = json.dumps({"model": os.environ.get("LLM_MODEL", "llama3.2"),
                       "messages": [{"role": "user", "content": prompt}], "temperature": 0}).encode()
    req = urllib.request.Request(base + "/chat/completions", body, {
        "Content-Type": "application/json", "Authorization": "Bearer " + os.environ.get("LLM_API_KEY", "none")})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)["choices"][0]["message"]["content"]

def ask(q, k=5):
    ctx = "\n\n".join(f"## [[{s}]] {t}\n{b}" for s, t, b in search(q, k))
    return llm("Answer using ONLY the wiki pages below. Cite pages as [[slug]]. "
               f"If the answer is not there, say so.\n\n{ctx}\n\nQuestion: {q}")

def evaluate(path, use_llm=False):
    res = []
    for line in Path(path).read_text().splitlines():
        if not line.strip(): continue
        q = json.loads(line); hits = search(q["question"])
        text = ask(q["question"]) if use_llm else " ".join(b for _, _, b in hits)
        kw = q.get("keywords", [])
        cov = sum(k.lower() in text.lower() for k in kw) / len(kw) if kw else 0.0
        res.append({"id": q.get("id"), "coverage": cov,
                    "retrieved": q.get("source_page") in [s for s, _, _ in hits]})
    n = len(res) or 1
    return {"n": len(res), "coverage": sum(r["coverage"] for r in res) / n,
            "retrieval": sum(r["retrieved"] for r in res) / n, "items": res}
