---
name: hackathon-idea-to-mvp
description: Turns a hackathon theme into one winnable idea and a buildable MVP spec - generates and scores ideas against the judging criteria with a weighted matrix, checks feasibility for the time box and team, writes the one-line pitch, the demo path, Must/Should/Mocked/Cut scope, the data model and API contract, and splits the work into vertical slices. Use when a team is choosing what to build at a hackathon, has too many ideas or too big an idea, asks what the MVP should include, how to scope for 24 or 48 hours, which features to cut, or needs a spec so frontend and backend can work in parallel. Part of hackathon-workflow.
---

# Hackathon Idea to MVP

Output of this skill: **one chosen idea, a one-page MVP spec (`assets/mvp-spec.md`), and a task list of vertical slices**, written into HACKATHON.md. Keep this phase to about 10% of the event.

## 1. Collect constraints (ask, do not assume)

Theme or problem statements, judging criteria and weights, time box, team size and skills, required tech or sponsor prizes, what data or APIs are available, and the demo format (live, video, length).

## 2. Generate ideas

- 10 minutes alone, then share; aim for 6 to 10 candidates. When asked to generate them, mix: a direct take on the theme, a niche user group with a sharp pain, an existing workflow made 10x faster with AI or automation, and a sponsor-API showcase.
- Each idea is one sentence: **For [who], [product] [does what] so that [outcome], unlike [current way].** If it cannot be said in one sentence, it is two ideas.

## 3. Score them

Write ideas to JSON (`python scripts/score_ideas.py --template > ideas.json` gives the format), score each 1 to 5 per criterion as a team, then:
`python scripts/score_ideas.py ideas.json`
The script weights the scores by the judging criteria, ranks the ideas out of 100, and flags risks: low feasibility, more than five Must features, unknown tech on the critical path, missing data, and no demo moment. Defaults when the event gives no criteria: impact 3, feasibility 3, demo wow 2, originality 2, theme/sponsor fit 1. See `references/judging-criteria.md` for how to score honestly.

Pick the top idea unless its flags say it cannot be demoed in time; then take the next one. Pick in under 20 minutes.

## 4. Write the MVP spec (one page)

Fill `assets/mvp-spec.md`:

1. **One-line pitch and the problem** with a concrete number if possible.
2. **Demo path:** 3 to 5 steps the judges will see, in order, ending on the "wow" moment (the result, not a settings page).
3. **Scope:** Must (the demo breaks without it, at most 5), Should (only after Must works on the deployed URL), Mocked/Seeded (honestly labelled), Cut (written down so nobody reopens it).
4. **Data model:** only entities the demo touches, with fields.
5. **API contract:** method, path, body, response. One response envelope for every endpoint, e.g. `{ "success": true, "data": {}, "message": "" }`.
6. **Risks:** the unknown that could kill the demo (an API, a model, a dataset) and its fallback. Spike the riskiest part in the first build hour.

## 5. Split into vertical slices

Each task is one demo step through UI, API and data, small enough for 1 to 3 hours, with an owner and a "done when" line that can be checked on the deployed URL. Order: the walking skeleton (screen 1 calls a stub API that returns seeded data), then each demo step, then Should items. Put the list in HACKATHON.md "Now / Next".

## Scoping rules

- Breadth kills demos. One flow that works beats five flows that half-work.
- No auth unless the demo is about accounts; use a seeded demo user. No settings, profiles or admin pages unless they are the point.
- Prefer managed services and libraries the team already knows; a new framework is a cut-list item.
- AI features: call a hosted model API with a tight prompt and a cached or seeded fallback response for the demo.
- If a Must item is still unknown after a one-hour spike, replace it with a mock and say so in the pitch.

## Files

- `scripts/score_ideas.py` - weighted idea matrix with risk flags; `--template` prints the input format (standard library only)
- `assets/mvp-spec.md` - one-page MVP spec template
- `references/judging-criteria.md` - common criteria, how to score them, and idea red flags
