---
name: github-actions-ci
description: Creates and fixes GitHub Actions CI/CD for web projects - generates a workflow that matches the repo (root, client/server folders, npm workspaces, pnpm or yarn, Python with uv or pip) running only the lint, typecheck, test and build scripts that exist, with caching, concurrency, least-privilege permissions, an optional deploy-on-main hook, branch protection guidance and a triage table for failing runs. Use when the user wants CI, GitHub Actions, automatic tests on pull requests, a deploy pipeline, caching or matrix builds, secrets in workflows, or asks why a workflow fails, is slow, or passes locally but fails in CI. For Playwright browser jobs see playwright-e2e-testing.
---

# GitHub Actions CI

CI answers one question on every push and pull request: **is main still safe to deploy?** Keep it under 5 minutes so people wait for it.

## Generate

```bash
python scripts/generate_ci.py [project-dir] [--deploy-hook] [--stdout] [--force]
```

It reads the repo and writes `.github/workflows/ci.yml`:
- one job per package (`client/`, `server/`, root, `apps/*`, `packages/*`), or one job for npm workspaces;
- the right install (`npm ci`, `pnpm install --frozen-lockfile`, `yarn install --immutable`) with dependency caching keyed on the lockfile;
- only the scripts that exist, in order: `lint`, `typecheck`, `test` (with `CI=true`), `build`;
- a Python job (uv or pip; ruff and pytest when configured);
- `permissions: contents: read`, a 15-minute timeout and `concurrency` that cancels superseded runs;
- `--deploy-hook`: after all jobs pass on a push to main, POSTs to the `RENDER_DEPLOY_HOOK_URL` secret (works with any host's deploy hook).

Review the output, commit it, push a branch and open a PR to see it run. Root `package.json` scripts that only delegate to sub-folders (`npm --prefix server ...`) are skipped, because the sub-folder jobs already run them.

## After the first green run

1. **Protect main** (Settings, Branches): require a PR, require the CI jobs to pass, require branches to be up to date for small teams, block force pushes.
2. **Commit lockfiles**; CI uses them for reproducible installs (`npm ci` fails without one).
3. **Secrets:** Settings, Secrets and variables, Actions. Reference as `${{ secrets.NAME }}`; never echo them. Pull requests from forks do not receive secrets.
4. **Add only what pays off:** e2e tests on main or nightly (`playwright-e2e-testing`), a matrix only for libraries that support several Node versions, preview deploys from the host's GitHub integration rather than custom workflow code.

## Rules

- Pin actions to a major version (`actions/checkout@v4`); pin to a commit SHA for security-sensitive repos.
- Least privilege: top-level `permissions: contents: read`; grant more per job only when needed (`pull-requests: write` to comment, `id-token: write` for OIDC deploys).
- Do not use `pull_request_target` with code checkout from the PR; it runs untrusted code with secrets.
- Never run `npm install` in CI when a lockfile exists; use `npm ci`.
- Fail fast and locally reproducible: every CI step should be a script the developer can run (`npm test`), not logic hidden in YAML.
- Keep deploy credentials in the host where possible (Vercel/Render/Netlify GitHub integrations deploy on push); use a deploy hook URL secret when CI must gate the deploy.

## When CI fails

| Symptom | Likely cause | Fix |
|---|---|---|
| `npm ci` fails: lockfile out of sync | `package.json` changed without updating the lockfile | Run `npm install` locally, commit `package-lock.json` |
| Passes locally, fails in CI | Different Node version, missing env var, OS case-sensitive paths (`import './Header'` vs `header.jsx`), timezone | Match Node via `.nvmrc`; set test env vars in the job; fix import casing; set `TZ` |
| Tests hang until timeout | Open handles: DB connection or server left open, watch mode | Close connections in `after`; run `vitest run`, not `vitest`; test the app, not `listen` |
| `Cannot find module` only in CI | Dependency in `devDependencies` of another package, or not committed | Add it to the right `package.json`; check `.gitignore` |
| Build fails with env errors | `VITE_*` vars needed at build time | Add them as workflow `env` (non-secret) or secrets |
| Slow runs | No cache, installing browsers every time, serial jobs | Lockfile cache (generated), cache Playwright browsers, split jobs |
| Workflow does not run | YAML error, wrong branch filter, file not in `.github/workflows/` | Check the Actions tab for parse errors; validate YAML; check `on:` |
| Permission denied pushing or commenting | Default token is read-only | Add the specific `permissions:` to that job |

## Files

- `scripts/generate_ci.py` - layout-aware workflow generator (standard library only)
- `references/workflow-recipes.md` - service containers (MongoDB, Postgres), matrix, caching Playwright and mongodb binaries, path filters, scheduled runs, release on tag, reusable workflows
