# AI Custom Skills

Agent skills, skill bundles and project rules files for AI coding assistants (Claude Code, Codex, Cursor, GitHub Copilot, Gemini CLI). Each skill is a folder with a `SKILL.md` and tested helper scripts. Skills are copied **into your project**, not into `node_modules`.

There is a full **hackathon kit**: plan the event, pick the idea, scaffold a tested MERN app with an optional AI endpoint, ship it with CI and a deploy check, run a security pass, and write the pitch and submission. See **[WORKFLOW.md](WORKFLOW.md)** for the end-to-end workflow.

## Quick start

```bash
# Hackathon: skills + rules in one minute
npx ai-custom-skills install --bundle hackathon
npx ai-custom-skills rules --profile hackathon --tool all

# Everyday development
npx ai-custom-skills install --bundle mern
npx ai-custom-skills rules --profile standard
```

Then ask your agent things like "Plan our 24h hackathon starting 10:00, team of 3" or "Scaffold a MERN app with a Report resource and the AI endpoint".

---

## Commands

| Command | What it does |
|---|---|
| `npx ai-custom-skills list` | All skills grouped by category |
| `npx ai-custom-skills info <skill>` | Description, scripts, references, dependencies and bundles of one skill |
| `npx ai-custom-skills bundles` | Ready-made skill sets: `hackathon`, `mern`, `devops`, `qa`, `ai`, `freelance` |
| `npx ai-custom-skills install` | Install all skills |
| `npx ai-custom-skills install <skill ...>` | Install the named skills plus the skills they require |
| `npx ai-custom-skills install --bundle <name>` | Install a bundle |
| `npx ai-custom-skills remove <skill ...>` | Remove installed skills |
| `npx ai-custom-skills rules` | Write agent rules files into the current project |
| `npx ai-custom-skills help` | Help and examples |

### Install options

| Option | Effect |
|---|---|
| *(default)* | Installs into `./.claude/skills/`, which Claude Code loads automatically |
| `--global` | Installs into `~/.claude/skills/` for every project on your machine |
| `--dir <path>` | Installs into any folder, e.g. `--dir skills` for the layout used before v1.3 |
| `--force` | Overwrites skills that are already installed (otherwise they are skipped) |

```
your-project/
└── .claude/
    └── skills/
        ├── hackathon-workflow/
        │   ├── SKILL.md
        │   ├── scripts/hackathon_plan.py
        │   ├── references/
        │   └── assets/HACKATHON.md
        └── ...
```

### Rules files

`rules` writes one shared rule set in the file each tool reads:

```bash
npx ai-custom-skills rules --profile hackathon --tool all
npx ai-custom-skills rules --profile standard --tool claude,cursor
```

| `--tool` | File |
|---|---|
| `claude` | `CLAUDE.md` |
| `agents` | `AGENTS.md` (Codex and other tools that read AGENTS.md) |
| `cursor` | `.cursor/rules/<profile>.mdc` |
| `copilot` | `.github/copilot-instructions.md` |
| `gemini` | `GEMINI.md` |
| `all` | All of the above (default: `claude,agents`) |

Profiles live in [`rules/`](rules):

- **`hackathon`:** ship a working, deployed demo fast. Read `HACKATHON.md` first, build vertical slices, keep main demoable, mock honestly, and freeze late changes.
- **`standard`:** correct, secure, reviewable changes. Plan first, test everything, run security checks, and ask before destructive actions.

Your existing content is kept: the rules go inside `<!-- ai-custom-skills:rules:start/end -->` markers, and later runs replace only that block. Switching profile is just another run.

---

## Available skills

| Skill | Category | What it does |
|---|---|---|
| `hackathon-workflow` | Hackathon | Time-boxed plan, roles, checkpoints, feature freeze, team board |
| `hackathon-idea-to-mvp` | Hackathon | Score ideas against judging criteria, MVP spec, demo path, task slices |
| `hackathon-mvp-scaffold` | Hackathon | Tested MERN starter in one command, optional Claude-powered AI endpoint |
| `hackathon-demo-pitch` | Hackathon | Timed pitch script, demo video plan, Devpost text, judge Q&A |
| `mern-stack-project` | Development | Plan and review a full MERN project across both layers |
| `frontend-reactjs` | Development | React + Redux Toolkit frontend conventions and templates |
| `backend-expressjs` | Development | Production Express/Node API conventions and templates |
| `sailsjs-api` | Development | Full Sails.js API endpoint: action, helper, validation, route, policy |
| `sailsjs-helper` | Development | Reusable Sails.js helper with Redis-first and error-log patterns |
| `python-project-setup` | Development | Modern Python project: uv, ruff, pytest, mypy, CI (verified scaffold) |
| `skill-creator` | Development | Create, test and optimise new skills |
| `git-team-workflow` | Workflow | Branches, Conventional Commits, PR template, commit hook, undo recipes, changelog |
| `github-actions-ci` | DevOps | Generate a CI workflow for npm/pnpm/yarn and Python projects |
| `docker-containerization` | DevOps | Production Dockerfiles, nginx config and a health-gated compose stack |
| `deploy-web-app` | DevOps | Pre-deploy checker and guides for Render, Vercel, Netlify, Railway |
| `security-audit` | Security | Secret and risky-code scanner, npm audit, OWASP checklist for MERN |
| `js-unit-integration-testing` | QA | Vitest/Jest/Supertest/Testing Library patterns and a test-gap report |
| `qa-test-strategy` | QA | Risk-based test plans, test design, bug reports, release checks |
| `playwright-e2e-testing` | QA | Playwright e2e setup, stable tests, CI and flaky-test triage |
| `debug-reactjs-error` | Debugging | Reproduce, trace, fix and clean up React bugs |
| `debug-expressjs-error` | Debugging | Reproduce, trace, fix and clean up Express bugs |
| `debug-mern-stack-error` | Debugging | Trace a bug across React, Express and MongoDB |
| `debug-sailsjs-error` | Debugging | Debug Sails.js actions, helpers, policies and Waterline |
| `prompt-writing` | Productivity | Write, test and improve LLM prompts |
| `agent-workflow-creator` | Productivity | Design and validate AI agent workflows (YAML, Mermaid) |
| `ai-workflow-builder` | Productivity | Run a workflow spec as tested Python, or map it to n8n/Make |
| `remotion-video-creator` | Content | Make MP4 videos from a storyboard with React and Remotion |
| `freelance-proposal-writer` | Freelance | Screen job posts and write tailored proposals |
| `freelance-client-onboarding` | Freelance | Scope of work, intake, kickoff and change requests |
| `freelance-invoicing-followups` | Freelance | Invoices with exact math and payment reminders |

`npx ai-custom-skills list` shows the exact summaries from `skills.json`. Skills that depend on others list them under `requires` in `skills.json`, and installing a skill installs its dependencies too. For example, `mern-stack-project` pulls in `backend-expressjs` and `frontend-reactjs`, and `hackathon-workflow` pulls in the other three hackathon skills.

### Bundles

| Bundle | Skills |
|---|---|
| `hackathon` | The 4 hackathon skills, `git-team-workflow`, `js-unit-integration-testing`, `github-actions-ci`, `deploy-web-app`, `security-audit`, `backend-expressjs`, `frontend-reactjs`, 3 MERN `debug-*` skills, `prompt-writing` |
| `mern` | `mern-stack-project`, backend and frontend skills, MERN debugging, unit and e2e testing, git, CI, Docker, deploy, security |
| `devops` | `git-team-workflow`, `github-actions-ci`, `docker-containerization`, `deploy-web-app`, `security-audit` |
| `qa` | `qa-test-strategy`, `js-unit-integration-testing`, `playwright-e2e-testing` |
| `ai` | `prompt-writing`, `agent-workflow-creator`, `ai-workflow-builder`, `skill-creator` |
| `freelance` | `freelance-proposal-writer`, `freelance-client-onboarding`, `freelance-invoicing-followups` |

### Highlights

- **A hackathon starter that runs.** `scaffold_mern_mvp.py` generates about 50 files:
  - Express 5 + Mongoose 9 API with validation, a standard response envelope and an in-memory fallback, so it runs without MongoDB.
  - React 19 + Vite client with loading, empty and error states.
  - Server and client tests, seed data, GitHub Actions CI, and Render, Vercel and Netlify configs.
  - With `--with-ai`, an endpoint that calls Claude through the official SDK, with a mock mode for demos without a key.

  The generated app was installed, tested, built and run before release.
- **Helper scripts need only the Python standard library.** There are scripts for the event timeline, idea scoring, pitch timing, changelogs, test gaps, CI generation, Dockerfiles, deploy checks and security scanning. Scripts that check things exit non-zero on problems, so you can use them in CI.
- **Safer debugging.** The `debug-*` skills tag temporary logs with `// [DEBUG]`. Their `cleanup_logs.py` removes only tagged debug statements (never real code) and has `--dry-run` and `--check` modes.
- **Freelance toolkit.** Screen job posts and write proposals, onboard and scope clients, and invoice and chase payments. Drafts are for a human to review and send; nothing is submitted automatically.

---

## Skill structure

Each skill folder follows this layout (only `SKILL.md` is required):

```
skills/
└── <skill-name>/
    ├── SKILL.md          # Frontmatter (name, description) + core instructions, under 500 lines
    ├── references/       # Detail loaded only when needed (one level deep from SKILL.md)
    ├── scripts/          # Helper scripts (Python/JS) the skill runs
    ├── assets/           # Templates and files used in the output
    └── evals/            # Optional test prompts with expected behaviour
```

---

## Adding a new skill

1. Create a new folder under `skills/` named in lowercase-with-hyphens. The name must equal the `name` in the frontmatter, and must not contain "claude" or "anthropic".
2. Write `SKILL.md`. Start with a `description` of at most 1024 characters that says what the skill does and when to use it, then the instructions. Keep the body under 500 lines and move detail into `references/`.
3. Add an entry to `skills.json` with `name`, `category`, a one-line `summary` (under 90 characters) and, if needed, `requires`. Add the skill to any bundles it belongs in.
4. Run `npm run sync` to copy the description into `skills.json`, then `npm run validate`. The validator checks:
   - frontmatter, naming and length limits
   - that every referenced path exists
   - that the manifest matches the folders
   - that bundles name real skills
   - that every rules profile exists
5. Test any scripts you add. Prefer scripts that use only the standard library, and state any dependency in the `SKILL.md`.

CI (`.github/workflows/validate.yml`) runs the validator, compiles every Python script, runs the workflow runtime tests and smoke-tests the CLI on every push and pull request.

---

## License

MIT © Ravi Patel
