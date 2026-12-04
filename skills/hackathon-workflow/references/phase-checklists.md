# Phase checklists

## 0. Prep (the days before)

- [ ] Read the rules: team size, what may be prepared in advance (usually: no project code before kickoff; templates and boilerplate are often allowed - check), license and IP terms, submission format.
- [ ] Note the judging criteria and their weights; note sponsor prizes and their required tech.
- [ ] Accounts ready and logged in for everyone: GitHub, the deploy hosts (e.g. Vercel/Netlify, Render/Railway), MongoDB Atlas or another database, any AI API keys, the submission platform (e.g. Devpost).
- [ ] Test the scaffold once (`hackathon-mvp-scaffold`): it installs, runs, tests and deploys on your machines.
- [ ] Install skills and rules into a blank folder you will start from: `npx ai-custom-skills install --bundle hackathon` and `npx ai-custom-skills rules --profile hackathon`.
- [ ] Laptop: chargers, an extension cable, Node and Python installed, Docker optional, a screen recorder that works (test it), a phone hotspot as backup internet.
- [ ] Agree on communication: one chat channel, one board (HACKATHON.md), one person who owns main.

## 1. Idea and scope

- [ ] 15 minutes of silent idea writing, then share; score with `hackathon-idea-to-mvp` (`score_ideas.py`).
- [ ] Pick one idea; write the one-line pitch and the demo path (3 to 5 steps).
- [ ] Write Must / Should / Mocked / Cut. If Must has more than 5 items, cut.
- [ ] Data model and API list on one page; agree on the response format before splitting work.
- [ ] Fill HACKATHON.md; assign owners per demo step.

## 2. Scaffold and deploy

- [ ] Generate the project, push to GitHub, add teammates.
- [ ] `npm run dev` works for everyone; `npm test` passes.
- [ ] Deploy frontend and API; set env vars on the hosts; the deployed frontend calls the deployed API (CORS works).
- [ ] CI runs on every push (the scaffold includes a workflow).
- [ ] Put all URLs in HACKATHON.md.

## 3. Build

- [ ] Work in vertical slices following the demo path; each slice merged when it works end to end.
- [ ] Branch per slice, PR or quick review, merge every 1 to 2 hours (`git-team-workflow`).
- [ ] Redeploy after merges; click through the demo path on the deployed URL at every checkpoint.
- [ ] Seed realistic demo data early (names, numbers and images that tell the story).
- [ ] Log decisions and cuts in HACKATHON.md.

## 4. Freeze and polish

- [ ] No new features. Bugs on the demo path first, then everything else.
- [ ] Loading, empty and error states on demo screens; no console errors; no placeholder text.
- [ ] Quick security pass (`security-audit`): no secrets in the repo, no open admin routes, env vars only on the host.
- [ ] Mobile/projector check: readable at 1280x720, large enough font, high contrast.
- [ ] README: what it is, screenshots, how to run, tech stack, team (`hackathon-demo-pitch` can draft it).

## 5. Demo and submit

- [ ] Pitch script timed to the limit, with the demo path as the middle (`hackathon-demo-pitch`).
- [ ] Rehearsal 1 on the deployed URL; fix the top three problems; rehearsal 2.
- [ ] Backup video recorded and uploaded (unlisted), linked in the submission.
- [ ] Submission form filled and **sent** before the buffer; screenshots attached; repo public if required.
- [ ] Demo device: logged in, tabs open, notifications off, zoom set, battery charged, offline fallback (video) ready.

## The final hour

- Do not merge anything that has not been run on the deployed URL.
- If the deployed app breaks: roll back to the last working deploy (most hosts keep previous deploys) instead of debugging live.
- If something fails during the live demo: say what should happen, switch to the backup video, continue the pitch. Judges forgive a failed demo handled calmly.
