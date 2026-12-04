---
name: hackathon-workflow
description: Runs a hackathon from kickoff to submission as a time-boxed plan - prep checklist, idea and scope, scaffold and deploy in the first hours, vertical-slice building with frequent merges, feature freeze, demo polish, pitch and submission - with a generated hour-by-hour schedule, team roles, a live HACKATHON.md board and go or cut decisions at each checkpoint. Use when the user says they are in or preparing for a hackathon, game jam, buildathon or demo day, asks how to plan 24 or 48 hours, what to build first, how to split work in a team, whether to cut a feature, or what to do in the last hours before judging. Delegates to hackathon-idea-to-mvp, hackathon-mvp-scaffold and hackathon-demo-pitch.
---

# Hackathon Workflow

A hackathon is judged on a working demo of one sharp idea, not on code volume. Every decision below protects three things: **a deployed app that never breaks, a demo path that always works, and a submission sent before the deadline.**

## Start here

1. **Make the plan.** Ask for: total hours, start time, team size and skills, the judging criteria, any required tech or sponsor prizes, and the submission deadline (often earlier than the end of coding). Then run:
   `python scripts/hackathon_plan.py --hours 24 --start "2026-12-05 10:00" --team 3 --out HACKATHON_PLAN.md`
   It prints an hour-by-hour schedule with checkpoints, feature freeze, the submission buffer and sleep blocks (`--sleep 4` for events over 20 hours).
2. **Create the board.** Copy `assets/HACKATHON.md` into the project root and keep it current. It is the single source of truth for the idea, scope, cut list, owners, decisions and demo path; an agent reads it at the start of every session instead of re-asking.
3. **Install the rules.** `npx ai-custom-skills rules --profile hackathon` writes agent rules (CLAUDE.md, AGENTS.md, Cursor) that keep every assistant in hackathon mode: smallest working change, no gold plating, demo path first.

## The phases (percent of total coding time)

| Phase | Time | Output | Skill |
|---|---|---|---|
| 0. Prep (before start) | - | Accounts, deploy targets, template tested, rules installed | this skill, `references/phase-checklists.md` |
| 1. Idea and scope | 8-10% | One-line pitch, MVP spec, cut list, demo story | `hackathon-idea-to-mvp` |
| 2. Scaffold and deploy | 5-8% | Repo, running app, **deployed hello world**, CI green | `hackathon-mvp-scaffold`, `deploy-web-app` |
| 3. Build core slices | ~50% | The demo path working end to end, merged often | `git-team-workflow`, `backend-expressjs`, `frontend-reactjs` |
| 4. Freeze and polish | 12-15% | No new features; bugs fixed, seed data, loading/empty states | `debug-*` skills, `security-audit` (quick pass) |
| 5. Demo and submit | 12-15% | Pitch, rehearsals, backup video, submission sent | `hackathon-demo-pitch` |
| Buffer | 5% | Absorbs the thing that always goes wrong | - |

## Rules that win hackathons

- **Deploy in the first two hours.** A hello-world on the real host exposes CORS, env-var and build problems while they are cheap. Redeploy after every merge to main.
- **Build the demo path, not the product.** List the 3 to 5 screens the judges will see in order; build exactly those, end to end, before anything else. Hardcode or seed what the demo does not exercise (settings, profile, admin).
- **Vertical slices.** Each task delivers one user-visible step through UI, API and data. Never "build the whole backend, then the whole frontend": integration at hour 20 is how teams lose.
- **Main is always demoable.** Short branches, merge every 1 to 2 hours, never push a broken main. If main breaks, fixing it beats every other task.
- **Fake it honestly.** Mock third-party APIs, payments and ML behind a clear interface when the real thing is slow or risky; say in the pitch what is mocked. Never claim mocked features are live.
- **Cut early, cut hard.** At every checkpoint, compare progress with the plan. Behind schedule means cutting scope from the cut list, never cutting sleep entirely or the demo rehearsal.
- **One owner per area.** Frontend, backend/data, integration/AI, pitch/design. Owners decide; the team lead breaks ties in under five minutes.
- **Rehearse at least twice** on the deployed URL, with the backup video recorded before the final hour.

## Checkpoints (go or cut)

At each checkpoint in the plan, answer in HACKATHON.md:
1. Does the deployed app still work? (If not, stop and fix.)
2. Which demo steps work end to end? Which are at risk?
3. What moves to the cut list now?
4. Is anyone blocked for more than 30 minutes? Pair them or reassign.

Signals to cut a feature immediately: it needs a new library nobody knows, it is not on the demo path, it has been "almost done" for two checkpoints, or it needs data you do not have.

## Using the AI assistant well under time pressure

- Give it the board: "Read HACKATHON.md, then implement demo step 2 as a vertical slice."
- Ask for the smallest change that works, with run instructions; review the diff, run it, commit.
- Use the debug skills' Reproduce, Trace, Solve, Clean loop for errors instead of guessing; paste the exact error.
- Generate seed data, README sections, the submission text and pitch drafts with the assistant; a human checks every claim.
- Do not let the assistant refactor working code during phases 4 and 5.

## Files

- `scripts/hackathon_plan.py` - hour-by-hour schedule with checkpoints, freeze, buffer and sleep blocks (standard library only)
- `assets/HACKATHON.md` - the live team board: idea, scope, owners, cut list, decisions, demo path, links
- `references/phase-checklists.md` - checklists for prep, each phase, and the final hour
- `references/team-roles.md` - role splits for solo to five-person teams, and how to hand off work
