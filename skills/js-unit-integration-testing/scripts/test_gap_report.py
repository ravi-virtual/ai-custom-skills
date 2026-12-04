#!/usr/bin/env python3
"""test_gap_report.py - list JS/TS source files without tests and Express routes no test mentions.

Usage:
  python test_gap_report.py [PROJECT_DIR] [--json] [--fail-on-gaps]

Source files: *.js, *.jsx, *.ts, *.tsx, *.mjs, *.cjs under src/ folders (any depth), excluding tests,
config, entry points, type declarations and styles. Test files are *.test.* / *.spec.* or anything
under tests/, test/ or __tests__/. A source file is "reached" when a test imports it, directly or
through relative imports; files no test reaches are the real gaps.
Routes: router.METHOD('/path') and app.METHOD('/path') calls; a route counts as tested when its
path (with :params as any segment), joined to its mount prefix if found, appears in a test file.
Standard library only.
"""
import argparse
import json
import os
import re
import sys

SRC_EXT = (".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs")
SKIP_DIRS = {"node_modules", "dist", "build", "coverage", ".git", ".next", "out", "public", "playwright-report", "test-results"}
SKIP_FILES = re.compile(r"(^|/)(main|index|server|setup(Tests)?|vite\.config|vitest\.config|jest\.config|eslint\.config|playwright\.config)\.[cm]?[jt]sx?$|\.d\.ts$|\.(css|scss)$")
TEST_FILE = re.compile(r"\.(test|spec)\.[cm]?[jt]sx?$")
ROUTE = re.compile(r"\b(router|app|\w+Router)\.(get|post|put|patch|delete)\(\s*['\"`]([^'\"`]+)['\"`]")
MOUNT = re.compile(r"\b(?:router|app)\.use\(\s*['\"`]([^'\"`]+)['\"`]\s*,\s*(?:require\(\s*['\"`]\.{1,2}/(?:[\w/]*/)?(\w+)['\"`]\s*\)|(\w+))")
IMPORT = re.compile(r"(?:from\s+|require\(\s*|import\(\s*|vi\.mock\(\s*|jest\.mock\(\s*)['\"`]([^'\"`]+)['\"`]")


def walk(root):
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS and not x.startswith(".")]
        for f in files:
            yield os.path.join(d, f)


def is_test(path):
    parts = path.replace("\\", "/").split("/")
    return bool(TEST_FILE.search(path)) or "tests" in parts or "__tests__" in parts or "test" in parts[:-1]


def base(path):
    name = os.path.basename(path)
    name = re.sub(r"\.(test|spec)(?=\.)", "", name)
    return re.sub(r"\.[cm]?[jt]sx?$", "", name)


def read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("project", nargs="?", default=".")
    p.add_argument("--json", action="store_true")
    p.add_argument("--fail-on-gaps", action="store_true", help="exit 1 when gaps are found (for CI)")
    a = p.parse_args(argv)
    root = os.path.abspath(a.project)
    if not os.path.isdir(root):
        print(f"error: {root} is not a directory", file=sys.stderr)
        sys.exit(2)

    files = [f for f in walk(root) if f.endswith(SRC_EXT)]
    tests = [f for f in files if is_test(f)]
    code = [f for f in files if not is_test(f) and "/src/" in f.replace("\\", "/")]
    sources = [f for f in code if not SKIP_FILES.search(f.replace("\\", "/"))]
    text = {f: read(f) for f in files}
    all_tests = "\n".join(text[t] for t in tests)

    # Import graph: which source files does any test reach, directly or through other modules?
    def resolve(frm, spec):
        if not spec.startswith("."):
            return None
        target = os.path.normpath(os.path.join(os.path.dirname(frm), spec))
        for cand in [target] + [target + e for e in SRC_EXT] + [os.path.join(target, "index" + e) for e in SRC_EXT]:
            if os.path.isfile(cand):
                return cand
        return None

    direct, reached, stack = set(), set(), []
    tested_bases = {base(t) for t in tests}
    for t in tests:
        for spec in IMPORT.findall(text[t]):
            r = resolve(t, spec)
            if r:
                direct.add(r)
                stack.append(r)
    while stack:
        f = stack.pop()
        if f in reached:
            continue
        reached.add(f)
        for spec in IMPORT.findall(text.get(f) or read(f)):
            r = resolve(f, spec)
            if r and r not in reached:
                stack.append(r)

    not_reached = sorted(os.path.relpath(s, root) for s in sources if s not in reached and base(s) not in tested_bases)
    indirect = sorted(os.path.relpath(s, root) for s in sources
                      if s in reached and s not in direct and base(s) not in tested_bases)

    # Route mounts: router.use('/tasks', taskRoutes) -> {'taskRoutes': '/tasks'} (index files included).
    mounts = {}
    for s in code:
        for prefix, req_name, var_name in MOUNT.findall(text[s]):
            mounts[req_name or var_name] = prefix
    api_prefix = "/api" if any(re.search(r"app\.use\(\s*['\"`]/api['\"`]", text[s]) for s in code) else ""

    routes, untested_routes = [], []
    for s in code:
        module = base(s)
        for _obj, method, path in ROUTE.findall(text[s]):
            prefix = mounts.get(module, "")
            tail = "" if path == "/" else path
            full = (api_prefix + prefix + tail) or "/"
            rel = prefix + tail
            needle = rel if rel else full  # a bare "/" is only meaningful with its full prefix
            pattern = re.escape(needle).replace(r"\:", ":")
            pattern = re.sub(r":\w+", r"[^/'\"`?\\s]+", pattern) + r"(?![\w-]|/[\w$])"
            hit = re.search(pattern, all_tests) is not None
            entry = {"method": method.upper(), "path": full, "file": os.path.relpath(s, root), "tested": hit}
            routes.append(entry)
            if not hit:
                untested_routes.append(entry)
    untested = not_reached

    report = {
        "project": root,
        "source_files": len(sources), "test_files": len(tests),
        "untested_files": untested, "indirectly_tested_files": indirect,
        "routes": len(routes), "untested_routes": untested_routes,
    }
    if a.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"Test gap report for {root}")
        print(f"  {len(sources)} source files, {len(tests)} test files, {len(routes)} routes\n")
        print(f"Source files no test reaches, directly or through imports ({len(untested)}):")
        print("\n".join(f"  - {u}" for u in untested) or "  none")
        print(f"\nReached only indirectly, through other modules ({len(indirect)}): consider direct tests for ones with logic")
        print("\n".join(f"  - {u}" for u in indirect) or "  none")
        print(f"\nRoutes no test mentions ({len(untested_routes)}):")
        print("\n".join(f"  - {r['method']:6} {r['path']}   ({r['file']})" for r in untested_routes) or "  none")
        print("\nPrioritise routes and screens on the demo path. 'Reached' means imported, not that every branch "
              "is exercised: use coverage (vitest --coverage, node --test --experimental-test-coverage) for that.")
    if a.fail_on_gaps and (untested or untested_routes):
        sys.exit(1)


if __name__ == "__main__":
    main()
