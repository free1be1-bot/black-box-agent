#!/usr/bin/env python3
"""Black Box Agent — spider.py
Cross-platform (Windows/macOS/Linux/Android-Termux/iOS-Pythonista*) evidence spider.
Stdlib only. No API keys. No bypass: public APIs + robots.txt-respecting fetch.
*iOS: run via a-Shell/Pythonista; desktop/mobile app shells call the same core.

Usage:
  python spider.py "lemon greenhouse"                 # cited evidence pack (Markdown)
  python spider.py "bitcoin" --lanes web3 --json
  python spider.py "query" --depth 2 --out pack.md
  python spider.py --local notes.txt "lemon"          # search your own files, offline
"""
from __future__ import annotations
import argparse, concurrent.futures, json, re, sys, time
import urllib.parse, urllib.request, urllib.robotparser
from dataclasses import dataclass, asdict
from pathlib import Path

UA = "BlackBoxAgent/0.1 (+https://github.com/free1be1-bot/black-box-agent)"
TIMEOUT = 12

@dataclass
class Hit:
    lane: str; source: str; title: str; url: str; snippet: str = ""

def get_json(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return json.loads(r.read().decode("utf-8", "replace"))

def q(s: str) -> str: return urllib.parse.quote_plus(s)
def clean(s, n=280): return re.sub(r"<[^>]+>|\s+", " ", str(s or "")).strip()[:n]

# ---- Web 1.0: static / reference ----
def wikipedia(query):
    d = get_json(f"https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch={q(query)}&format=json&srlimit=3")
    return [Hit("web1","Wikipedia",x["title"],
        "https://en.wikipedia.org/wiki/"+urllib.parse.quote(x["title"].replace(" ","_")),
        clean(x.get("snippet"))) for x in d["query"]["search"]]

def crossref(query):
    d = get_json(f"https://api.crossref.org/works?query={q(query)}&rows=3&select=title,DOI,abstract")
    return [Hit("web1","Crossref",clean((x.get("title") or [""])[0]),
        "https://doi.org/"+x.get("DOI",""), clean(x.get("abstract"))) for x in d["message"]["items"]]

def openlibrary(query):
    d = get_json(f"https://openlibrary.org/search.json?q={q(query)}&limit=3&fields=title,key,author_name,first_publish_year")
    return [Hit("web1","Open Library",x.get("title",""),"https://openlibrary.org"+x.get("key",""),
        clean(f"{', '.join(x.get('author_name',[]))} {x.get('first_publish_year','')}")) for x in d.get("docs",[])]

def archive(query):
    d = get_json(f"https://archive.org/advancedsearch.php?q={q(query)}&fl[]=identifier,title,description&rows=3&output=json")
    return [Hit("web1","Internet Archive",clean(x.get("title")),"https://archive.org/details/"+x["identifier"],
        clean(x.get("description"))) for x in d["response"]["docs"]]

# ---- Web 2.0: interactive / social APIs (public, authorized) ----
def hackernews(query):
    d = get_json(f"https://hn.algolia.com/api/v1/search?query={q(query)}&hitsPerPage=3")
    return [Hit("web2","Hacker News",clean(x.get("title") or x.get("story_title")),
        x.get("url") or f"https://news.ycombinator.com/item?id={x['objectID']}",
        clean(x.get("comment_text") or x.get("story_text"))) for x in d.get("hits",[])]

def github(query):
    d = get_json(f"https://api.github.com/search/repositories?q={q(query)}&per_page=3")
    return [Hit("web2","GitHub",x["full_name"],x["html_url"],clean(x.get("description"))) for x in d.get("items",[])]

def stackoverflow(query):
    d = get_json(f"https://api.stackexchange.com/2.3/search/advanced?order=desc&sort=relevance&q={q(query)}&site=stackoverflow&pagesize=3")
    return [Hit("web2","Stack Overflow",clean(x["title"]),x["link"],
        f"score {x.get('score')} · {x.get('answer_count')} answers") for x in d.get("items",[])]

def mastodon(query):
    d = get_json(f"https://mastodon.social/api/v2/search?q={q(query)}&type=accounts&limit=3")
    return [Hit("web2","Mastodon",clean(x.get("display_name") or x["acct"]),x["url"],clean(x.get("note"))) for x in d.get("accounts",[])]

# ---- Web 3.0: semantic + decentralized, read-only ----
def wikidata(query):
    d = get_json(f"https://www.wikidata.org/w/api.php?action=wbsearchentities&search={q(query)}&language=en&format=json&limit=3")
    return [Hit("web3","Wikidata",x.get("label",""),"https:"+x.get("concepturi","").replace("http:","") if x.get("concepturi") else "",
        clean(x.get("description"))) for x in d.get("search",[])]

def coingecko(query):
    d = get_json(f"https://api.coingecko.com/api/v3/search?query={q(query)}")
    return [Hit("web3","CoinGecko",x["name"],f"https://www.coingecko.com/en/coins/{x['id']}",
        f"symbol {x.get('symbol','').upper()} · rank {x.get('market_cap_rank')}") for x in d.get("coins",[])[:3]]

SOURCES = {  # name -> (lane, fn); add a source = add one row, nothing else changes
 "wikipedia":("web1",wikipedia),"crossref":("web1",crossref),"openlibrary":("web1",openlibrary),
 "archive":("web1",archive),"hackernews":("web2",hackernews),"github":("web2",github),
 "stackoverflow":("web2",stackoverflow),"mastodon":("web2",mastodon),
 "wikidata":("web3",wikidata),"coingecko":("web3",coingecko)}

def robots_ok(url: str) -> bool:
    """Generic page fetch gate: obey robots.txt, never bypass auth/paywalls."""
    p = urllib.parse.urlparse(url)
    rp = urllib.robotparser.RobotFileParser(f"{p.scheme}://{p.netloc}/robots.txt")
    try: rp.read()
    except Exception: return False
    return rp.can_fetch(UA, url)

def local_search(paths, query):
    terms = [t.lower() for t in re.findall(r"\w+", query) if len(t) > 2]
    hits = []
    for path in paths:
        text = Path(path).read_text(encoding="utf-8", errors="replace")
        for i, para in enumerate(re.split(r"\n\s*\n", text)):
            if terms and all(t in para.lower() for t in terms[:2]):
                hits.append(Hit("local", Path(path).name, f"passage {i+1}", str(path), clean(para, 400)))
    return hits[:5]

def crawl(query: str, lanes=("web1","web2","web3"), depth=1) -> list[Hit]:
    """depth 1 = top hits/source; 2 = same + reroute: re-query with top title terms.
    Rate discipline: one concurrent wave, per-source timeout, failures marked, no retry storm."""
    jobs = {n: f for n, (lane, f) in SOURCES.items() if lane in lanes}
    hits, errors = [], []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        futs = {ex.submit(f, query): n for n, f in jobs.items()}
        for fut in concurrent.futures.as_completed(futs):
            try: hits += fut.result()
            except Exception as e: errors.append(f"{futs[fut]}: {type(e).__name__}")
    if depth >= 2 and hits:  # reroute once through the web, bounded
        extra = crawl(hits[0].title, lanes, depth=1)
        seen = {h.url for h in hits}
        hits += [h for h in extra if h.url not in seen][:5]
    for e in errors: print(f"  [unreachable] {e}", file=sys.stderr)
    return hits

def pack(query: str, hits: list[Hit]) -> str:
    lines = [f"# Evidence pack — {query}", "",
             "## 1 · Gather (spider)", ""]
    for i, h in enumerate(hits, 1):
        lines += [f"[{i}] **{h.title}** ({h.lane} · {h.source})", f"    {h.url}", f"    {h.snippet}", ""]
    lines += ["## 37 · Stress-test", "",
              "- Cross-check claims appearing in only one lane before trusting them.",
              "- Prefer primary sources (papers, repos, chain data) over commentary.", "",
              "## 9 · Answer", "",
              "Paste this pack into any LLM and ask: answer using only [n] citations above; "
              "flag anything the evidence does not support.", ""]
    return "\n".join(lines)

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Black Box Agent spider — Web1/2/3 evidence router")
    ap.add_argument("query")
    ap.add_argument("--lanes", default="web1,web2,web3", help="comma list: web1,web2,web3")
    ap.add_argument("--depth", type=int, choices=[1,2,3], default=1)
    ap.add_argument("--local", nargs="*", default=[], help="your files to search offline")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--out", help="write pack to this file (any OS path)")
    a = ap.parse_args(argv)
    t0 = time.time()
    hits = local_search(a.local, a.query) if a.local else []
    if a.lanes.strip():
        hits += crawl(a.query, tuple(x.strip() for x in a.lanes.split(",") if x.strip()), a.depth)
    out = json.dumps([asdict(h) for h in hits], indent=2) if a.json else pack(a.query, hits)
    if a.out: Path(a.out).write_text(out, encoding="utf-8")
    print(out)
    print(f"# {len(hits)} hits · {time.time()-t0:.1f}s", file=sys.stderr)
    return 0 if hits else 1

if __name__ == "__main__":
    raise SystemExit(main())
