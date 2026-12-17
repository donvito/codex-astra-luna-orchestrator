"""Compose a single installation and the ready-to-copy profile defaults."""

from dataclasses import dataclass, replace

from profile_data import EFFORTS, LUNA, ROLES, ROOT, effort_order

TEMPLATES = ROOT / "templates"
SKILL_DIR = "agents/skills/astra-orchestrator"
COMPONENTS = {
    "config": "codex/config.toml",
    "skill": f"{SKILL_DIR}/SKILL.md",
    **{role: f"codex/agents/{role}.toml" for role in ROLES},
}


@dataclass(frozen=True)
class Scale:
    name: str
    limit: int
    mapping: int
    diagnosis: int
    validation: int
    review: int

    @property
    def writers(self):
        return min(self.limit, 4)


SCALES = {
    "s1": Scale("Standard", 4, 4, 4, 4, 2),
    "s2": Scale("Expanded", 8, 6, 6, 6, 3),
    "s3": Scale("Massive", 12, 8, 8, 8, 4),
}
WORKFLOWS = {
    "fast": "Fast",
    "adaptive": "Adaptive",
    "deep-investigation": "Deep Investigation",
    "build-optimized": "Build Optimized",
}


def resolve_scale(profile, key, local_limit=None):
    if key == "profile":
        # Preserve v2's 2/4/6 caps, including when switching model profiles.
        limit = int(profile.limit)
        scale = Scale("Profile default", limit, min(4, limit), limit, limit, min(2, limit))
    elif key in SCALES:
        scale = SCALES[key]
    else:
        raise ValueError(f"Unknown scale {key!r}")
    if local_limit is None:
        return scale
    return Scale(
        f"{scale.name}, local cap",
        local_limit,
        min(scale.mapping, local_limit),
        min(scale.diagnosis, local_limit),
        min(scale.validation, local_limit),
        min(scale.review, local_limit),
    )


def workflow_text(key):
    if key not in WORKFLOWS:
        raise ValueError(f"Unknown workflow {key!r}")
    parts = ["deep-investigation", key] if key == "build-optimized" else [key]
    return "\n\n".join((ROOT / f"workflows/{part}.md").read_text(encoding="utf-8").strip() for part in parts)


def render_components(profile, scale="profile", workflow="adaptive", *, local_limit=None):
    limits = resolve_scale(profile, scale, local_limit)
    p = replace(profile, limit=str(limits.limit))
    common = {"p": p, "luna": LUNA}
    result = {
        "config": (TEMPLATES / "config.toml").read_text(encoding="utf-8").format(**common),
        "skill": (TEMPLATES / "SKILL.md")
        .read_text(encoding="utf-8")
        .format(
            **common,
            scale=scale,
            limits=limits,
            workflow=workflow,
            policy=workflow_text(workflow),
            workflow_name=WORKFLOWS[workflow],
            efforts=" > ".join(EFFORTS),
            execution_order=" > ".join(effort_order(p.luna_effort)),
            review_order=" > ".join(effort_order(p.review_effort)),
            diagnosis_order=" > ".join(effort_order(p.escalation_effort)),
        ),
    }
    for role in ROLES:
        model, effort = p.role_settings(role)
        template = (TEMPLATES / "agents" / f"{role}.toml").read_text(encoding="utf-8")
        result[role] = template.format(model=model, effort=effort)
    return result
