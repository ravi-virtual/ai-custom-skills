#!/usr/bin/env python3
"""score_ideas.py - rank hackathon ideas against weighted judging criteria and flag risks.

Usage:
  python score_ideas.py --template > ideas.json     # print the input format
  python score_ideas.py ideas.json [--out RANKING.md]

Input JSON:
  {
    "criteria": {"impact": 3, "feasibility": 3, "demo_wow": 2, "originality": 2, "fit": 1},
    "ideas": [
      {"name": "...", "pitch": "For ... so that ...",
       "scores": {"impact": 4, "feasibility": 3, ...},       # 1-5 each, every criterion
       "must_features": 4,                                    # optional
       "unknown_tech": ["new vector DB"],                     # optional, on the critical path
       "needs_data": "public dataset X (have it)" ,           # optional; say "missing" if not available
       "demo_moment": "map lights up with live results"}      # optional; the wow moment
    ]
  }
Score = sum(weight * score) / (5 * sum(weights)) * 100. Standard library only.
"""
import argparse
import json
import sys

TEMPLATE = {
    "criteria": {"impact": 3, "feasibility": 3, "demo_wow": 2, "originality": 2, "fit": 1},
    "ideas": [
        {
            "name": "ShelfLife",
            "pitch": "For small grocers, ShelfLife predicts which items will expire this week so that they discount them in time, unlike end-of-day guesswork.",
            "scores": {"impact": 4, "feasibility": 4, "demo_wow": 3, "originality": 3, "fit": 4},
            "must_features": 4,
            "unknown_tech": [],
            "needs_data": "synthetic sales data (we generate it)",
            "demo_moment": "upload a CSV and see a discount list with money saved",
        },
        {
            "name": "VoiceForms",
            "pitch": "For field workers, VoiceForms fills inspection forms from a spoken report so that they finish reports on site, unlike typing them up at night.",
            "scores": {"impact": 4, "feasibility": 2, "demo_wow": 5, "originality": 3, "fit": 3},
            "must_features": 6,
            "unknown_tech": ["speech-to-text streaming"],
            "needs_data": "missing",
            "demo_moment": "speak for 20 seconds, the form fills itself",
        },
    ],
}


def flags_for(idea, criteria):
    s = idea["scores"]
    out = []
    if "feasibility" in s and s["feasibility"] <= 2:
        out.append("low feasibility for the time box: spike the risky part first or pick another idea")
    mf = idea.get("must_features")
    if isinstance(mf, (int, float)) and mf > 5:
        out.append(f"{mf} Must features: cut to 5 or fewer")
    if idea.get("unknown_tech"):
        out.append("unknown tech on the critical path: " + ", ".join(idea["unknown_tech"]))
    if str(idea.get("needs_data", "")).strip().lower() in ("missing", "unknown", "none yet"):
        out.append("data not available yet: find, generate or seed it in the first hour")
    if not idea.get("demo_moment"):
        out.append("no demo moment named: what will make judges lean in?")
    for c in ("demo_wow", "impact"):
        if c in criteria and s.get(c, 5) <= 2:
            out.append(f"weak {c.replace('_', ' ')}")
    return out


def score(ideas, criteria):
    total_w = sum(criteria.values())
    if total_w <= 0:
        raise ValueError("criteria weights must sum to more than 0")
    rows = []
    for idea in ideas:
        s = idea.get("scores", {})
        missing = [c for c in criteria if c not in s]
        if missing:
            raise ValueError(f"idea '{idea.get('name')}' has no score for: {', '.join(missing)}")
        bad = [c for c in criteria if not (isinstance(s[c], (int, float)) and 1 <= s[c] <= 5)]
        if bad:
            raise ValueError(f"idea '{idea.get('name')}': scores must be 1-5 ({', '.join(bad)})")
        pts = sum(criteria[c] * s[c] for c in criteria) / (5 * total_w) * 100
        rows.append((round(pts, 1), idea, flags_for(idea, criteria)))
    rows.sort(key=lambda r: (-r[0], len(r[2])))
    return rows


def render(rows, criteria):
    crit = list(criteria)
    out = ["# Idea ranking\n",
           "Weights: " + ", ".join(f"{c} x{w}" for c, w in criteria.items()) + "\n",
           "| Rank | Idea | Score /100 | " + " | ".join(crit) + " | Flags |",
           "|---|---|---|" + "---|" * len(crit) + "---|"]
    for i, (pts, idea, fl) in enumerate(rows, 1):
        cells = " | ".join(str(idea["scores"][c]) for c in crit)
        out.append(f"| {i} | {idea.get('name', '?')} | {pts} | {cells} | {len(fl)} |")
    out.append("")
    for i, (pts, idea, fl) in enumerate(rows, 1):
        out.append(f"## {i}. {idea.get('name', '?')} ({pts})\n")
        if idea.get("pitch"):
            out.append(f"> {idea['pitch']}\n")
        if idea.get("demo_moment"):
            out.append(f"- Demo moment: {idea['demo_moment']}")
        out += [f"- Flag: {f}" for f in fl] or ["- No flags."]
        out.append("")
    top = rows[0]
    hard = [f for f in top[2] if f.startswith(("low feasibility", "data not available"))]
    out.append("## Recommendation\n")
    if hard and len(rows) > 1:
        out.append(f"**{top[1].get('name')}** scores highest but has blocking risks ({'; '.join(hard)}). "
                   f"Spike them in 30 minutes, or go with **{rows[1][1].get('name')}**.")
    else:
        out.append(f"Go with **{top[1].get('name')}**. Next: write the MVP spec (assets/mvp-spec.md).")
    return "\n".join(out) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("file", nargs="?", help="ideas JSON")
    p.add_argument("--template", action="store_true", help="print an example input file")
    p.add_argument("--out", help="write Markdown to this file")
    a = p.parse_args(argv)
    if a.template:
        print(json.dumps(TEMPLATE, indent=2))
        return
    if not a.file:
        p.error("give an ideas JSON file, or --template")
    try:
        with open(a.file, encoding="utf-8") as f:
            data = json.load(f)
        criteria = data.get("criteria") or TEMPLATE["criteria"]
        ideas = data.get("ideas") or []
        if not ideas:
            raise ValueError("no ideas in the file")
        md = render(score(ideas, criteria), criteria)
    except (OSError, json.JSONDecodeError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(1)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(md)
        print(f"Wrote {a.out}")
    else:
        sys.stdout.write(md)


if __name__ == "__main__":
    main()
