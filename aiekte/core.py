"""Core: ingest, index, search, lint, review, ask, eval. Stdlib only."""
import hashlib, json, os, re, shutil, sqlite3, urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(os.environ.get("AIEKTE_ROOT", "."))
RAW, WIKI, DB = ROOT / "raw", ROOT / "wiki", ROOT / ".index.sqlite"
REG = ROOT / "sources.jsonl"
REVIEWS, REVIEWS_MD = ROOT / "reviews.jsonl", ROOT / "REVIEWS.md"
LINK = re.compile(r"\[\[([^\]|#]+)")
MAX_WORDS = 1200
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
RESULTS = ("confirmed", "changes-requested")
REVIEW_FIELDS = ("page", "section", "reviewer", "date", "result", "interest", "permission", "sha256")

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

def register():
    """Public source register: id -> metadata. The files themselves stay local in raw/."""
    if not REG.exists(): return {}
    rows = [json.loads(l) for l in REG.read_text().splitlines() if l.strip()]
    return {r["id"]: r for r in rows}

def ingest(files, url="", license="", title=""):
    if (url or title) and len(files) > 1:
        raise ValueError("--url and --title describe one source; ingest files one at a time")
    RAW.mkdir(exist_ok=True)
    reg = register(); known = {r.get("sha256"): r["id"] for r in reg.values()}
    added = []
    for f in files:
        h, name = sha(f), Path(f).name
        if h in known:  # registered already: restore the local copy if a fresh checkout lacks it
            dst = RAW / known[h]
            if not dst.exists(): shutil.copy2(f, dst)
            elif sha(dst) != h: raise ValueError(f"local copy differs from registered source: {known[h]}")
            continue
        dst = RAW / name
        if name in reg or (dst.exists() and sha(dst) != h):
            raise ValueError(f"source id already used by different content: {name}")
        if not dst.exists(): shutil.copy2(f, dst)
        row = {"id": name, "title": title or name, "url": url, "license": license,
               "accessed": str(date.today()), "sha256": h}
        with open(REG, "a") as out: out.write(json.dumps(row, ensure_ascii=False) + "\n")
        known[h] = name; reg[name] = row; added.append(name)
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

def fingerprint():
    """Hash of every page path and its content, to detect added, edited, renamed or deleted pages."""
    return hashlib.sha256("\n".join(f"{slug(p)} {sha(p)}" for p in pages()).encode()).hexdigest()

def index_is_current():
    if not DB.exists(): return False
    c = sqlite3.connect(DB)
    try: row = c.execute("SELECT fingerprint FROM meta").fetchone()
    except sqlite3.DatabaseError: return False  # built by an older version, or unreadable
    finally: c.close()
    return row is not None and row[0] == fingerprint()

def index():
    if DB.exists(): DB.unlink()
    seen = fingerprint()  # taken first: a page edited during the build triggers another rebuild
    c = sqlite3.connect(DB)
    c.execute("CREATE VIRTUAL TABLE p USING fts5(slug, title, body)")
    for p in pages():
        m, b = parse(p)
        c.execute("INSERT INTO p VALUES (?,?,?)", (slug(p), m.get("title", ""), b))
    c.execute("CREATE TABLE meta (fingerprint TEXT)")
    c.execute("INSERT INTO meta VALUES (?)", (seen,))
    c.commit(); c.close()
    return len(pages())

def search(q, k=5):
    if not index_is_current(): index()
    terms = " OR ".join(re.findall(r"\w+", q)) or '""'
    c = sqlite3.connect(DB)
    rows = c.execute("SELECT slug, title, body FROM p WHERE p MATCH ? ORDER BY bm25(p) LIMIT ?", (terms, k)).fetchall()
    c.close()
    return rows

def section_text(page, section=""):
    """Text of a page without its frontmatter, or of one '## ' section. None if it does not exist."""
    path = WIKI / f"{page}.md"
    if path not in pages(): return None
    body = parse(path)[1].strip()
    if not section: return body
    for part in re.split(r"^(?=## )", body, flags=re.M):
        if part.splitlines()[:1] == [f"## {section}"]: return part.strip()
    return None

def text_sha(text): return hashlib.sha256(text.encode()).hexdigest()

def reviews():
    if not REVIEWS.exists(): return []
    return [json.loads(l) for l in REVIEWS.read_text().splitlines() if l.strip()]

def is_current(r):
    """True while the reviewed text is unchanged."""
    text = section_text(r["page"], r["section"])
    return text is not None and text_sha(text) == r["sha256"]

def review_issues(r):
    missing = [k for k in REVIEW_FIELDS if k not in r or (k != "section" and not r[k])]
    if missing: return [f"missing {k}" for k in missing]
    out = []
    for k in ("date", "permission"):
        try: date.fromisoformat(r[k])
        except (TypeError, ValueError): out.append(f"{k} is not a YYYY-MM-DD date")
    if r["result"] not in RESULTS: out.append(f"result must be one of {', '.join(RESULTS)}")
    if section_text(r["page"]) is None: out.append(f"no such page: {r['page']}")
    if r.get("source") and r["source"] not in register(): out.append(f"source not in sources.jsonl: {r['source']}")
    if EMAIL.search(json.dumps(r)): out.append("contains an email address")
    return out

def add_review(page, reviewer, permission, interest, section="", result="confirmed", on="", source="", version="", note=""):
    """Record a review of the text as it is now. Do this before editing the page."""
    text = section_text(page, section)
    if text is None: raise ValueError(f"no such page or section: {page} {section}".rstrip())
    r = {"page": page, "section": section, "reviewer": reviewer, "date": on or str(date.today()), "result": result,
         "source": source, "source_version": version, "interest": interest, "note": note,
         "permission": permission, "sha256": text_sha(text)}
    issues = review_issues(r)
    if issues: raise ValueError("; ".join(issues))
    with open(REVIEWS, "a") as f: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    write_reviews()
    return r

def fully_reviewed(page, rows):
    """A current whole-page confirmation, and nobody's latest review of the current text asks for changes."""
    mine = sorted((r for r in rows if r["page"] == page and is_current(r)), key=lambda r: date.fromisoformat(r["date"]))
    latest = {(r["reviewer"], r["section"]): r["result"] for r in mine}  # same date: the later record wins
    return "changes-requested" not in latest.values() and any(not s for _, s in latest)

def render_reviews():
    cell = lambda v: " ".join(str(v).split()).replace("|", "\\|")
    rows = reviews()
    out = ["# Expert reviews", "", "Generated by `python -m aiekte reviews` from `reviews.jsonl`. Do not edit by hand.", "",
           "A review covers only the part named. It is outdated once that part of the page changes. "
           "Reviewers are named with their permission; a review is not an endorsement of the project.", ""]
    for p in pages():
        s, m = slug(p), parse(p)[0]
        if m.get("type") in ("index", "log"): continue
        out += [f"## [{m.get('title', s)}](wiki/{s}.md)", "", f"Confidence: {m.get('confidence', 'not set')}", ""]
        mine = [r for r in rows if r.get("page") == s and not review_issues(r)]
        if not mine: out += ["No expert review yet.", ""]; continue
        out += ["| Part | Reviewer | Date | Result | Checked against | Declared interest | Note | Status |", "|---|---|---|---|---|---|---|---|"]
        for r in mine:
            out.append("| " + " | ".join(cell(v) for v in (
                r["section"] or "Whole page", r["reviewer"], r["date"], r["result"].replace("-", " "),
                " ".join(x for x in (r.get("source"), r.get("source_version")) if x) or "not stated", r["interest"],
                r.get("note") or "", "current" if is_current(r) else "outdated: text changed since")) + " |")
        out.append("")
    return "\n".join(out)

def write_reviews(): REVIEWS_MD.write_text(render_reviews())

def lint():
    issues, slugs = [], {slug(p) for p in pages()}
    reg = register()
    for r in reg.values():
        if not str(r.get("url", "")).startswith(("http://", "https://")):
            issues.append(f"sources.jsonl: {r['id']}: missing url")
        if not r.get("license"): issues.append(f"sources.jsonl: {r['id']}: missing license")
    names = {s.split("/")[-1] for s in slugs} | slugs
    rows, valid = reviews(), []
    for i, r in enumerate(rows, 1):
        bad = review_issues(r); issues += [f"reviews.jsonl: line {i}: {b}" for b in bad]
        if not bad: valid.append(r)
    if not REVIEWS_MD.exists() or REVIEWS_MD.read_text() != render_reviews():
        issues.append("REVIEWS.md: out of date, run: python -m aiekte reviews")
    linked = set()
    for p in pages():
        m, b = parse(p); s = slug(p)
        for k in ("title", "type", "sources"):
            if k not in m: issues.append(f"{s}: missing frontmatter '{k}'")
        for src in m.get("sources", []) or []:
            if src not in reg: issues.append(f"{s}: source not in sources.jsonl: {src}")
        for l in LINK.findall(b):
            l = l.strip(); linked.add(l)
            if l not in names: issues.append(f"{s}: broken link [[{l}]]")
        if len(b.split()) > MAX_WORDS: issues.append(f"{s}: over {MAX_WORDS} words")
        if m.get("type") not in ("index", "log") and m.get("type") is not None and not m.get("sources"):
            issues.append(f"{s}: no sources")
        if m.get("confidence") in ("medium", "high") and not fully_reviewed(s, valid):
            issues.append(f"{s}: confidence '{m['confidence']}' needs a current whole-page expert review")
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
