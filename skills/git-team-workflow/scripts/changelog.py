#!/usr/bin/env python3
"""changelog.py - build a changelog section from Conventional Commits.

Usage:
  python changelog.py [--since REF | --from-start] [--until REF] [--version v1.2.0] [--write CHANGELOG.md]

--since defaults to the latest tag (all history if there is none). --write skips a version that
is already in the file. Prints Markdown, or with
--write prepends the section to the file (creating it if needed). Also suggests the next SemVer
version from the commit types. Standard library only; needs git.
"""
import argparse
import datetime
import os
import re
import subprocess
import sys

TYPE_RE = re.compile(r"^(?P<type>\w+)(?:\((?P<scope>[^)]+)\))?(?P<bang>!)?: (?P<summary>.+)$")
GROUPS = [("breaking", "Breaking changes"), ("feat", "Features"), ("fix", "Fixes"), ("perf", "Performance"), ("other", "Other changes")]
SKIP = {"chore", "ci", "build", "style", "test", "docs"}


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


def latest_tag():
    try:
        return git("describe", "--tags", "--abbrev=0").strip()
    except subprocess.CalledProcessError:
        return None


def bump(tag, kinds):
    m = re.match(r"v?(\d+)\.(\d+)\.(\d+)", tag or "v0.0.0")
    major, minor, patch = (int(x) for x in m.groups()) if m else (0, 0, 0)
    if "breaking" in kinds:
        return f"v{major + 1}.0.0" if major > 0 else f"v0.{minor + 1}.0"
    if "feat" in kinds:
        return f"v{major}.{minor + 1}.0"
    return f"v{major}.{minor}.{patch + 1}"


def collect(rng, include_all):
    raw = git("log", "--no-merges", "--format=%h%x1f%s%x1f%b%x1e", *([rng] if rng else []))
    groups = {k: [] for k, _ in GROUPS}
    for rec in filter(None, (r.strip() for r in raw.split("\x1e"))):
        sha, subject, body = (rec.split("\x1f") + ["", ""])[:3]
        m = TYPE_RE.match(subject)
        if not m:
            groups["other"].append((sha, subject, None))
            continue
        t, scope, summary = m["type"], m["scope"], m["summary"]
        entry = (sha, summary, scope)
        if m["bang"] or "BREAKING CHANGE" in body:
            groups["breaking"].append(entry)
        if t in ("feat", "fix", "perf"):
            groups[t].append(entry)
        elif t not in SKIP or include_all:
            groups["other"].append((sha, subject, None))
    return groups


def render(groups, version):
    lines = [f"## {version} ({datetime.date.today().isoformat()})", ""]
    for key, title in GROUPS:
        if groups[key]:
            lines.append(f"### {title}")
            for sha, text, scope in groups[key]:
                lines.append(f"- {f'**{scope}:** ' if scope else ''}{text} ({sha})")
            lines.append("")
    if len(lines) == 2:
        lines.append("No user-facing changes.\n")
    return "\n".join(lines)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--since")
    p.add_argument("--from-start", action="store_true", help="use the whole history")
    p.add_argument("--until", default="HEAD")
    p.add_argument("--version")
    p.add_argument("--write")
    p.add_argument("--all", action="store_true", help="include chore/ci/docs/test commits under Other")
    a = p.parse_args(argv)
    try:
        since = None if a.from_start else (a.since or latest_tag())
        rng = f"{since}..{a.until}" if since else a.until
        groups = collect(rng, a.all)
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        print(f"error: git failed ({e}); run inside a repository with commits", file=sys.stderr)
        sys.exit(1)
    kinds = {k for k, v in groups.items() if v}
    version = a.version or bump(since, kinds)
    section = render(groups, version)
    if a.write:
        old = open(a.write, encoding="utf-8").read() if os.path.exists(a.write) else "# Changelog\n\n"
        if re.search(rf"^## {re.escape(version)} ", old, re.M):
            print(f"{a.write} already has {version}; nothing written (pass --version to name a new one)")
            return
        head, _, rest = old.partition("\n\n") if old.startswith("# ") else ("# Changelog", "", old)
        with open(a.write, "w", encoding="utf-8") as f:
            f.write(f"{head}\n\n{section}\n{rest}")
        print(f"Updated {a.write} with {version} (range {rng})")
    else:
        print(section)
        print(f"<!-- range {rng}; suggested version {version} -->")


if __name__ == "__main__":
    main()
