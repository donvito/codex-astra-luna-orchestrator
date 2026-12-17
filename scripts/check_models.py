#!/usr/bin/env python3
"""Check profile defaults or preview a single role against the CLI catalog. Never spawns agents."""

import argparse
import json
import subprocess
import sys

from profile_data import EFFORTS, ROLES, effort_order, load_profiles


def available_levels(catalog, slug):
    for model in catalog["models"]:
        if model["slug"] == slug:
            if model.get("visibility") == "hide":
                return set(), f"{slug} hidden in the catalog"
            return {item["effort"] for item in model["supported_reasoning_levels"]}, None
    return set(), f"{slug} missing from the catalog"


def check(profile, catalog):
    warnings = set()
    for slug, effort in sorted(profile.requirements()):
        levels, problem = available_levels(catalog, slug)
        if problem:
            warnings.add(problem)
        elif effort not in levels:
            warnings.add(f"{slug} does not list {effort} reasoning")
    return sorted(warnings)


def preview_role(profile, catalog, role, cap=None):
    """Preview a request for one role. The caller supplies the applicable cap, if any."""
    model, requested = profile.role_settings(role)
    levels, problem = available_levels(catalog, model)
    selected = next((level for level in effort_order(requested, cap) if level in levels), None)
    if selected is None and not problem:
        problem = f"No listed {model} effort satisfies the request and cap"
    return {
        "profile": profile.slug, "role": role, "model": model,
        "preferred_effort": requested, "cap": cap, "reasoning_effort": selected,
        "route": "unavailable" if problem else "named" if selected == requested else "generic",
        "problem": problem,
    }


def main():
    profiles = load_profiles()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=[p.slug for p in profiles],
                        default=next(p.slug for p in profiles if p.default == "yes"))
    parser.add_argument("--role", choices=ROLES, help="preview a role request as JSON instead of checking all settings")
    parser.add_argument("--cap", choices=EFFORTS, help="verified effort ceiling for this role only")
    args = parser.parse_args()
    if args.cap and not args.role:
        parser.error("--cap requires --role")
    profile = next(p for p in profiles if p.slug == args.profile)
    return check_catalog(profile, args.role, args.cap)


def check_catalog(profile, role=None, cap=None):
    try:
        result = subprocess.run(
            ["codex", "debug", "models"], timeout=12, check=True,
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        catalog = json.loads(result.stdout)
        if role:
            plan = preview_role(profile, catalog, role, cap)
            print(json.dumps(plan, indent=2))
            return 1 if plan["problem"] else 0
        warnings = check(profile, catalog)
    except (OSError, subprocess.SubprocessError, KeyError, TypeError, ValueError) as error:
        print(f"Warning: cannot verify the Codex catalog ({type(error).__name__}). "
              "Check 'codex debug models' in your target environment.", file=sys.stderr)
        return 2
    if warnings:
        for warning in warnings:
            print(f"Warning: {warning}.", file=sys.stderr)
        print("Check your model picker or preview the affected role with --role.", file=sys.stderr)
        return 1
    print(f"Codex catalog lists the required models and reasoning levels for {profile.slug}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
