#!/usr/bin/env python3
"""Render ready-to-copy profiles and the README table from shared templates."""

import argparse
import sys

from orchestration import COMPONENTS, render_components
from profile_data import ROOT, load_profiles

START = "<!-- profiles:start -->"
END = "<!-- profiles:end -->"


def render_profile(p):
    base = ROOT / "profiles" / p.slug
    for name, text in render_components(p).items():
        yield base / COMPONENTS[name], text


def render_readme(profiles):
    path = ROOT / "README.md"
    before, table = path.read_text(encoding="utf-8").split(START)
    _, after = table.split(END)
    rows = [
        "| Choice | Profile | Root | Luna 6 execution | Reviewer | Default cap |",
        "|---:|---|---|---|---|---:|",
    ]
    for p in profiles:
        label = " **(default)**" if p.default == "yes" else ""
        rows.append(f"| {p.number} | `{p.slug}`{label} | {p.root} {p.effort} | {p.luna_effort} "
                    f"| {p.reviewer} {p.review_effort} | {p.limit} |")
    return path, before + START + "\n" + "\n".join(rows) + "\n" + END + after


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Report stale outputs without writing.")
    args = parser.parse_args()
    profiles = load_profiles()
    outputs = [item for profile in profiles for item in render_profile(profile)]
    outputs.append(render_readme(profiles))
    stale = []
    for path, content in outputs:
        if path.is_file() and path.read_text(encoding="utf-8") == content:
            continue
        if args.check:
            stale.append(path.relative_to(ROOT))
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8", newline="\n")
    if stale:
        print("Run python3 scripts/generate_profiles.py to refresh:", *stale, sep="\n", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
