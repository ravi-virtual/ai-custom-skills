# Project rules: standard development

These rules apply to every AI assistant working in this repository. Optimize for **correct, secure, maintainable changes that are easy to review**.

## Before changing code

1. Read the relevant code, tests and docs first; follow the patterns already in the repository.
2. For anything bigger than a small fix, state the plan (files to touch, approach, tests) and confirm it before writing code.
3. Ask when requirements are ambiguous instead of guessing; list assumptions you made.

## Writing code

- Make the smallest change that fully solves the task; no unrelated refactors or formatting churn.
- Complete code only: no placeholders, TODOs or stubbed functions in delivered work.
- Validate all external input; handle errors explicitly; never swallow exceptions.
- Keep functions small and names descriptive; match the existing style, linting and formatting.
- Ask before adding a dependency; prefer the standard library and packages already in use.
- Environment variables are read in one config module and documented in `.env.example` (names only).
- API responses keep the project's envelope (`{ success, status, message, data }` in the MERN stack skills); breaking contract changes need agreement.

## Tests

- New behaviour comes with tests; bug fixes start with a failing test that reproduces the bug.
- Run the relevant tests and the linter before reporting a task as done, and show the result. Never delete, skip or weaken a test to make it pass.
- Prefer API integration tests and component tests on critical paths (`js-unit-integration-testing`); end-to-end tests for the main journeys (`playwright-e2e-testing`).

## Security

- Never print, commit or hardcode secrets; never put secrets in client-side (`VITE_*`) variables.
- Every endpoint that touches a record checks that the user may access it, on the server.
- No `eval`, no request objects passed straight into database queries, no stack traces in production responses.
- Run `security-audit` before releases and when adding auth, uploads, payments or AI features.

## Git

- Branch per change (`feat/...`, `fix/...`), Conventional Commits, small pull requests with the template filled in (`git-team-workflow`).
- Never force-push shared branches or rewrite `main`; never commit `.env` files or build output.

## Safety

- Ask before destructive or outward-facing actions: deleting files or data, migrations on shared databases, history rewrites, deploys, publishing packages, sending messages.
- Do not change CI, deploy or infrastructure settings unless that is the task.

## When something breaks

Reproduce, read the exact error, trace it to the root cause, fix it, add a regression test, and remove temporary debug logging (`debug-*` skills). Report the cause, not just the symptom.

## Skills to use

| Need | Skill |
|---|---|
| Project structure (MERN) | `mern-stack-project`, `backend-expressjs`, `frontend-reactjs` |
| Sails.js | `sailsjs-api`, `sailsjs-helper` |
| Python projects | `python-project-setup` |
| Test strategy and tests | `qa-test-strategy`, `js-unit-integration-testing`, `playwright-e2e-testing` |
| Debugging | `debug-mern-stack-error`, `debug-reactjs-error`, `debug-expressjs-error`, `debug-sailsjs-error` |
| Git and reviews | `git-team-workflow` |
| CI, containers, deploys | `github-actions-ci`, `docker-containerization`, `deploy-web-app` |
| Security | `security-audit` |
| Prompts and AI workflows | `prompt-writing`, `agent-workflow-creator`, `ai-workflow-builder` |

## Definition of done

The change works, tests and linting pass, docs and `.env.example` are updated if behaviour or config changed, and the summary says what changed, how it was verified, and any remaining risks or follow-ups.
