#!/usr/bin/env python3
"""hackathon_plan.py - turn hackathon length, start time and team size into a time-boxed plan.

Usage:
  python hackathon_plan.py --hours 24 --start "2026-12-05 10:00" [--team 3]
                           [--sleep 4] [--checkpoint-every 3] [--submit-buffer 30]
                           [--out HACKATHON_PLAN.md]

Phases (share of awake time): idea 9%, scaffold+deploy 7%, build 50%, freeze+polish 14%,
demo+submit 15%, buffer 5%, with caps for long events (the rest goes to building). Sleep is split
into one block per night (max 6h each) between deploy and the demo phase, at 01:00-05:00 when possible. Prints Markdown, or writes it with --out. Standard library only.
"""
import argparse
import sys
from datetime import datetime, timedelta

PHASES = [
    ("1. Idea and scope", 0.09, "One-line pitch, MVP spec, cut list, demo story", "hackathon-idea-to-mvp"),
    ("2. Scaffold and deploy", 0.07, "Repo running locally, hello world deployed, CI green", "hackathon-mvp-scaffold, deploy-web-app"),
    ("3. Build core slices", 0.50, "Demo path working end to end on the deployed URL", "git-team-workflow + stack skills"),
    ("4. Freeze and polish", 0.14, "No new features: bugs, seed data, empty/loading states", "debug-* skills, security-audit"),
    ("5. Demo and submit", 0.15, "Pitch, 2 rehearsals, backup video, submission sent", "hackathon-demo-pitch"),
    ("Buffer", 0.05, "Absorb the surprise; submit early", "-"),
]

ROLES = {
    1: ["You: everything. Order: demo path UI with mocked data, then real API, then data, then pitch."],
    2: ["A: frontend + pitch/design", "B: backend/data + deploy/integration"],
    3: ["A: frontend (demo screens)", "B: backend/data + deploy", "C: integration/AI/third-party + pitch, demo video, submission"],
    4: ["A: frontend", "B: backend/data", "C: integration/AI/third-party + deploy/CI", "D: product/pitch: board, seed data, QA, slides, video, submission"],
    5: ["A: frontend", "B: frontend/UX polish", "C: backend/data", "D: integration/AI + deploy/CI", "E: product/pitch: board, QA, slides, video, submission"],
}


def fmt(t):
    return t.strftime("%a %H:%M")


def hm(minutes):
    h, m = divmod(int(round(minutes)), 60)
    return f"{h}h{m:02d}" if h else f"{m}m"


CAPS = {"1.": 180, "2.": 150, "4.": 360, "5.": 240, "Bu": 90}  # minutes; the rest goes to building


def split_sleep(sleep_minutes):
    """At most 6 hours per block (one block per night)."""
    if sleep_minutes <= 0:
        return []
    n = int(-(-sleep_minutes // 360))
    return [sleep_minutes / n] * n


def find_sleep_slots(start, lo, hi, blocks):
    """Awake-minute offsets in [lo, hi) where each sleep block starts, at night (01:00-05:00) if possible."""
    slots, x, shift = [], lo, 0
    for i, b in enumerate(blocks):
        found = None
        x += (15 - (start + timedelta(minutes=x + shift)).minute % 15) % 15  # align to the quarter hour
        while x < hi:
            clock = start + timedelta(minutes=x + shift)
            if 1 <= clock.hour < 5:
                found = x
                break
            x += 15
        if found is None:  # no night window left: spread the remaining blocks evenly
            found = lo + (hi - lo) * (i + 1) / (len(blocks) + 1)
            found = max(found, slots[-1] + 1 if slots else lo)
        slots.append(found)
        shift += b
        x = found + 12 * 60 - b  # next block at least ~12 wall hours later
    return slots


def build_plan(hours, start, team, sleep, every, submit_buffer):
    total = hours * 60
    sleep_m = sleep * 60
    awake = total - sleep_m
    if awake < 120:
        raise ValueError("less than 2 awake hours; lower --sleep or raise --hours")
    end = start + timedelta(minutes=total)

    # Phase lengths in awake minutes: shares of awake time, capped for long events.
    durs = {}
    for name, share, *_ in PHASES:
        key = name[:2]
        d = awake * share
        durs[key] = min(d, CAPS[key]) if key in CAPS else d
    durs["3."] = awake - sum(v for k, v in durs.items() if k != "3.")

    offs, x = {}, 0.0
    for name, *_ in PHASES:
        offs[name[:2]] = (x, x + durs[name[:2]])
        x += durs[name[:2]]

    blocks = split_sleep(sleep_m)
    slots = find_sleep_slots(start, offs["2."][1], offs["5."][0], blocks)

    def wall(xm, is_end=False):
        extra = sum(b for s, b in zip(slots, blocks) if (xm > s if is_end else xm >= s))
        return start + timedelta(minutes=xm + extra)

    sleeps = []
    for s, b in zip(slots, blocks):
        s0 = wall(s, True)  # start of this block: earlier blocks only
        sleeps.append((s0, s0 + timedelta(minutes=b)))
    rows = [(name, wall(offs[name[:2]][0]), wall(offs[name[:2]][1], True), durs[name[:2]], output, skill)
            for name, _, output, skill in PHASES]

    idea_end = rows[0][2]
    setup_end = rows[1][2]
    freeze = rows[3][1]
    demo_start = rows[4][1]
    submit_by = end - timedelta(minutes=submit_buffer)
    video_by = wall(offs["5."][0] + durs["5."] * 0.5)

    checkpoints, c = [], offs["3."][0] + every * 60
    while c < offs["5."][0] - 15:
        checkpoints.append(wall(c))
        c += every * 60

    moments = [
        (idea_end, "Idea locked: one-line pitch, MVP spec and cut list in HACKATHON.md"),
        (setup_end, "**Hello world deployed** on the real host; CI green; everyone can run it"),
        (freeze, "**Feature freeze**: only bug fixes, seed data and polish after this"),
        (demo_start, "Pitch writing starts; first rehearsal on the deployed URL"),
        (video_by, "Backup demo video recorded and uploaded"),
        (submit_by, "**Submission sent** (form, repo link, video, deployed URL)"),
        (end, "Hard deadline"),
    ]
    moments += [(cp, f"Checkpoint {i}: deployed app works? demo steps done/at risk? cut what? anyone blocked?")
                for i, cp in enumerate(checkpoints, 1)]
    moments += [(s, f"Sleep until {fmt(e)} (stagger if someone must watch a long job)") for s, e in sleeps]
    moments.sort(key=lambda m: m[0])

    out = []
    out.append(f"# Hackathon plan: {hours:g} hours, team of {team}\n")
    out.append(f"Start **{fmt(start)}**, end **{fmt(end)}**. Awake time {hm(awake)}"
               + (f", sleep {hm(sleep_m)} in {len(blocks)} block(s)." if sleep_m else ".") + "\n")
    out.append("## Key moments\n")
    out.append("| When | What |\n|---|---|")
    out += [f"| {fmt(t)} | {what} |" for t, what in moments]
    out.append("")
    out.append("## Phases\n")
    out.append("| Phase | Start | End | Working time | Output | Skill |\n|---|---|---|---|---|---|")
    for name, s, e, dur, output, skill in rows:
        out.append(f"| {name} | {fmt(s)} | {fmt(e)} | {hm(dur)} | {output} | {skill} |")
    out.append("")
    out.append("## Roles\n")
    for r in ROLES[min(max(team, 1), 5)]:
        out.append(f"- {r}")
    if team > 5:
        out.append("- Teams above 5: pair people per area; keep a single integrator who owns main and deploys.")
    out.append("")
    out.append("## Rules\n")
    out.append("- Main is always demoable; merge every 1-2 hours; redeploy after each merge.")
    out.append("- Build the demo path as vertical slices before anything else; seed or hardcode the rest.")
    out.append("- Behind at a checkpoint? Move items to the cut list; never skip the rehearsal or the backup video.")
    return "\n".join(out) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--hours", type=float, required=True, help="total event length in hours")
    p.add_argument("--start", required=True, help='start, e.g. "2026-12-05 10:00"')
    p.add_argument("--team", type=int, default=1)
    p.add_argument("--sleep", type=float, default=None, help="total hours of sleep (default: 0 under 20h, 4 under 36h, else 8)")
    p.add_argument("--checkpoint-every", type=float, default=None, help="hours between checkpoints (default 3, or 1 under 12h)")
    p.add_argument("--submit-buffer", type=int, default=30, help="minutes before the end to have submitted")
    p.add_argument("--out", help="write Markdown to this file")
    a = p.parse_args(argv)

    try:
        start = datetime.strptime(a.start, "%Y-%m-%d %H:%M")
    except ValueError:
        p.error('--start must look like "2026-12-05 10:00"')
    if a.hours <= 0:
        p.error("--hours must be positive")
    sleep = a.sleep if a.sleep is not None else (0 if a.hours < 20 else 4 if a.hours < 36 else 8)
    every = a.checkpoint_every or (1 if a.hours < 12 else 3)
    try:
        md = build_plan(a.hours, start, a.team, sleep, every, a.submit_buffer)
    except ValueError as e:
        p.error(str(e))
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(md)
        print(f"Wrote {a.out}")
    else:
        sys.stdout.write(md)


if __name__ == "__main__":
    main()
