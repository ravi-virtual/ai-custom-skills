# Workflow: from idea to shipped app with AI agents

How the skills, rules files and scripts in this package fit together. Two tracks:

- **Hackathon track:** 24 to 48 hours, a team of 1 to 5, and the goal is a working deployed demo plus a strong pitch.
- **Standard track:** ongoing product or client work, where the goal is correct, tested, secure releases.

Script paths below are relative to the installed skill folder (`.claude/skills/<skill>/`). Your agent runs them for you when you ask in plain language. You can also run them yourself, with Python 3.9+ (standard library only).

---

## 0. One-time setup (5 minutes)

```bash
# in your project folder (or an empty folder for a hackathon)
npx ai-custom-skills install --bundle hackathon        # or: --bundle mern, devops, qa, ai, freelance
npx ai-custom-skills rules --profile hackathon --tool all   # or: --profile standard
git add .claude CLAUDE.md AGENTS.md GEMINI.md .cursor .github && git commit -m "chore: add agent skills and rules"
```

- **Skills** go to `.claude/skills/`. Claude Code loads them automatically. For other agents, the rules files point to them by name, or you can open the `SKILL.md` you need.
- **Rules** are written to `CLAUDE.md` (Claude Code), `AGENTS.md` (Codex and other AGENTS.md readers), `.cursor/rules/<profile>.mdc` (Cursor), `.github/copilot-instructions.md` (Copilot) and `GEMINI.md` (Gemini CLI). Your own content in those files is kept: the rules sit inside a marked block that later runs replace. Re-run with `--profile standard` after the event to switch modes.
- To install for every project on your machine, add `--global` (installs to `~/.claude/skills`).

---

## Hackathon track

```mermaid
flowchart LR
  A[Kickoff<br/>hackathon-workflow] --> B[Idea and MVP spec<br/>hackathon-idea-to-mvp]
  B --> C[Scaffold and deploy<br/>hackathon-mvp-scaffold<br/>deploy-web-app]
  C --> D[Build vertical slices<br/>backend / frontend skills<br/>git-team-workflow]
  D --> E[Feature freeze<br/>tests, security-audit]
  E --> F[Demo and pitch<br/>hackathon-demo-pitch]
  F --> G[Submit]
  D -. bug .-> X[debug-* skills]
  X -.-> D
```

| Phase (24h event) | Goal | Ask your agent | Skill | Script | Output |
|---|---|---|---|---|---|
| **Kickoff** (0:00 to 0:30) | Timeline, roles, team board | "Plan our 24h hackathon starting 10:00, team of 3" | `hackathon-workflow` | `scripts/hackathon_plan.py --hours 24 --start "2026-12-05 10:00" --team 3 --out HACKATHON_PLAN.md` | `HACKATHON_PLAN.md`, `HACKATHON.md` from `assets/HACKATHON.md` |
| **Idea** (to about 2:00) | Pick one idea, define the demo path | "Score these three ideas against the judging criteria" | `hackathon-idea-to-mvp` | `scripts/score_ideas.py --template > ideas.json`, then `scripts/score_ideas.py ideas.json` | Ranked ideas with risks, MVP spec, task slices |
| **Setup** (to about 3:30) | Running app, deployed "hello world", CI | "Scaffold a MERN app for this, resource Report, with the AI endpoint" | `hackathon-mvp-scaffold`, `github-actions-ci`, `deploy-web-app` | `scripts/scaffold_mern_mvp.py --name my-app --resource Report --with-ai`; `scripts/predeploy_check.py my-app` | Working app with tests, CI, deploy configs, live URL |
| **Build** (about 50% of the time) | One demo step at a time, end to end | "Build demo step 2: upload a CSV and show the summary" | `backend-expressjs`, `frontend-reactjs`, `js-unit-integration-testing`, `git-team-workflow`, `prompt-writing` | `scripts/test_gap_report.py my-app` | Small PRs, each one demoable, merged to main |
| **Checkpoints** (every 3 to 4 hours) | Demo path still works on the live URL; cut scope | "Run the checkpoint from HACKATHON.md" | `hackathon-workflow` | none | Updated Now / Next / Cut lists |
| **Feature freeze** | Stop features; fix, seed, polish | "We're frozen. Run the security pass and fix highs" | `security-audit`, `deploy-web-app`, `debug-*` | `scripts/security_scan.py my-app --npm-audit`; `scripts/predeploy_check.py my-app` | No high findings, seed data, stable deploy |
| **Pitch** (last 15%) | Script, video, submission text | "Write the 3-minute pitch and the Devpost text" | `hackathon-demo-pitch` | `scripts/build_submission.py --template > project.json`, then `scripts/build_submission.py project.json --out-dir pitch/` | `pitch/PITCH.md`, `pitch/SUBMISSION.md`, `pitch/QA.md` |
| **Submit** (30 min buffer) | Everything in before the deadline | "Final submission checklist" | `hackathon-workflow`, `hackathon-demo-pitch` | none | Submitted links, video, repo |

### Rules the hackathon profile enforces

- Read `HACKATHON.md` at the start of every agent session. Work only on "Now"; never reopen the cut list without asking.
- Build vertical slices and commit after each working slice. Keep `main` demoable and deployed.
- Mock slow or risky third parties behind a function and say so honestly.
- Last two hours: no dependency upgrades, refactors or schema changes. If the deploy breaks, roll back first.

### Team of 3 split (example)

| Person | Owns | Main skills |
|---|---|---|
| A: frontend | Demo screens, loading/empty/error states, seed data look | `frontend-reactjs`, `js-unit-integration-testing` |
| B: backend and deploy | API, data, CI, live URL | `backend-expressjs`, `github-actions-ci`, `deploy-web-app` |
| C: integration and pitch | AI or third-party calls, security pass, pitch, video, submission | `prompt-writing`, `security-audit`, `hackathon-demo-pitch` |

See `skills/hackathon-workflow/references/team-roles.md` for solo, 2, 4, 5 and 6+ person splits.

---

## Standard track

```mermaid
flowchart LR
  P[Plan<br/>mern-stack-project<br/>qa-test-strategy] --> B[Branch and build<br/>git-team-workflow<br/>stack skills]
  B --> T[Test<br/>js-unit-integration-testing<br/>playwright-e2e-testing]
  T --> R[PR and review<br/>git-team-workflow]
  R --> CI[CI<br/>github-actions-ci]
  CI --> S[Security check<br/>security-audit]
  S --> D[Release and deploy<br/>docker-containerization<br/>deploy-web-app]
  D --> O[Changelog<br/>git-team-workflow]
```

| Step | Skill | Script or command | Done when |
|---|---|---|---|
| Plan the change | `mern-stack-project`, `qa-test-strategy` | none | Plan agreed: files, approach, tests, risks |
| Set up conventions (once) | `git-team-workflow` | `scripts/setup_git_conventions.py --install-hook` | PR template, commit template, commit-msg hook |
| Build | `backend-expressjs`, `frontend-reactjs`, `sailsjs-*`, `python-project-setup` | none | Code follows the skill's structure and checklist |
| Test | `js-unit-integration-testing`, `playwright-e2e-testing` | `scripts/test_gap_report.py .` | New behaviour tested; no untested routes on critical paths |
| Debug | `debug-reactjs-error`, `debug-expressjs-error`, `debug-mern-stack-error`, `debug-sailsjs-error` | `scripts/cleanup_logs.py src --check` | Root cause fixed, regression test added, debug logs removed |
| CI (once) | `github-actions-ci` | `scripts/generate_ci.py . [--deploy-hook]` | `.github/workflows/ci.yml` runs tests and build on every PR |
| Containers (if needed) | `docker-containerization` | `scripts/scaffold_docker.py .` | Images build; compose stack is healthy |
| Security | `security-audit` | `scripts/security_scan.py . --npm-audit` | No high findings; checklist reviewed for auth, uploads and AI |
| Deploy | `deploy-web-app` | `scripts/predeploy_check.py .` | Checker passes; health check green on the live URL |
| Release notes | `git-team-workflow` | `scripts/changelog.py --version v1.4.0 --write CHANGELOG.md` | Changelog section and SemVer tag |

---

## Prompts that work well

- "Read HACKATHON.md and the rules, then tell me the next three tasks on the demo path."
- "Add a `Comment` resource following the existing `Task` files exactly, with tests."
- "The upload returns 500 on the deployed app but works locally. Use the debug skill."
- "Run the security scan and the pre-deploy check, fix what's high, and list what you didn't fix."
- "Write the pitch from HACKATHON.md: 3 minutes, judges are developers, wow moment is the live summary."

## Bundles

| Bundle | For | Install |
|---|---|---|
| `hackathon` | Plan, scaffold, build, test, ship and pitch in 24 to 48 hours | `npx ai-custom-skills install --bundle hackathon` |
| `mern` | Building and shipping MERN apps | `npx ai-custom-skills install --bundle mern` |
| `devops` | Git, CI, containers, deploys, security | `npx ai-custom-skills install --bundle devops` |
| `qa` | Test strategy, unit, integration and e2e tests | `npx ai-custom-skills install --bundle qa` |
| `ai` | Prompts, agent workflows, building skills | `npx ai-custom-skills install --bundle ai` |
| `freelance` | Proposals, onboarding, invoicing | `npx ai-custom-skills install --bundle freelance` |

Run `npx ai-custom-skills bundles` for the exact skill lists.
