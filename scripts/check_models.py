#!/usr/bin/env python3
"""Compare profile requirements to the local Codex catalog without starting a model run."""

import argparse
import json
import subprocess
import sys

from profile_data import load_profiles


def check(profile, catalog):
    models = {m["slug"]: m for m in catalog["models"]}
    warnings = set()
    for slug, effort in sorted(profile.requirements()):
        model = models.get(slug)
        if not model:
            warnings.add(f"{slug} missing from the catalog")
        elif model.get("visibility") == "hide":
            warnings.add(f"{slug} hidden in the catalog")
        elif effort not in {item["effort"] for item in model.get("supported_reasoning_levels", [])}:
            warnings.add(f"{slug} does not list {effort} reasoning")
    return sorted(warnings)


def main():
    profiles = load_profiles()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=[p.slug for p in profiles],
                        default=next(p.slug for p in profiles if p.default == "yes"))
    args = parser.parse_args()
    profile = next(p for p in profiles if p.slug == args.profile)
    return check_catalog(profile)


def check_catalog(profile):
    try:
        result = subprocess.run(
            ["codex", "debug", "models"], timeout=12, check=True,
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        warnings = check(profile, json.loads(result.stdout))
    except (OSError, subprocess.SubprocessError, KeyError, TypeError, ValueError) as error:
        print(f"Warning: cannot verify the Codex catalog ({type(error).__name__}). "
              "Check 'codex debug models' in your target environment.", file=sys.stderr)
        return 2
    if warnings:
        for warning in warnings:
            print(f"Warning: {warning}.", file=sys.stderr)
        print("Check your model picker or choose another profile.", file=sys.stderr)
        return 1
    print(f"Codex catalog lists the required models and reasoning levels for {profile.slug}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
