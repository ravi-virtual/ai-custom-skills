# Pitch and demo reference

## Pitch variants

| Format | Shape |
|---|---|
| 1 minute (lightning) | Problem with a number (10 s), one-liner (10 s), the wow moment only (30 s), close (10 s). Use the video if switching screens costs time. |
| 3 minutes (most common) | Structure in SKILL.md. Demo about half the time. |
| 5 minutes | Add a second demo path or an edge case, a sentence on validation (who you talked to), and 30 s on architecture. Keep the demo under 2:30. |
| Expo table / science-fair judging | 30-second version on repeat; the app open on the wow screen; a printed one-pager or QR; let judges click. |
| Recorded video only | 2 to 3 minutes, captions on, voice-over recorded separately from the screen capture, no dead air while loading. |

## Driving the demo

- One driver, one speaker. The driver rehearses the clicks; the speaker never says "click here".
- Prepare state: logged in, seeded data, forms pre-filled or pasted from a snippet, tabs open in order, everything else closed.
- Browser: zoom 125-150%, hide bookmarks bar, full screen (F11), dark mode off on projectors, notifications off, Wi-Fi plus phone hotspot ready.
- Narrate outcomes: "Meena sees which items will spoil first", not "I'm clicking the risk tab".
- Pause one second on the wow moment and say what just happened.
- Have a "reset demo" path (seed script or a second account) so a rehearsal never leaves broken state.

## Backup video

Record after the feature freeze, before the final rehearsal:
1. Screen capture at 1920x1080 (or 1280x720) of the full demo path, at the zoom you will present at.
2. Record the voice-over separately, or record live and trim; add captions if the platform allows.
3. Cut loading waits; keep it within the submission limit (often 2 to 3 minutes).
4. Upload unlisted (YouTube, Loom, Google Drive with link access) and test the link in a private window.
5. Download a local copy to the demo laptop for offline playback.

## Judge Q&A

Answer pattern: direct answer in one sentence, then one piece of evidence ("We tested it with three shop owners; two asked to keep using it"). If you do not know, say so and say how you would find out. Never bluff about features or data.

Common questions:
- Who is the user, and did you talk to any?
- What is different from what exists?
- What is real and what is mocked?
- What was technically hardest? What would you do differently?
- How does it scale? What breaks first?
- Privacy, security, misuse, and wrong AI output?
- Business model or sustainability?
- What is next, and what would you need?

Assign each question to the teammate who knows the answer best, and rehearse the handover ("Priya built that part, she'll answer").

## Submission text checks

- Matches what was built; limitations stated.
- Links work in a private window; repo public if required; README explains how to run.
- Screenshots: the wow moment first.
- Built-with tags include sponsor tech for sponsor prizes.
- All team members added on the platform before the deadline.
