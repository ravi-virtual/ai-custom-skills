# Project rules: hackathon mode

We are building a demo for judges under a hard deadline. Optimize for **a working, deployed demo path**, not for completeness. These rules apply to every AI assistant working in this repository.

## Start of every session

1. Read `HACKATHON.md` (idea, demo path, scope, cut list, owners, decisions). If it does not exist, ask whether to create it from the `hackathon-workflow` skill.
2. Work only on items in "Now" or what the user asks. Never reopen items on the cut list without asking.
3. Check the time phase: before feature freeze you may add features on the demo path; after freeze, only bug fixes, seed data and polish.

## How to build

- **Vertical slices:** one demo step at a time through UI, API and data, end to end, then commit. No "all the backend first".
- **Smallest change that works.** No refactors of working code, no new abstractions, no new libraries unless the task cannot be done without them. Ask before adding a dependency.
- **Keep main demoable.** Run the app and `npm test` before saying a task is done. Never leave the build or the deployed app broken.
- **Mock honestly.** When a third-party API, payment or model is slow or risky, put it behind a function with a mock mode and say so in HACKATHON.md.
- **Seed data tells the story:** realistic names, numbers and states; enough items for lists and charts to look alive.
- Prefer the stack and conventions already in the repo; follow existing file patterns exactly when adding a resource.

## Conventions (MERN scaffold)

- API responses: `{ success, status, message, data }`; errors add `error: { code, details }`. Do not change the shape without agreement.
- Environment variables are read only in `server/src/config/constants.js`; document new ones in `.env.example` (names only).
- Validate every write (body types, lengths, allowed fields). Controllers use try/catch and `next(err)`.
- Client calls go through the shared Axios instance and per-resource API modules. Every screen on the demo path has loading, empty and error states.

## Git

- Short branches `feat/...`, `fix/...`; Conventional Commits (`feat(api): add upload endpoint`).
- Commit after each working slice. Never force-push `main`. Never commit `.env` or secrets.

## Safety

- Never print, commit or hardcode secrets; keep keys in environment variables on the server only (never in `VITE_*`).
- Ask before destructive actions: deleting files or data, resetting git history, dropping collections, changing deploy settings.
- During the last two hours: no dependency upgrades, no large refactors, no schema changes.

## When something breaks

Reproduce, read the exact error, trace to the cause, fix, remove temporary logs (`debug-*` skills). If the deployed app breaks near the deadline, roll back to the last good deploy first, then debug.

## Skills to use

| Need | Skill |
|---|---|
| Plan the event, checkpoints, cuts | `hackathon-workflow` |
| Pick the idea, MVP spec, task slices | `hackathon-idea-to-mvp` |
| Start the project | `hackathon-mvp-scaffold` |
| Backend / frontend conventions | `backend-expressjs`, `frontend-reactjs` |
| Tests | `js-unit-integration-testing` |
| Git, PRs, undo | `git-team-workflow` |
| CI and deploy | `github-actions-ci`, `deploy-web-app` |
| Errors | `debug-mern-stack-error`, `debug-reactjs-error`, `debug-expressjs-error` |
| Security pass before submission | `security-audit` |
| Pitch, video, submission | `hackathon-demo-pitch` |
| AI prompts in the product | `prompt-writing` |

## Definition of done (per task)

Works end to end on the demo path locally, tests pass, committed with a Conventional Commit message, merged, and checked on the deployed URL. Report back in three lines: what changed, how to run or see it, anything left or risky.
