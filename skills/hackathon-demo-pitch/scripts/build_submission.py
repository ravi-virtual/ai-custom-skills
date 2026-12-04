#!/usr/bin/env python3
"""build_submission.py - pitch script, submission text and judge Q&A from one project JSON.

Usage:
  python build_submission.py --template > project.json
  python build_submission.py project.json [--out-dir pitch] [--wpm 140]

Writes PITCH.md (timed script), SUBMISSION.md (Devpost-style sections) and QA.md (likely judge
questions), then prints warnings: script longer than the time limit, missing links, placeholder
text, undisclosed mocks, and a problem statement without a number. Exit code 0 even with
warnings; 1 on invalid input. Standard library only.
"""
import argparse
import json
import os
import re
import sys

TEMPLATE = {
    "name": "ShelfLife",
    "tagline": "Sell it before it spoils.",
    "one_liner": "For small grocers, ShelfLife predicts which items will expire this week so they can discount them in time, unlike end-of-day guesswork.",
    "problem": "Small grocers throw away about 8% of their fresh stock every week, and they notice too late to sell it.",
    "users": "Owners of small grocery and convenience stores",
    "hook": "Last Sunday, Meena threw away 14 kilos of tomatoes from her shop. She saw them going soft on Friday, too late.",
    "what_it_does": "Upload today's sales and stock CSV; ShelfLife ranks items at risk of expiring, explains why, and generates discount labels with the money it saves.",
    "demo_steps": [
        {"do": "Open the dashboard with this week's stock (seeded)", "say": "This is Meena's shop this week: 240 items on the shelf."},
        {"do": "Upload today's sales CSV", "say": "At closing time she uploads today's sales. No new hardware."},
        {"do": "Items at risk appear ranked with a reason for each", "say": "ShelfLife ranks what will spoil first and says why."},
        {"do": "One click creates discount labels and shows money saved", "say": "One click and the labels are ready, with the money she saves."},
    ],
    "wow_moment": "Money saved appears the moment the discount labels are generated.",
    "how_built": "React and Vite frontend, Express API, MongoDB Atlas; risk score from sales velocity and shelf life; Claude drafts the label text.",
    "hard_part": "Estimating expiry risk from noisy daily sales with only a few days of data.",
    "challenges": "Our first model over-flagged slow sellers; we switched to sales velocity relative to remaining shelf life.",
    "accomplishments": "A working end-to-end flow on real-looking data, deployed and usable on a phone.",
    "learned": "Grocers trust a simple reason more than a score.",
    "mocked": ["Point-of-sale integration (we upload a CSV instead)"],
    "next": "Connect to two common point-of-sale systems and pilot with three local shops.",
    "impact": "If a shop saves half of its 8% waste, that is about Rs 12,000 a month for a typical small grocer.",
    "built_with": ["react", "vite", "express", "mongodb", "anthropic"],
    "team": [{"name": "Name One", "role": "frontend"}, {"name": "Name Two", "role": "backend and data"}],
    "links": {"repo": "https://github.com/you/shelflife", "demo": "https://shelflife.vercel.app", "video": ""},
    "pitch_seconds": 180,
    "criteria": ["impact", "technical", "design", "originality"],
}

PLACEHOLDER = re.compile(r"\[[^\]]{1,40}\]|\bTODO\b|\bTBD\b|lorem ipsum|Name One|Name Two|you/", re.I)
SECTIONS = [  # share of pitch time
    ("Hook and problem", 0.14),
    ("Solution", 0.08),
    ("Live demo", 0.50),
    ("How it works", 0.14),
    ("Impact and next", 0.11),
    ("Close", 0.03),
]


def step_parts(step):
    """A demo step is either a string (what to do) or {"do": ..., "say": ...}."""
    if isinstance(step, dict):
        return str(step.get("do", "")), str(step.get("say", ""))
    return str(step), ""


def strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from strings(v)


def lower_first(text):
    return text[0].lower() + text[1:] if len(text) > 1 and text[1].islower() else text


def words(text):
    return len(re.findall(r"\b\w[\w'-]*\b", text or ""))


def mmss(sec):
    sec = int(round(sec))
    return f"{sec // 60}:{sec % 60:02d}"


def pitch_md(d, wpm):
    total = int(d.get("pitch_seconds") or 180)
    speech = {
        "Hook and problem": f"{d.get('hook', '')} {d.get('problem', '')}".strip(),
        "Solution": f"That's why we built {d['name']}. {d.get('one_liner', '')}",
        "Live demo": " ".join(step_parts(st)[1] for st in d.get("demo_steps", []))
                     + (f" {d['wow_moment']}" if d.get("wow_moment") else ""),
        "How it works": (d.get("how_built", "") + (f" The hard part was {lower_first(d['hard_part'])}" if d.get("hard_part") else "")).strip(),
        "Impact and next": f"{d.get('impact', '')} Next: {d.get('next', '')}".strip(),
        "Close": f"{d['name']}. {d.get('tagline', '')}".strip(),
    }
    out = [f"# Pitch script: {d['name']} ({mmss(total)})\n",
           f"Speaking rate {wpm} words/min. Target about 90% of the limit so there is spare time.\n"]
    t, total_words, over = 0.0, 0, []
    for name, share in SECTIONS:
        dur = total * share
        budget = int(dur / 60 * wpm)
        text = speech[name]
        n = words(text)
        total_words += n
        if name == "Live demo":
            # Demo time is mostly clicks and pauses: narration should use at most ~60% of it.
            budget = int(budget * 0.6)
        flag = " **(too long: cut)**" if n > budget else ""
        if n > budget:
            over.append(name)
        out.append(f"## {mmss(t)}-{mmss(t + dur)}  {name}  ({n}/{budget} words){flag}\n")
        if name == "Live demo":
            for i, st in enumerate(d.get("demo_steps", []), 1):
                do, say = step_parts(st)
                out.append(f"{i}. **Do:** {do}  \n   **Say:** {say or '(one sentence: what the user gains from this step)'}")
            if d.get("wow_moment"):
                out.append(f"\n**Wow moment (pause here):** {d['wow_moment']}")
            out.append("\n*If the demo fails: \"Here's what you would see\" - switch to the backup video at this step.*\n")
        else:
            out.append(text + "\n")
        t += dur
    if d.get("mocked"):
        out.append("## Honesty line (say it once, in How it works)\n")
        out.append("Mocked or simulated for the demo: " + "; ".join(d["mocked"]) + ".\n")
    return "\n".join(out) + "\n", over, total_words


def submission_md(d):
    links = d.get("links", {})
    team = d.get("team", [])
    out = [f"# {d['name']}" + (f" - {d['tagline']}" if d.get("tagline") else ""), ""]
    out += ["## Inspiration", d.get("hook", "") + " " + d.get("problem", ""), ""]
    out += ["## What it does", d.get("what_it_does", ""), ""]
    if d.get("demo_steps"):
        out += ["**Try it:**"] + [f"{i}. {step_parts(st)[0]}" for i, st in enumerate(d["demo_steps"], 1)] + [""]
    out += ["## How we built it", d.get("how_built", ""), ""]
    out += ["## Challenges we ran into", d.get("challenges", "") or d.get("hard_part", ""), ""]
    out += ["## Accomplishments that we're proud of", d.get("accomplishments", ""), ""]
    out += ["## What we learned", d.get("learned", ""), ""]
    out += ["## What's next for " + d["name"], d.get("next", ""), ""]
    if d.get("mocked"):
        out += ["## Current limitations", "Mocked or simulated in this version: " + "; ".join(d["mocked"]) + ".", ""]
    out += ["## Built with", ", ".join(d.get("built_with", [])), ""]
    out += ["## Links"] + [f"- {k.capitalize()}: {v}" for k, v in links.items() if v] + [""]
    if team:
        out += ["## Team"] + [f"- {m.get('name', '')} - {m.get('role', '')}" for m in team] + [""]
    return "\n".join(out)


def qa_md(d):
    qs = [
        ("Who exactly is the user, and have you talked to any?", d.get("users", "")),
        ("How is this different from existing solutions?", d.get("one_liner", "")),
        ("What was the hardest technical part?", d.get("hard_part", "")),
        ("What is real and what is mocked?", "; ".join(d.get("mocked", [])) or "Everything shown is working end to end."),
        ("How would you measure impact?", d.get("impact", "")),
        ("How does it scale / what breaks first at 100x users?", ""),
        ("What about privacy, security or misuse?", ""),
        ("How would this make money or be sustained?", ""),
        ("What would you build next with one more week?", d.get("next", "")),
    ]
    if any("anthropic" in str(x).lower() or "ai" == str(x).lower() for x in d.get("built_with", [])):
        qs.append(("How do you handle wrong AI output?", ""))
    out = [f"# Judge Q&A prep: {d['name']}\n", "Answer in two sentences: a direct answer, then one piece of evidence.\n"]
    for q, a in qs:
        out.append(f"**Q: {q}**  \nA: {a or '(prepare an answer)'}\n")
    return "\n".join(out)


def warnings_for(d, over, total_words, wpm):
    w = []
    total = int(d.get("pitch_seconds") or 180)
    limit = total / 60 * wpm * 0.9
    if total_words > limit:
        w.append(f"script has {total_words} words; about {int(limit)} fit in {mmss(total)} with spare time")
    for name in over:
        w.append(f"section '{name}' is over its word budget")
    links = d.get("links", {})
    for k in ("repo", "demo", "video"):
        if not links.get(k):
            w.append(f"missing link: {k}")
    if not re.search(r"\d", d.get("problem", "")):
        w.append("problem statement has no number: add a concrete figure")
    if any(not step_parts(st)[1] for st in d.get("demo_steps", [])):
        w.append("some demo steps have no 'say' line: write what the presenter says at each step")
    if not d.get("wow_moment"):
        w.append("no wow moment named for the demo")
    n_steps = len(d.get("demo_steps", []))
    if not 3 <= n_steps <= 5:
        w.append(f"demo has {n_steps} steps; aim for 3 to 5")
    found = sorted({m for text in strings(d) for m in PLACEHOLDER.findall(text)})
    if found:
        w.append("placeholder text left: " + ", ".join(found[:8]))
    return w


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("file", nargs="?")
    p.add_argument("--template", action="store_true")
    p.add_argument("--out-dir", default="pitch")
    p.add_argument("--wpm", type=int, default=140)
    a = p.parse_args(argv)
    if a.template:
        print(json.dumps(TEMPLATE, indent=2, ensure_ascii=False))
        return
    if not a.file:
        p.error("give a project JSON file, or --template")
    try:
        with open(a.file, encoding="utf-8") as f:
            d = json.load(f)
        if not d.get("name"):
            raise ValueError("'name' is required")
    except (OSError, json.JSONDecodeError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(1)

    pitch, over, total_words = pitch_md(d, a.wpm)
    os.makedirs(a.out_dir, exist_ok=True)
    for fname, content in (("PITCH.md", pitch), ("SUBMISSION.md", submission_md(d)), ("QA.md", qa_md(d))):
        with open(os.path.join(a.out_dir, fname), "w", encoding="utf-8") as f:
            f.write(content)
    print(f"Wrote {a.out_dir}/PITCH.md, SUBMISSION.md, QA.md ({total_words} spoken words)")
    for w in warnings_for(d, over, total_words, a.wpm):
        print(f"warning: {w}")


if __name__ == "__main__":
    main()
