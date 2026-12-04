#!/usr/bin/env python3
"""setup_git_conventions.py - add team Git conventions to a repository.

Usage:
  python setup_git_conventions.py [--repo DIR] [--install-hook] [--force]

Writes (kept if present unless --force):
  .github/pull_request_template.md   what/why, how to test, checklist
  .gitmessage                        commit message template (Conventional Commits)
  .githooks/commit-msg               POSIX sh hook that rejects non-conventional messages
--install-hook sets core.hooksPath=.githooks and commit.template=.gitmessage for this clone.
Standard library only.
"""
import argparse
import os
import stat
import subprocess
import sys

PR_TEMPLATE = """## What and why

<!-- One or two sentences. Link the issue or HACKATHON.md demo step. -->

## How to test

1.
2.

## Screenshots (UI changes)

## Checklist

- [ ] Small and focused (one change, reviewable in about 10 minutes)
- [ ] Tests added or updated; `npm test` passes locally
- [ ] App runs and the demo path still works
- [ ] No secrets, `.env` files, debug logs or commented-out code
- [ ] User input validated; errors handled; API response shape unchanged (or agreed)
- [ ] Docs, README or env example updated if behaviour or config changed
"""

GITMESSAGE = """
# type(scope): summary in the imperative, max 72 chars
#
# Types: feat fix docs style refactor perf test build ci chore revert
# Breaking change: add ! after the type/scope, or a footer "BREAKING CHANGE: ..."
# Examples:
#   feat(api): add CSV upload endpoint
#   fix(client): show an error when the upload fails
#
# Body (optional): why this change, not how. Wrap at 72.
# Footer (optional): Closes #12
"""

HOOK = r"""#!/bin/sh
# commit-msg hook: enforce Conventional Commits. Installed by setup_git_conventions.py.
msg_file="$1"
first_line=$(grep -v '^#' "$msg_file" | sed '/^[[:space:]]*$/d' | head -n 1)

# Let git's own messages through.
case "$first_line" in
  Merge\ *|Revert\ *|fixup!\ *|squash!\ *|amend!\ *) exit 0 ;;
esac

pattern='^(feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)(\([a-z0-9._/-]+\))?!?: .+'
if ! printf '%s\n' "$first_line" | grep -Eq "$pattern"; then
  echo "commit-msg: \"$first_line\"" >&2
  echo "  is not a Conventional Commit. Use: type(scope): summary" >&2
  echo "  e.g. feat(api): add CSV upload endpoint   |   fix(client): handle empty list" >&2
  exit 1
fi
if [ "${#first_line}" -gt 72 ]; then
  echo "commit-msg: summary line is ${#first_line} characters; keep it to 72 or fewer." >&2
  exit 1
fi
exit 0
"""


def write(path, content, force, executable=False):
    if os.path.exists(path) and not force:
        print(f"  kept     {path} (exists; --force to overwrite)")
        return
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    if executable:
        os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    print(f"  wrote    {path}")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--repo", default=".")
    p.add_argument("--install-hook", action="store_true")
    p.add_argument("--force", action="store_true")
    a = p.parse_args(argv)
    os.chdir(a.repo)

    write(os.path.join(".github", "pull_request_template.md"), PR_TEMPLATE, a.force)
    write(".gitmessage", GITMESSAGE, a.force)
    write(os.path.join(".githooks", "commit-msg"), HOOK, a.force, executable=True)

    if a.install_hook:
        try:
            subprocess.run(["git", "rev-parse", "--git-dir"], check=True, capture_output=True)
            subprocess.run(["git", "config", "core.hooksPath", ".githooks"], check=True)
            subprocess.run(["git", "config", "commit.template", ".gitmessage"], check=True)
            print("  configured core.hooksPath=.githooks and commit.template=.gitmessage")
        except (subprocess.CalledProcessError, FileNotFoundError):
            print("error: not a git repository (or git missing); run inside the repo", file=sys.stderr)
            sys.exit(1)
    else:
        print("Each teammate runs once: git config core.hooksPath .githooks && git config commit.template .gitmessage")


if __name__ == "__main__":
    main()
