#!/usr/bin/env python3
"""generate_ci.py - write a GitHub Actions CI workflow that matches the project's layout.

Usage:
  python generate_ci.py [PROJECT_DIR] [--node 24] [--deploy-hook] [--stdout] [--force]

Detects:
  - Node packages: the root package.json and first-level folders with a package.json (client/, server/,
    api/, web/, apps are listed one level deep). npm workspaces at the root -> one job for all.
  - Package manager from the lockfile (npm, pnpm, yarn); no lockfile -> npm install.
  - Scripts present: lint, typecheck, test, build (only those are run).
  - Python projects (pyproject.toml): uv if uv.lock exists, else pip; runs ruff and pytest if configured.
  - Node version from .nvmrc / .node-version, else --node (default 24).
--deploy-hook adds a job that, after CI passes on main, POSTs to secrets.RENDER_DEPLOY_HOOK_URL
(any host's deploy hook URL works). Writes .github/workflows/ci.yml unless it exists (--force).
Standard library only.
"""
import argparse
import glob
import json
import os
import re
import sys

STEPS_ORDER = ["lint", "typecheck", "test", "build"]
SKIP_DIRS = {"node_modules", ".git", "dist", "build", "coverage", ".github", "docs"}


def load_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return None


def manager(d):
    if os.path.exists(os.path.join(d, "pnpm-lock.yaml")):
        return "pnpm"
    if os.path.exists(os.path.join(d, "yarn.lock")):
        return "yarn"
    if os.path.exists(os.path.join(d, "package-lock.json")):
        return "npm"
    return "npm-nolock"


def install_cmd(pm, d):
    if pm == "pnpm":
        return "pnpm install --frozen-lockfile"
    if pm == "yarn":
        return "yarn install --immutable" if os.path.exists(os.path.join(d, ".yarnrc.yml")) else "yarn install --frozen-lockfile"
    if pm == "npm":
        return "npm ci"
    return "npm install"


def run_cmd(pm, script):
    return {"pnpm": f"pnpm run {script}", "yarn": f"yarn {script}"}.get(pm, f"npm run {script}")


def node_version(root, default):
    for name in (".nvmrc", ".node-version"):
        path = os.path.join(root, name)
        if os.path.exists(path):
            v = open(path, encoding="utf-8").read().strip().lstrip("v")
            if v:
                return v if not v.startswith("lts") else default
    return default


def is_delegating(scripts):
    """Root scripts that only call into sub-folders (npm --prefix x / cd x &&) add nothing as their own job."""
    vals = [v for k, v in scripts.items() if k in STEPS_ORDER]
    return bool(vals) and all(re.search(r"--prefix|\bcd \w|-w \w|--workspace", v) for v in vals)


def node_job(job_id, name, d_rel, pm, scripts, node, lock_paths, workspaces=False):
    wd = "" if d_rel == "." else f"\n    defaults:\n      run:\n        working-directory: {d_rel}"
    cache = {"npm-nolock": ""}.get(pm, f"\n          cache: {'npm' if pm.startswith('npm') else pm}")
    if cache and lock_paths:
        cache += f"\n          cache-dependency-path: {lock_paths}"
    lines = [f"  {job_id}:", f"    name: {name}", "    runs-on: ubuntu-latest", "    timeout-minutes: 15" + wd, "    steps:",
             "      - uses: actions/checkout@v4"]
    if pm == "pnpm":
        lines.append("      - uses: pnpm/action-setup@v4")
    lines += ["      - uses: actions/setup-node@v4", "        with:", f"          node-version: {node}" + cache,
              f"      - run: {install_cmd(pm, '.')}"]
    present = [s for s in STEPS_ORDER if s in scripts]
    for s in present:
        cmd = run_cmd(pm, s) if not workspaces else f"npm run {s} --workspaces --if-present"
        env = "\n        env:\n          CI: true" if s == "test" else ""
        lines.append(f"      - run: {cmd}{env}")
    if not present:
        lines.append("      - run: echo \"No lint/typecheck/test/build scripts found in package.json\"")
    return "\n".join(lines), present


def python_job(d_rel, d):
    wd = "" if d_rel == "." else f"\n    defaults:\n      run:\n        working-directory: {d_rel}"
    pyproject = open(os.path.join(d, "pyproject.toml"), encoding="utf-8").read()
    has_ruff = "ruff" in pyproject
    has_pytest = "pytest" in pyproject or os.path.isdir(os.path.join(d, "tests"))
    lines = ["  python:", "    name: Python", "    runs-on: ubuntu-latest", "    timeout-minutes: 15" + wd, "    steps:",
             "      - uses: actions/checkout@v4"]
    if os.path.exists(os.path.join(d, "uv.lock")):
        lines += ["      - uses: astral-sh/setup-uv@v5", "        with:", "          enable-cache: true",
                  "      - run: uv sync --locked --all-extras --dev"]
        prefix = "uv run "
    else:
        lines += ["      - uses: actions/setup-python@v5", "        with:", "          python-version: '3.13'", "          cache: pip",
                  "      - run: pip install -e '.[dev]' || pip install -e ."]
        prefix = "python -m "
    if has_ruff:
        lines += [f"      - run: {prefix}ruff check .", f"      - run: {prefix}ruff format --check ."]
    if has_pytest:
        lines.append(f"      - run: {prefix}pytest")
    return "\n".join(lines)


def build(root, node_default, deploy_hook):
    node = node_version(root, node_default)
    jobs, summary = [], []
    root_pkg = load_json(os.path.join(root, "package.json"))
    subdirs = sorted(d for d in os.listdir(root)
                     if os.path.isdir(os.path.join(root, d)) and d not in SKIP_DIRS and not d.startswith("."))
    sub_pkgs = [(d, load_json(os.path.join(root, d, "package.json"))) for d in subdirs]
    sub_pkgs = [(d, p) for d, p in sub_pkgs if p]
    for container in ("apps", "packages"):
        cdir = os.path.join(root, container)
        if os.path.isdir(cdir) and not (root_pkg and root_pkg.get("workspaces")):
            for d in sorted(os.listdir(cdir)):
                pj = load_json(os.path.join(cdir, d, "package.json"))
                if pj:
                    sub_pkgs.append((f"{container}/{d}", pj))

    if root_pkg and root_pkg.get("workspaces"):
        pm = manager(root)
        scripts = {}
        ws = root_pkg["workspaces"]
        patterns = ws.get("packages", []) if isinstance(ws, dict) else ws
        for pattern in patterns:
            for pj in glob.glob(os.path.join(root, pattern, "package.json")):
                scripts.update((load_json(pj) or {}).get("scripts", {}))
        scripts.update(root_pkg.get("scripts", {}))
        job, present = node_job("node", "Node (workspaces)", ".", pm, scripts, node, "", workspaces=True)
        jobs.append(job)
        summary.append(f"root workspaces ({pm}): {', '.join(present) or 'no scripts'}")
    else:
        if root_pkg and not (sub_pkgs and is_delegating(root_pkg.get("scripts", {}))):
            pm = manager(root)
            job, present = node_job("root", "Node (root)", ".", pm, root_pkg.get("scripts", {}), node, "")
            jobs.append(job)
            summary.append(f"root ({pm}): {', '.join(present) or 'no scripts'}")
        for d, p in sub_pkgs:
            pm = manager(os.path.join(root, d))
            lock = {"npm": "package-lock.json", "pnpm": "pnpm-lock.yaml", "yarn": "yarn.lock"}.get(pm, "")
            job_id = re.sub(r"[^a-z0-9_-]", "-", d.lower())
            job, present = node_job(job_id, f"Node ({d})", d, pm, p.get("scripts", {}), node, f"{d}/{lock}" if lock else "")
            jobs.append(job)
            summary.append(f"{d} ({pm}): {', '.join(present) or 'no scripts'}")

    for d in ["."] + subdirs:
        full = os.path.join(root, d)
        if os.path.exists(os.path.join(full, "pyproject.toml")):
            jobs.append(python_job(d, full))
            summary.append(f"{d} (python)")
            break

    if not jobs:
        raise ValueError("no package.json or pyproject.toml found")

    job_ids = [j.split(":", 1)[0].strip() for j in jobs]
    if deploy_hook:
        jobs.append("\n".join([
            "  deploy:", "    name: Deploy (main only)", f"    needs: [{', '.join(job_ids)}]",
            "    if: github.ref == 'refs/heads/main' && github.event_name == 'push'",
            "    runs-on: ubuntu-latest", "    steps:",
            "      - name: Trigger deploy hook",
            "        env:", "          HOOK: ${{ secrets.RENDER_DEPLOY_HOOK_URL }}",
            "        run: |",
            "          if [ -z \"$HOOK\" ]; then echo \"Set the RENDER_DEPLOY_HOOK_URL secret\"; exit 1; fi",
            "          curl -fsS -X POST \"$HOOK\" > /dev/null && echo \"Deploy triggered\"",
        ]))
        summary.append("deploy hook job on main")

    head = "\n".join([
        "name: CI", "", "on:", "  push:", "    branches: [main]", "  pull_request:", "  workflow_dispatch:", "",
        "permissions:", "  contents: read", "",
        "concurrency:", "  group: ci-${{ github.workflow }}-${{ github.ref }}", "  cancel-in-progress: true", "",
        "jobs:",
    ])
    return head + "\n" + "\n\n".join(jobs) + "\n", summary


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("project", nargs="?", default=".")
    p.add_argument("--node", default="24")
    p.add_argument("--deploy-hook", action="store_true")
    p.add_argument("--stdout", action="store_true")
    p.add_argument("--force", action="store_true")
    a = p.parse_args(argv)
    root = os.path.abspath(a.project)
    if not os.path.isdir(root):
        print(f"error: {root} is not a directory", file=sys.stderr)
        sys.exit(1)
    try:
        yml, summary = build(root, a.node, a.deploy_hook)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(1)
    if a.stdout:
        sys.stdout.write(yml)
        return
    out = os.path.join(root, ".github", "workflows", "ci.yml")
    if os.path.exists(out) and not a.force:
        print(f"{out} exists; use --force to overwrite or --stdout to compare", file=sys.stderr)
        sys.exit(1)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(yml)
    print(f"Wrote {out}")
    for s in summary:
        print(f"  - {s}")


if __name__ == "__main__":
    main()
