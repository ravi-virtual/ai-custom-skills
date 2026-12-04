---
name: hackathon-demo-pitch
description: Prepares everything judges see at a hackathon - a timed pitch script built around a live demo path, a 5 to 7 slide outline, a backup demo video plan, likely judge questions with answers, and the written submission (Devpost-style sections, README, built-with list) - generated from one project JSON with checks for timing, missing links and placeholder text. Use when the user needs to pitch or present a hackathon project, write the submission or project description, prepare a demo or demo video, rehearse for judging, answer judge Q&A, or has a few hours left and must package what they built. Part of hackathon-workflow.
---

# Hackathon Demo and Pitch

Judges remember **one problem, one clear demo moment, and one reason it matters.** Everything here serves that. Start this phase at the feature freeze, not in the last hour.

## Workflow

1. **Collect the facts** into `project.json` (`python scripts/build_submission.py --template > project.json`): name, one-line pitch, problem with a number, users, what it does, the demo steps, how it was built, challenges, what was mocked, what's next, team, links, the pitch length and the judging criteria. Fill it from HACKATHON.md and the repo; ask the team for anything missing. Never invent results, users or numbers.
2. **Generate drafts:** `python scripts/build_submission.py project.json --out-dir pitch/` writes:
   - `pitch/PITCH.md` - a script timed to the limit (word budget at about 140 words per minute) with the demo in the middle
   - `pitch/SUBMISSION.md` - Devpost-style sections ready to paste
   - `pitch/QA.md` - likely judge questions with answer stubs drawn from the facts
   It prints warnings: script too long for the time, missing links (repo, demo, video), placeholder text, mocked features not disclosed, no number in the problem.
3. **Edit for the room.** Read the script aloud, cut until it fits with 10% spare time, and make the language concrete. Use `assets/slides-outline.md` for 5 to 7 slides; slides support the demo, they do not replace it.
4. **Record the backup video** before the final rehearsal (`references/pitch-and-demo.md`, "Backup video"). Upload unlisted; link it in the submission.
5. **Rehearse twice on the deployed URL** with a timer, then fix the top three problems. One person presents, one drives the demo, one watches time.
6. **Submit before the buffer**: form, repo link (public if required), deployed URL, video, screenshots, built-with tags, team members added. Then rehearse again if there is time.

## Pitch structure (3 minutes; scale for others)

| Part | Time | Content |
|---|---|---|
| Hook + problem | 0:00-0:25 | A person, a moment, a number. "Every week, a small grocer throws away 8% of fresh stock." |
| Solution | 0:25-0:40 | The one-line pitch. |
| **Live demo** | 0:40-2:10 | The demo path, 3 to 5 steps, ending on the wow moment. Narrate the user's goal, not the clicks. |
| How it works | 2:10-2:35 | One sentence of architecture and the hard part you solved; name sponsor tech if relevant. |
| Impact + next | 2:35-2:55 | Who benefits, how much, what comes next. |
| Close | 2:55-3:00 | Name and the one line again. |

## Rules

- The demo shows outcomes, not navigation. Pre-fill forms, pre-log-in, and seed data so every click shows value.
- Say what is mocked or simulated. Judges respect honesty and punish discovered fakes.
- No live coding, no terminal, no "let me just..." during the demo. Close other apps, silence notifications, zoom the browser to 125-150%.
- If the demo fails: say what should happen, switch to the backup video at that step, keep going.
- Map the pitch to the judging criteria; if "technical difficulty" is weighted, name the hard problem explicitly.
- The submission text and README must match the product as built, including limits.

## Files

- `scripts/build_submission.py` - generates PITCH.md, SUBMISSION.md and QA.md from project JSON and checks timing, links and placeholders (standard library only)
- `assets/slides-outline.md` - 5 to 7 slide outline with what goes on each slide
- `references/pitch-and-demo.md` - pitch variants (1, 3, 5 minutes, expo table), demo driving, backup video, judge Q&A
