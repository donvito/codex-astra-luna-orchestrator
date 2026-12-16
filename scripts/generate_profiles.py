#!/usr/bin/env python3
"""Render ready-to-copy profiles and the README table from shared templates."""

import argparse
import sys

from profile_data import EFFORTS, LUNA, ROOT, effort_order, load_profiles

TEMPLATES = ROOT / "templates"
START = "<!-- profiles:start -->"
END = "<!-- profiles:end -->"


def render_profile(p):
    base = ROOT / "profiles" / p.slug
    for source, target in [
        ("config.toml", "codex/config.toml"),
        ("SKILL.md", "agents/skills/astra-orchestrator/SKILL.md"),
    ]:
        template = (TEMPLATES / source).read_text(encoding="utf-8")
        yield base / target, template.format(
            p=p, luna=LUNA, efforts=" > ".join(EFFORTS),
            execution_order=" > ".join(effort_order(p.luna_effort)),
            review_order=" > ".join(effort_order(p.review_effort)),
            diagnosis_order=" > ".join(effort_order(p.escalation_effort)),
        )
    for role in sorted((TEMPLATES / "agents").glob("*.toml")):
        model, effort = p.role_settings(role.stem)
        yield base / "codex/agents" / role.name, role.read_text(encoding="utf-8").format(
            model=model, effort=effort
        )


def render_readme(profiles):
    path = ROOT / "README.md"
    before, table = path.read_text(encoding="utf-8").split(START)
    _, after = table.split(END)
    rows = [
        "| Choice | Profile | Root | Luna 6 execution | Reviewer | Max subagents |",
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
            path.write_text(content, encoding="utf-8")
    if stale:
        print("Run python3 scripts/generate_profiles.py to refresh:", *stale, sep="\n", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
