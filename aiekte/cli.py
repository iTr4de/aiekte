import argparse, json, sys
from . import core

def main(argv=None):
    ap = argparse.ArgumentParser(prog="aiekte")
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("init"); sp.add_parser("index"); sp.add_parser("lint")
    g = sp.add_parser("ingest"); g.add_argument("files", nargs="+")
    for o in ("url", "license", "title"): g.add_argument("--" + o, default="")
    s = sp.add_parser("search"); s.add_argument("q"); s.add_argument("-k", type=int, default=5)
    sp.add_parser("reviews", help="rebuild REVIEWS.md")
    v = sp.add_parser("review", help="record an expert's review of the current text"); v.add_argument("page")
    for o in ("reviewer", "permission", "interest"): v.add_argument("--" + o, required=True)
    for o in ("section", "on", "source", "version", "note"): v.add_argument("--" + o, default="")
    v.add_argument("--result", choices=core.RESULTS, default="confirmed")
    a = sp.add_parser("ask"); a.add_argument("q")
    e = sp.add_parser("eval"); e.add_argument("--file", default="eval/questions.jsonl"); e.add_argument("--llm", action="store_true")
    e.add_argument("--min-retrieval", type=float, default=0.0)
    e.add_argument("--min-coverage", type=float, default=0.0)
    x = ap.parse_args(argv)
    if x.cmd == "init": core.init(); print("initialized")
    elif x.cmd == "ingest": print("added:", core.ingest(x.files, x.url, x.license, x.title))
    elif x.cmd == "index": print("indexed", core.index(), "pages")
    elif x.cmd == "search":
        for sl, t, _ in core.search(x.q, x.k): print(f"{sl}\t{t}")
    elif x.cmd == "lint":
        issues = core.lint(); print("\n".join(issues) or "0 issues"); return 1 if issues else 0
    elif x.cmd == "reviews": core.write_reviews(); print("wrote", core.REVIEWS_MD)
    elif x.cmd == "review":
        try: r = core.add_review(x.page, x.reviewer, x.permission, x.interest, x.section, x.result, x.on, x.source, x.version, x.note)
        except ValueError as err: print(err, file=sys.stderr); return 1
        print(f"recorded: {r['reviewer']} on {r['page']}, {r['section'] or 'whole page'}")
    elif x.cmd == "ask": print(core.ask(x.q))
    elif x.cmd == "eval":
        r = core.evaluate(x.file, x.llm); print(json.dumps({k: r[k] for k in ("n", "coverage", "retrieval")}))
        return 1 if r["retrieval"] < x.min_retrieval or r["coverage"] < x.min_coverage else 0
    return 0
