#!/usr/bin/env python3
"""Black Box Agent — Web taxonomy routing QA (Engineer 5).

Core invariant: Access Levels != Evolutionary Versions.
  Levels (where):   surface | deep (auth) | dark (overlay)
  Versions (what):  1.0 static | 2.0 interactive | 3.0 semantic/decentralized
                    | 4.0 speculative AI-symbiotic (never a live lane)

Every source carries BOTH tags independently. A router that collapses
them (e.g. "Web3 = dark web", "deep = Web 2.0") fails QA.
"""
from dataclasses import dataclass

LEVELS = {"surface", "deep", "dark"}
VERSIONS = {"1.0", "2.0", "3.0", "4.0"}
LIVE_VERSIONS = {"1.0", "2.0", "3.0"}          # 4.0 is speculative, never routed
ROUTABLE_LEVELS = {"surface", "deep"}          # dark never auto-routed


@dataclass(frozen=True)
class Source:
    name: str
    version: str   # evolutionary version lane
    level: str     # access level
    kind: str      # static | api/social | semantic | onchain | user-file
    auth: bool = False


REGISTRY = [
    # Web 1.0 — static/read-only reference, surface
    Source("Wikipedia", "1.0", "surface", "static"),
    Source("Crossref", "1.0", "surface", "static"),
    Source("Open Library", "1.0", "surface", "static"),
    Source("Internet Archive", "1.0", "surface", "static"),
    # Web 2.0 — interactive/read-write/social + code platforms, surface
    Source("Hacker News", "2.0", "surface", "api/social"),
    Source("GitHub", "2.0", "surface", "api/social"),
    Source("GitLab", "2.0", "surface", "api/social"),
    Source("Stack Overflow", "2.0", "surface", "api/social"),
    Source("Mastodon", "2.0", "surface", "api/social"),
    Source("Hugging Face", "2.0", "surface", "api/social"),  # models/datasets hub; gated models = deep+auth
    # Web 3.0 — semantic data (NOT blockchain, NOT dark)
    Source("Wikidata", "3.0", "surface", "semantic"),
    Source("DBpedia", "3.0", "surface", "semantic"),
    # Web 3.0 — decentralized/on-chain data, read-only, surface APIs
    Source("CoinGecko", "3.0", "surface", "onchain"),
    Source("Blockchair", "3.0", "surface", "onchain"),
    # Deep level — user's own files / authorized accounts only.
    # Deep is a LEVEL, not a version: it can sit on any version lane.
    Source("User files (local)", "2.0", "deep", "user-file", auth=True),
]


def validate_registry(registry=REGISTRY):
    errors = []
    for s in registry:
        if s.level not in LEVELS:
            errors.append(f"{s.name}: bad level {s.level!r}")
        if s.version not in VERSIONS:
            errors.append(f"{s.name}: bad version {s.version!r}")
        if s.version == "4.0":
            errors.append(f"{s.name}: 4.0 is speculative, cannot be a live source")
        if s.level == "dark":
            errors.append(f"{s.name}: dark-level source must never be registered for auto-routing")
        if s.level == "deep" and not s.auth:
            errors.append(f"{s.name}: deep-level source requires explicit user auth/consent")
        if s.kind == "onchain" and s.version != "3.0":
            errors.append(f"{s.name}: on-chain kind must be version 3.0 lane")
        if s.kind == "semantic" and s.level == "dark":
            errors.append(f"{s.name}: semantic != dark (taxonomy conflation)")
    return errors


def route(query, lanes=("1.0", "2.0", "3.0"), include_deep=False, registry=REGISTRY):
    """Return sources the spider may hit for a query.
    Rules: lane switch filters VERSION; deep included only on explicit
    user consent; dark never; 4.0 never."""
    lanes = set(lanes) & LIVE_VERSIONS
    out = []
    for s in registry:
        if s.version not in lanes:
            continue
        if s.level == "dark":
            continue
        if s.level == "deep" and not include_deep:
            continue
        out.append(s)
    return out


# ---------------- QA test suite ----------------
def run_tests():
    t = []

    def check(name, cond):
        t.append((name, bool(cond)))

    check("registry valid (no taxonomy conflation)", validate_registry() == [])
    check("levels and versions are separate axes",
          LEVELS.isdisjoint(VERSIONS))
    check("all 3 live version lanes populated",
          {s.version for s in REGISTRY} >= LIVE_VERSIONS)
    check("no 4.0 live source", all(s.version != "4.0" for s in REGISTRY))
    check("no dark source registered", all(s.level != "dark" for s in REGISTRY))
    check("Web3 semantic != dark: Wikidata is surface",
          next(s for s in REGISTRY if s.name == "Wikidata").level == "surface")
    check("Web3 on-chain is surface API, read-only lane",
          next(s for s in REGISTRY if s.name == "Blockchair").level == "surface")
    check("deep != a version: user files tagged deep level + 2.0 lane",
          next(s for s in REGISTRY if s.level == "deep").version in LIVE_VERSIONS)

    allq = route("lemon greenhouse")
    check("default route hits 1.0+2.0+3.0 surface only",
          {s.version for s in allq} == LIVE_VERSIONS
          and all(s.level == "surface" for s in allq))
    check("default route excludes deep (no consent)",
          all(s.level != "deep" for s in allq))
    check("deep included only with explicit consent",
          any(s.level == "deep" for s in route("q", include_deep=True)))
    check("lane switch off 2.0 removes social/code only",
          all(s.version != "2.0" for s in route("q", lanes=("1.0", "3.0"))))
    check("4.0 lane request routes nothing extra",
          route("q", lanes=("4.0",)) == [])
    check("empty lanes -> no crawl (fail closed)", route("q", lanes=()) == [])

    # Negative: a conflated registry must be caught
    bad = [Source("BadDark", "3.0", "dark", "semantic"),
           Source("BadDeep", "2.0", "deep", "api/social", auth=False),
           Source("Bad40", "4.0", "surface", "static")]
    check("QA catches dark/deep-no-auth/4.0 conflations",
          len(validate_registry(bad)) >= 3)

    passed = sum(ok for _, ok in t)
    for name, ok in t:
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
    print(f"\n{passed}/{len(t)} passed")
    return passed == len(t)


if __name__ == "__main__":
    raise SystemExit(0 if run_tests() else 1)
