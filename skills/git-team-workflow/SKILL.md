---
name: git-team-workflow
description: Sets up and runs a fast, low-conflict Git workflow for small teams and hackathons - short-lived branches off main, Conventional Commits enforced by a commit-msg hook, a pull request template with a review checklist, merge and rebase rules, conflict resolution, safe undo recipes, release tags and an automatic changelog. Use when the user asks how the team should use Git or GitHub, wants branch naming or commit message rules, a PR template or code review checklist, keeps getting merge conflicts, needs to undo a commit, reset, revert or recover lost work, or wants to tag a release and generate a changelog.
---

# Git Team Workflow

**Main is always deployable. Branches live hours, not days. Every change reaches main through a small pull request.**

## Set up once (2 minutes)

From the repository root:
`python scripts/setup_git_conventions.py [--install-hook]`
It writes `.github/pull_request_template.md`, `.gitmessage` (commit template) and `.githooks/commit-msg` (rejects messages that are not Conventional Commits; merge, revert and fixup commits pass). `--install-hook` also runs `git config core.hooksPath .githooks` and `git config commit.template .gitmessage` for this clone; each teammate runs it once. Existing files are kept unless `--force`.

On GitHub (Settings, Branches): protect `main`, require a pull request and passing CI; allow squash merge only, and delete branches after merge.

## Daily loop

```bash
git switch main && git pull --rebase
git switch -c feat/upload-csv            # type/short-description
# ...small commits...
git fetch origin && git rebase origin/main   # before opening or updating the PR
git push -u origin feat/upload-csv           # open PR, get a review, squash-merge
```

- **Branch names:** `feat/`, `fix/`, `chore/`, `docs/`, `test/`, `refactor/` plus 2 to 4 words in kebab-case.
- **Commits:** `type(scope): summary` in the imperative, at most 72 characters: `feat(api): add CSV upload endpoint`, `fix(client): show error when upload fails`. Types: feat, fix, docs, style, refactor, perf, test, build, ci, chore, revert. Breaking change: `feat(api)!: ...` or a `BREAKING CHANGE:` footer.
- **Size:** a PR does one thing and is reviewable in 10 minutes (roughly under 400 changed lines). Split anything bigger.
- **Rebase your own branch, never shared ones.** After a rebase, `git push --force-with-lease` (never plain `--force`).

## Pull request review checklist

The template asks the author; reviewers check:
1. It does what the description says, and the demo path still works.
2. Tests added or updated; CI green.
3. No secrets, `.env` files, debug logs or commented-out code.
4. Errors handled; user input validated; the API contract (response envelope) is unchanged or the change is agreed.
5. Names are clear; no unrelated changes.
Approve with small nits instead of blocking; block only for bugs, security or contract breaks.

## Hackathon mode

Same rules, faster: merge every 1 to 2 hours; one integrator owns main and redeploys after merges; review can be a 2-minute screen share; pair on conflicts instead of resolving someone else's code alone. Never push to main directly unless you are the integrator fixing a broken deploy.

## Conflicts

1. `git fetch origin && git rebase origin/main` (or `git merge origin/main` if the branch is shared).
2. For each file: keep both intentions, not just your side. Search for `<<<<<<<`, edit, `git add <file>`, `git rebase --continue`.
3. Run the tests and the app before pushing. Unsure? `git rebase --abort` and pair with the other author.
Prevent them: small PRs, merge often, one owner per area, agree shared files (routes index, App.jsx, constants) and keep edits there small.

## Undo and recover

See `references/undo-recipes.md` for: amending the last commit, undoing a pushed commit with `revert`, restoring a file, moving commits to a new branch, recovering "lost" work with `reflog`, and removing a committed secret (rotate it first).

## Releases and changelog

Tag versions with SemVer (`v1.2.0`; feat bumps minor, fix bumps patch, breaking bumps major). Generate notes from commits since the last tag:
`python scripts/changelog.py [--since v1.1.0] [--version v1.2.0] [--write CHANGELOG.md]`
It groups Conventional Commits into Features, Fixes, Breaking changes and Other, with short hashes.

## Files

- `scripts/setup_git_conventions.py` - PR template, commit template and commit-msg hook (standard library only)
- `scripts/changelog.py` - changelog section from Conventional Commits since the last tag
- `references/undo-recipes.md` - safe commands for common mistakes
