# Judging criteria and honest scoring

Use the event's published criteria and weights when they exist. Otherwise these are the usual ones.

| Criterion (key) | Judges ask | Score 5 when | Score 1 when |
|---|---|---|---|
| `impact` | Does it matter? To whom, how much? | A named user group with a painful, frequent problem; the outcome is measurable | "Everyone" as the user; nice-to-have |
| `feasibility` | Can this team ship the demo path in the time box? | Team knows the stack; data and APIs in hand; at most 5 Must features | Needs new tech, unavailable data, or training a model |
| `demo_wow` | Will the demo make people lean in? | Visible transformation in under 30 seconds: input in, impressive result out | Mostly forms, settings, or a result judges must imagine |
| `originality` | Have judges seen it ten times today? | Fresh angle, niche user, or unusual combination | Generic to-do, chat-with-PDF, or clone without a twist |
| `fit` | Matches the theme, track or sponsor prize? | Uses sponsor tech meaningfully and on-theme | Off-theme or sponsor tech bolted on |
| `technical` (some events) | Is the engineering impressive? | Hard part solved, working end to end, clean architecture | Mostly UI mockups |
| `design` (some events) | Is it usable and polished? | Clear flow, consistent UI, good empty/loading states | Raw default UI, confusing flow |

## Scoring honestly

- Score each criterion separately, as a team, in 1 to 2 minutes per idea; take the median, not the loudest voice.
- Feasibility is scored by the people who will build it.
- Write the demo moment before scoring `demo_wow`. If you cannot describe it, score 2.
- Ties: pick the idea with fewer flags; then the one the team is most excited about (energy matters at hour 20).

## Red flags in an idea

- The value only appears after weeks of use (habit, network effects, long-term savings) - show a simulated "week later" state instead, or pick another idea.
- Needs real users' private data (health, finance) - use synthetic data and say so.
- Depends on one external API you have not called yet - spike it in the first hour.
- Requires training a model - use a hosted model or a rule-based baseline.
- Hardware that has not arrived or been tested.
- More than one "and" in the one-line pitch.

## Idea patterns that demo well

- Before/after transformations: messy input, clean useful output (documents, data, images, schedules).
- Live data on a map or timeline that changes as you interact.
- A 10x faster version of a slow real workflow, timed side by side.
- AI that takes an action (creates, fills, books, labels) rather than only chatting.
- A tool for a specific underserved group, with a quote or number from a real person.
