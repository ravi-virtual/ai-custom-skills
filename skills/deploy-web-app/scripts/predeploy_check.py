#!/usr/bin/env python3
"""predeploy_check.py - find the problems that break a web app on its first deploy.

Usage:
  python predeploy_check.py [PROJECT_DIR] [--json]

Looks at the root and first-level folders with a package.json, classifies each as client (Vite/React),
server (Express/Node) or both, and checks:
  repo     .env tracked by git; .env not in .gitignore; missing lockfile
  client   localhost/127.0.0.1 URLs in source; process.env in Vite code; no build script;
           no SPA rewrite (vercel.json / _redirects / netlify.toml); VITE_ vars missing from .env.example
  server   no start script or start uses nodemon/--watch; PORT not read from the environment;
           cors() open to every origin or '*' with credentials; no /health route;
           localhost or credential-bearing MongoDB URIs in code; env vars missing from .env.example;
           no "engines.node"
Exit code 1 when any error is found. Standard library only.
"""
import argparse
import json
import os
import re
import subprocess
import sys

SKIP_DIRS = {"node_modules", "dist", "build", "coverage", ".git", "public", "playwright-report", "test-results"}
CODE_EXT = (".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs")
TEST_RE = re.compile(r"(\.(test|spec)\.|/tests?/|/__tests__/|/e2e/)")


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return None


def read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def code_files(d):
    for cur, dirs, files in os.walk(d):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS and not x.startswith(".")]
        for f in files:
            path = os.path.join(cur, f)
            if f.endswith(CODE_EXT) and not TEST_RE.search(path.replace("\\", "/")):
                yield path


def env_example_keys(d):
    keys = set()
    for name in (".env.example", ".env.sample", ".env.template"):
        for line in read(os.path.join(d, name)).splitlines():
            m = re.match(r"\s*([A-Z][A-Z0-9_]*)\s*=", line)
            if m:
                keys.add(m.group(1))
    return keys


class Report:
    def __init__(self, root):
        self.root, self.items = root, []

    def add(self, level, where, msg, fix):
        self.items.append({"level": level, "where": os.path.relpath(where, self.root) if os.path.isabs(where) else where,
                           "message": msg, "fix": fix})


def check_repo(root, pkgs, r):
    try:
        tracked = subprocess.run(["git", "ls-files"], cwd=root, capture_output=True, text=True, check=True).stdout.split("\n")
        bad = [t for t in tracked if re.search(r"(^|/)\.env(\.[\w-]+)?$", t) and not re.search(r"\.(example|sample|template)$", t)]
        for t in bad:
            r.add("error", t, "environment file is committed to git",
                  "git rm --cached it, add to .gitignore, and rotate every secret it contained")
    except (subprocess.CalledProcessError, FileNotFoundError):
        r.add("info", ".", "not a git repository (skipped the committed-.env check)", "git init and push to GitHub to deploy from it")
    gi = read(os.path.join(root, ".gitignore"))
    if not re.search(r"(^|/)\.env\b", gi, re.M):
        r.add("error", ".gitignore", ".env is not ignored", "add a line: .env")
    for d, _pkg, _kind in pkgs:
        if not any(os.path.exists(os.path.join(d, f)) for f in ("package-lock.json", "pnpm-lock.yaml", "yarn.lock")):
            r.add("warn", d, "no lockfile", "run npm install and commit package-lock.json (hosts and CI use it)")


def check_client(d, pkg, r):
    scripts = pkg.get("scripts", {})
    if "build" not in scripts:
        r.add("error", os.path.join(d, "package.json"), "no build script", 'add "build": "vite build"')
    for f in code_files(os.path.join(d, "src") if os.path.isdir(os.path.join(d, "src")) else d):
        text = read(f)
        for m in re.finditer(r"https?://(localhost|127\.0\.0\.1)(:\d+)?[^'\"`\s]*", text):
            line = text.count("\n", 0, m.start()) + 1
            r.add("error", f"{f}:{line}", f"hardcoded {m.group(0)} will call the visitor's own machine in production",
                  "use import.meta.env.VITE_API_URL (or a relative /api path) and set it on the host")
        if re.search(r"\bprocess\.env\.", text) and ("vite" in json.dumps(pkg)):
            r.add("error", f, "process.env in Vite client code is undefined in the browser",
                  "use import.meta.env.VITE_NAME and define VITE_NAME on the host")
    has_rewrite = (
        os.path.exists(os.path.join(d, "public", "_redirects"))
        or "rewrites" in read(os.path.join(d, "vercel.json"))
        or "redirects" in read(os.path.join(d, "netlify.toml"))
        or os.path.exists(os.path.join(d, "nginx.conf"))
    )
    uses_router = "react-router" in json.dumps(pkg)
    if uses_router and not has_rewrite:
        r.add("warn", d, "client-side routes will 404 on refresh without an SPA rewrite",
              'add vercel.json {"rewrites":[{"source":"/(.*)","destination":"/index.html"}]} or public/_redirects "/* /index.html 200"')
    used = set()
    for f in code_files(d):
        used |= set(re.findall(r"import\.meta\.env\.(VITE_[A-Z0-9_]+)", read(f)))
    missing = sorted(used - env_example_keys(d))
    if missing:
        r.add("warn", d, "VITE_ variables used but not in .env.example: " + ", ".join(missing),
              "list them in .env.example and set them on the host before building")


def check_server(d, pkg, r):
    scripts = pkg.get("scripts", {})
    start = scripts.get("start", "")
    if not start:
        r.add("error", os.path.join(d, "package.json"), "no start script", 'add "start": "node src/server.js" (your entry file)')
    elif re.search(r"nodemon|--watch|ts-node-dev", start):
        r.add("error", os.path.join(d, "package.json"), f'start script uses a dev watcher: "{start}"',
              'use "node <entry>" for start; keep the watcher in "dev"')
    if "engines" not in pkg:
        r.add("warn", os.path.join(d, "package.json"), 'no "engines.node"', 'add "engines": { "node": ">=20" } so hosts pick a supported Node')
    src = os.path.join(d, "src") if os.path.isdir(os.path.join(d, "src")) else d
    files = list(code_files(src))
    alltext = "\n".join(read(f) for f in files)
    if not re.search(r"process\.env\.PORT|env\.PORT\b|\bPORT\s*[:=]\s*(Number\()?\s*(process\.)?env", alltext):
        r.add("error", src, "PORT is not read from the environment", "app.listen(process.env.PORT || 5000): hosts assign the port")
    for f in files:
        text = read(f)
        for m in re.finditer(r"\bcors\(\s*\)|require\(\s*['\"]cors['\"]\s*\)\(\s*\)", text):
            line = text.count("\n", 0, m.start()) + 1
            r.add("warn", f"{f}:{line}", "cors() allows every origin", "pass { origin: [your frontend URL] } from an env var (CLIENT_URL)")
        if re.search(r"origin\s*:\s*['\"]\*['\"]", text) and re.search(r"credentials\s*:\s*true", text):
            r.add("error", f, "CORS origin '*' with credentials is rejected by browsers", "list the exact frontend origin(s)")
        for m in re.finditer(r"mongodb(\+srv)?://[^'\"`\s]+", text):
            line = text.count("\n", 0, m.start()) + 1
            uri = m.group(0)
            if re.search(r"://[^/@\s]+:[^/@\s]+@", uri):
                r.add("error", f"{f}:{line}", "MongoDB URI with a password in source code", "move it to MONGODB_URI on the host and rotate the password")
            elif re.search(r"localhost|127\.0\.0\.1", uri):
                r.add("warn", f"{f}:{line}", "localhost MongoDB URI in code", "read MONGODB_URI from the environment (Atlas in production)")
    if not re.search(r"['\"`]/(api/)?health", alltext):
        r.add("warn", src, "no /health route", "add GET /api/health returning 200 and set it as the host's health check path")
    used = set(re.findall(r"process\.env\.([A-Z][A-Z0-9_]*)", alltext))
    used |= set(re.findall(r"\benv\.([A-Z][A-Z0-9_]*)", alltext))
    used -= {"NODE_ENV", "PORT", "CI", "HOME", "PATH"}
    missing = sorted(used - env_example_keys(d))
    if missing:
        r.add("warn", d, "env vars used but not in .env.example: " + ", ".join(missing),
              "list them in .env.example (names only) and set real values on the host")


def classify(pkg):
    deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
    client = any(k in deps for k in ("vite", "react-scripts", "@vitejs/plugin-react"))
    server = any(k in deps for k in ("express", "fastify", "koa", "@nestjs/core", "sails", "hono"))
    return "both" if client and server else "client" if client else "server" if server else None


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("project", nargs="?", default=".")
    p.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    root = os.path.abspath(a.project)
    if not os.path.isdir(root):
        print(f"error: {root} is not a directory", file=sys.stderr)
        sys.exit(2)

    pkgs = []
    for d in [root] + sorted(os.path.join(root, x) for x in os.listdir(root)
                             if os.path.isdir(os.path.join(root, x)) and x not in SKIP_DIRS and not x.startswith(".")):
        pkg = load(os.path.join(d, "package.json"))
        if pkg:
            kind = classify(pkg)
            if kind:
                pkgs.append((d, pkg, kind))

    r = Report(root)
    if not pkgs:
        r.add("error", ".", "no client or server package.json found", "run from the project root")
    check_repo(root, pkgs, r)
    for d, pkg, kind in pkgs:
        if kind in ("client", "both"):
            check_client(d, pkg, r)
        if kind in ("server", "both"):
            check_server(d, pkg, r)

    errors = [i for i in r.items if i["level"] == "error"]
    if a.json:
        print(json.dumps({"packages": [{"dir": os.path.relpath(d, root), "kind": k} for d, _, k in pkgs],
                          "items": r.items}, indent=2))
    else:
        print("Packages: " + (", ".join(f"{os.path.relpath(d, root)} ({k})" for d, _, k in pkgs) or "none"))
        order = {"error": 0, "warn": 1, "info": 2}
        for i in sorted(r.items, key=lambda x: order[x["level"]]):
            print(f"\n[{i['level'].upper()}] {i['where']}\n  {i['message']}\n  fix: {i['fix']}")
        warns = sum(1 for i in r.items if i["level"] == "warn")
        print(f"\n{len(errors)} error(s), {warns} warning(s). " + ("Fix errors before deploying." if errors else "Ready to deploy."))
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
