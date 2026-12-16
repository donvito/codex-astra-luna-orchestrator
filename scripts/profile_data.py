"""Profile definitions shared by the generator and catalog checker."""

import re
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LUNA = "gpt-6-luna"
EFFORTS = ("max", "xhigh", "high", "medium", "low")
ROLES = ("explorer", "worker", "tester", "researcher", "reviewer")


def effort_order(requested, cap=None):
    """Same-model candidates, strongest first, bounded by request and optional ceiling."""
    start = EFFORTS.index(requested)
    if cap is not None:
        start = max(start, EFFORTS.index(cap))
    return EFFORTS[start:]


@dataclass(frozen=True)
class Profile:
    number: str
    slug: str
    root: str
    effort: str
    luna_effort: str
    reviewer: str
    review_effort: str
    limit: str
    default: str

    @property
    def escalation_effort(self):
        return "max" if self.review_effort == "max" else "high"

    def role_settings(self, role):
        if role not in ROLES:
            raise ValueError(f"Unknown role: {role}")
        if role == "reviewer":
            return self.reviewer, self.review_effort
        return LUNA, self.luna_effort

    def requirements(self):
        return {
            (self.root, self.effort),
            (LUNA, self.luna_effort),
            (self.reviewer, self.review_effort),
            (LUNA, "max"),
            (self.reviewer, self.escalation_effort),
        }


def load_profiles():
    profiles = []
    names = set()
    registry = ROOT / "profiles" / "registry.txt"
    for number, row in enumerate(registry.read_text(encoding="utf-8").splitlines(), 1):
        p = Profile(*row.split("|"))
        if (
            p.number != str(number)
            or p.slug.lower() in names
            or not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9-]*", p.slug)
            or not re.fullmatch(r"[1-9][0-9]*", p.limit)
            or p.default not in {"yes", "no"}
            or any(
                not re.fullmatch(r"gpt-[a-z0-9.-]+", model) or effort not in EFFORTS
                for model, effort in p.requirements()
            )
        ):
            raise ValueError(f"Invalid profile on line {number} of {registry}")
        profiles.append(p)
        names.add(p.slug.lower())
    if sum(p.default == "yes" for p in profiles) != 1:
        raise ValueError("Select exactly one default profile")
    return profiles
