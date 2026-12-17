#!/usr/bin/env python3
"""Aggregate Codex token usage for an orchestrated session.

Codex writes one rollout JSONL file per thread under ~/.codex/sessions.
Subagent threads carry the root thread id in `session_id`, so grouping the
files by that value gives token usage for an orchestrated task, split by
thread, role, and model.

Usage:
  scripts/token_usage.py --list [--date YYYY-MM-DD]
  scripts/token_usage.py --root <root-thread-id-or-prefix> [--format md|json]
  scripts/token_usage.py --latest
  scripts/token_usage.py --compare benchmark.json [--format md|json]

Standard library only. Read-only: it never modifies the session files.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

USAGE_KEYS = (
    "input_tokens",
    "cached_input_tokens",
    "output_tokens",
    "reasoning_output_tokens",
    "total_tokens",
)


def empty_usage() -> dict[str, int]:
    return {k: 0 for k in USAGE_KEYS}


def add_usage(target: dict[str, int], usage: dict) -> None:
    for k in USAGE_KEYS:
        target[k] += int(usage.get(k) or 0)


def parse_ts(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def iter_rollouts(sessions_dir: Path, date: str | None):
    if date:
        y, m, d = date.split("-")
        base = sessions_dir / y / m / d
        if not base.is_dir():
            return
        yield from sorted(base.glob("rollout-*.jsonl"))
        return
    yield from sorted(sessions_dir.rglob("rollout-*.jsonl"))


def read_meta(path: Path) -> dict | None:
    try:
        with path.open("r", encoding="utf-8") as fh:
            first = fh.readline()
    except OSError:
        return None
    try:
        obj = json.loads(first)
    except json.JSONDecodeError:
        return None
    if obj.get("type") != "session_meta":
        return None
    return obj.get("payload") or {}


def thread_role(meta: dict) -> tuple[str, str]:
    """Return (role, nickname) for a thread."""
    source = meta.get("source")
    if isinstance(source, dict):
        sub = source.get("subagent") or {}
        if isinstance(sub, str):
            return sub, ""
        spawn = sub.get("thread_spawn")
        if isinstance(spawn, dict):
            return spawn.get("agent_role") or "subagent", spawn.get("agent_nickname") or ""
        other = sub.get("other")
        if other:
            return str(other), ""
    if meta.get("id") == meta.get("session_id"):
        return "root", ""
    return meta.get("thread_source") or "unknown", ""


def analyze_thread(path: Path, meta: dict) -> dict:
    role, nickname = thread_role(meta)
    per_model: dict[str, dict[str, int]] = defaultdict(empty_usage)
    responses: dict[str, int] = defaultdict(int)
    model = None
    effort = None
    context_transitions: list[dict] = []
    first_ts = parse_ts(meta.get("timestamp"))
    last_ts = first_ts
    last_total = None
    rate_first = None
    rate_last = None
    saw_activity_timestamp = False

    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            ts = parse_ts(obj.get("timestamp"))
            if ts and obj.get("type") != "session_meta":
                saw_activity_timestamp = True
            if ts and (last_ts is None or ts > last_ts):
                last_ts = ts
            kind = obj.get("type")
            payload = obj.get("payload") or {}
            if kind == "turn_context":
                # An incomplete record cannot confirm a previously observed pair.
                model = payload.get("model") or None
                effort = payload.get("effort") or None
                pair = (model, effort)
                previous = context_transitions[-1] if context_transitions else None
                if previous is None or (previous["model"], previous["effort"]) != pair:
                    context_transitions.append({
                        "timestamp": ts.isoformat() if ts else None,
                        "model": model,
                        "effort": effort,
                    })
            elif kind == "token_usage_record" or (
                kind == "event_msg" and payload.get("type") == "token_usage_record"
            ):
                # One record per model response; `usage` is the per-response delta.
                usage = payload.get("usage")
                if not isinstance(usage, dict) or not any(key in usage for key in USAGE_KEYS):
                    continue
                key = model or "unknown"
                add_usage(per_model[key], usage)
                responses[key] += 1
            elif kind == "event_msg":
                sub = payload.get("type")
                if sub == "token_count":
                    info = payload.get("info") or {}
                    if info.get("total_token_usage"):
                        last_total = info["total_token_usage"]
                    limits = payload.get("rate_limits")
                    if limits:
                        if rate_first is None:
                            rate_first = limits
                        rate_last = limits

    # Older Codex builds may not emit token_usage_record; fall back to the
    # cumulative counter attributed to the last active model.
    if not per_model and last_total:
        add_usage(per_model[model or "unknown"], last_total)

    return {
        "id": meta.get("id"),
        "parent_thread_id": meta.get("parent_thread_id"),
        "role": role,
        "nickname": nickname,
        "model": model,
        "effort": effort,
        "context_transitions": context_transitions,
        "cwd": meta.get("cwd"),
        "cli_version": meta.get("cli_version"),
        "started": first_ts,
        # A session_meta timestamp alone is not evidence that the rollout
        # contains an end time. Keep missing duration data distinguishable
        # from a measured zero-second run in comparison reports.
        "ended": last_ts if saw_activity_timestamp else None,
        "per_model": dict(per_model),
        "responses": dict(responses),
        "cumulative_total": last_total,
        "rate_first": rate_first,
        "rate_last": rate_last,
        "path": str(path),
    }


def collect_sessions(sessions_dir: Path, date: str | None) -> dict[str, list[tuple[Path, dict]]]:
    sessions: dict[str, list[tuple[Path, dict]]] = defaultdict(list)
    for path in iter_rollouts(sessions_dir, date):
        meta = read_meta(path)
        if not meta:
            continue
        root = meta.get("session_id") or meta.get("id")
        if isinstance(root, str) and root:
            sessions[root].append((path, meta))
    return sessions


def is_guardian(role: str) -> bool:
    return role in {"guardian", "guardian_review"}


def fmt_int(n: int) -> str:
    return f"{n:,}"


def fmt_pct(limits: dict | None, key: str) -> str:
    if not limits or not limits.get(key):
        return "-"
    return f"{limits[key].get('used_percent', '-')}%"


def fmt_duration(start: datetime | None, end: datetime | None) -> str:
    if not start or not end:
        return "-"
    seconds = int((end - start).total_seconds())
    return f"{seconds // 60}m{seconds % 60:02d}s"


def fmt_elapsed_seconds(seconds: int | float | None) -> str:
    if seconds is None:
        return "-"
    seconds = max(0, int(round(seconds)))
    hours, remainder = divmod(seconds, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours:
        return f"{hours}h{minutes:02d}m{secs:02d}s"
    return f"{minutes}m{secs:02d}s"


def fmt_number(value: int | float | None) -> str:
    if value is None:
        return "-"
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    if isinstance(value, int):
        return f"{value:,}"
    return f"{value:,.1f}".rstrip("0").rstrip(".")


OUTCOME_FIELDS = {
    "completed": "completion",
    "tests_passed": "test_pass",
    "escalated": "escalation",
    "first_pass_compilation_success": "first_pass_compilation_success",
}
BUILD_NUMERIC_FIELDS = (
    "interrupted_build_minutes",
    "fixes_per_completed_validation_cycle",
    "validation_cycles_per_resolved_defect",
)
SCALES = {"profile", "s1", "s2", "s3"}
WORKFLOWS = {"fast", "adaptive", "deep-investigation", "build-optimized"}

TOKEN_COMPARISON_FIELDS = (
    "uncached_input_tokens",
    "cached_input_tokens",
    "output_tokens",
    "reasoning_output_tokens",
)


def read_comparison_manifest(path: Path) -> list[dict]:
    """Load and validate a JSON manifest of session IDs and user outcomes."""
    try:
        with path.open("r", encoding="utf-8") as fh:
            document = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read comparison manifest {path}: {exc}") from exc

    if not isinstance(document, dict) or not isinstance(document.get("runs"), list):
        raise ValueError("manifest must be a JSON object with a 'runs' array")
    if not document["runs"]:
        raise ValueError("manifest 'runs' must contain at least one run")

    runs = []
    for index, raw in enumerate(document["runs"], start=1):
        prefix = f"manifest run {index}"
        if not isinstance(raw, dict):
            raise ValueError(f"{prefix} must be an object")
        for field in ("profile", "session_id"):
            if not isinstance(raw.get(field), str) or not raw[field].strip():
                raise ValueError(f"{prefix} needs a non-empty '{field}' string")
        task = raw.get("task")
        if task is not None and not isinstance(task, str):
            raise ValueError(f"{prefix} field 'task' must be a string or null")
        run = {
            "profile": raw["profile"].strip(),
            "scale": raw.get("scale", "profile"),
            "workflow": raw.get("workflow", "unspecified"),
            "session_id": raw["session_id"].strip(),
            "task": task,
        }
        if not isinstance(run["scale"], str) or run["scale"] not in SCALES:
            raise ValueError(f"{prefix} field 'scale' must be one of: {', '.join(sorted(SCALES))}")
        if not isinstance(run["workflow"], str) or (run["workflow"] != "unspecified" and run["workflow"] not in WORKFLOWS):
            raise ValueError(f"{prefix} field 'workflow' must be one of: {', '.join(sorted(WORKFLOWS))}")
        for field in OUTCOME_FIELDS:
            value = raw.get(field)
            if value is not None and not isinstance(value, bool):
                raise ValueError(f"{prefix} field '{field}' must be true, false, or null")
            # Missing and null outcomes are both explicitly unknown.
            run[field] = value
        for field in BUILD_NUMERIC_FIELDS:
            value = raw.get(field)
            if value is not None and (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or (isinstance(value, float) and not math.isfinite(value))
                or value < 0
            ):
                raise ValueError(f"{prefix} field '{field}' must be a non-negative number or null")
            run[field] = value
        runs.append(run)
    return runs


def resolve_session_id(session_id: str, sessions: dict[str, list[tuple[Path, dict]]]) -> str:
    matches = [root_id for root_id in sessions if root_id.startswith(session_id)]
    if len(matches) != 1:
        reason = "not found" if not matches else "ambiguous"
        raise ValueError(f"session_id '{session_id}' is {reason} in the scanned rollouts")
    return matches[0]


def analyze_session_comparison(
    root_id: str,
    threads: list[dict],
    manifest_run: dict,
    include_guardian: bool,
) -> dict:
    counted = [t for t in threads if include_guardian or not is_guardian(t["role"])]
    task_threads = [t for t in threads if not is_guardian(t["role"])]
    usage = empty_usage()
    missing_usage_threads = []
    for thread in counted:
        if not thread["per_model"]:
            missing_usage_threads.append({"id": thread["id"], "role": thread["role"]})
        for model_usage in thread["per_model"].values():
            add_usage(usage, model_usage)
    if len(missing_usage_threads) == len(counted):
        usage_status = "missing"
    elif missing_usage_threads:
        usage_status = "partial"
    else:
        usage_status = "complete"

    starts = [t["started"] for t in task_threads]
    ends = [t["ended"] for t in task_threads]
    if starts and all(starts) and all(ends):
        wall_time_seconds = max(ends).timestamp() - min(starts).timestamp()
        wall_time_seconds = max(0, round(wall_time_seconds, 3))
    else:
        wall_time_seconds = None

    return {
        "profile": manifest_run["profile"],
        "scale": manifest_run.get("scale", "profile"),
        "workflow": manifest_run.get("workflow", "unspecified"),
        "task": manifest_run["task"],
        "session_id": root_id,
        "uncached_input_tokens": usage["input_tokens"] - usage["cached_input_tokens"],
        "cached_input_tokens": usage["cached_input_tokens"],
        "output_tokens": usage["output_tokens"],
        "reasoning_output_tokens": usage["reasoning_output_tokens"],
        "usage_status": usage_status,
        "usage_missing_threads": missing_usage_threads,
        "wall_time_seconds": wall_time_seconds,
        # Auto-review threads are Codex overhead, not profile-spawned agents.
        "agent_count": sum(1 for t in task_threads if t["id"] != root_id),
        **{field: manifest_run.get(field) for field in OUTCOME_FIELDS},
        **{field: manifest_run.get(field) for field in BUILD_NUMERIC_FIELDS},
    }


def aggregate_numeric(values: list[int | float | None]) -> dict:
    known = [value for value in values if value is not None]
    total = sum(known)
    return {
        "known_runs": len(known),
        "unknown_runs": len(values) - len(known),
        "total": total,
        "average": total / len(known) if known else None,
    }


def aggregate_outcome(runs: list[dict], field: str) -> dict:
    known = [run[field] for run in runs if isinstance(run[field], bool)]
    true_runs = sum(known)
    return {
        "true_runs": true_runs,
        "known_runs": len(known),
        "unknown_runs": len(runs) - len(known),
        "rate": true_runs / len(known) if known else None,
    }


def build_comparison(manifest_runs: list[dict], sessions: dict, include_guardian: bool) -> dict:
    analyzed = []
    seen_sessions: set[str] = set()
    for manifest_run in manifest_runs:
        root_id = resolve_session_id(manifest_run["session_id"], sessions)
        if root_id in seen_sessions:
            raise ValueError(f"session '{root_id}' appears more than once in the manifest")
        seen_sessions.add(root_id)
        threads = [analyze_thread(path, meta) for path, meta in sessions[root_id]]
        if not any(t["id"] == root_id for t in threads):
            raise ValueError(f"root rollout for '{root_id}' is missing. Check --date and --sessions-dir")
        analyzed.append(analyze_session_comparison(root_id, threads, manifest_run, include_guardian))

    grouped: dict[tuple[str, str, str], list[dict]] = {}
    for run in analyzed:
        key = (run["profile"], run["scale"], run["workflow"])
        grouped.setdefault(key, []).append(run)

    profiles = []
    for (label, scale, workflow), runs in grouped.items():
        measured = [run for run in runs if run["usage_status"] == "complete"]
        partial = [run for run in runs if run["usage_status"] == "partial"]
        token_totals = {
            field: sum(run[field] for run in measured)
            for field in TOKEN_COMPARISON_FIELDS
        }
        token_averages = {
            field: token_totals[field] / len(measured) if measured else None
            for field in TOKEN_COMPARISON_FIELDS
        }
        profiles.append({
            "profile": label,
            "scale": scale,
            "workflow": workflow,
            "run_count": len(runs),
            "usage": {
                "known_runs": len(measured),
                "partial_runs": len(partial),
                "unknown_runs": sum(1 for run in runs if run["usage_status"] == "missing"),
                "totals": token_totals,
                "averages_per_known_run": token_averages,
            },
            "wall_time_seconds": aggregate_numeric([run["wall_time_seconds"] for run in runs]),
            "agent_count": aggregate_numeric([run["agent_count"] for run in runs]),
            "outcomes": {label: aggregate_outcome(runs, field) for field, label in OUTCOME_FIELDS.items()},
            "build_metrics": {
                field: aggregate_numeric([run[field] for run in runs])
                for field in BUILD_NUMERIC_FIELDS
            },
            "runs": runs,
        })

    return {
        "metric_sources": {
            "token_and_timing_metrics": "local Codex rollout files",
            "completion_test_and_escalation_metrics": "user-supplied manifest fields",
            "build_outcome_metrics": "user-supplied manifest fields; omitted or null values remain unknown",
            "unknown_outcomes": "omitted or null manifest values; excluded from rate denominators",
        },
        "include_guardian": include_guardian,
        "profiles": profiles,
    }


def fmt_outcome(outcome: dict) -> str:
    known = outcome["known_runs"]
    unknown = outcome["unknown_runs"]
    if not known:
        return f"- ({unknown} unknown)"
    rate = outcome["rate"] * 100
    suffix = f"; {unknown} unknown" if unknown else ""
    return f"{outcome['true_runs']}/{known} ({rate:.0f}%{suffix})"


def md_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace("|", r"\|").replace("\r\n", "\n").replace("\r", "\n").replace("\n", "<br>")


def render_comparison_markdown(report: dict) -> str:
    lines = [
        "## Benchmark comparison",
        "",
        "Rollouts supply token and timing metrics. Only known outcomes from the manifest count toward rates.",
        "Token cells show the average and sum across runs with complete usage records.",
        "",
        "| Profile | Scale | Workflow | Runs | Usage complete / partial / missing | Uncached in (avg / sum) | Cached in (avg / sum) | Output (avg / sum) | Reasoning (avg / sum) | Wall avg | Agents avg | Completion | Tests pass | Escalated |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for profile in report["profiles"]:
        usage = profile["usage"]
        token_cells = []
        for field in TOKEN_COMPARISON_FIELDS:
            average = usage["averages_per_known_run"][field]
            total = usage["totals"][field]
            token_cells.append(f"{fmt_number(average)} / {fmt_int(total)}")
        wall = profile["wall_time_seconds"]
        wall_cell = fmt_elapsed_seconds(wall["average"])
        wall_cell += f" ({wall['known_runs']}/{profile['run_count']} known)"
        agents = profile["agent_count"]
        agent_cell = fmt_number(agents["average"])
        lines.append(
            f"| {md_escape(profile['profile'])} | {profile['scale']} | {profile['workflow']} | {profile['run_count']} | {usage['known_runs']} / {usage['partial_runs']} / {usage['unknown_runs']} | "
            + " | ".join(token_cells)
            + f" | {wall_cell} | {agent_cell} | "
            + " | ".join(fmt_outcome(profile["outcomes"][key]) for key in ("completion", "test_pass", "escalation"))
            + " |"
        )
    lines.extend([
        "", "### Build outcomes", "",
        "| Profile | Scale | Workflow | First-pass compile | Interrupted build min (avg) | Fixes / validation cycle (avg) | Cycles / resolved defect (avg) |",
        "|---|---|---|---:|---:|---:|---:|",
    ])
    for profile in report["profiles"]:
        cells = [md_escape(profile["profile"]), profile["scale"], profile["workflow"],
                 fmt_outcome(profile["outcomes"]["first_pass_compilation_success"])]
        for field in BUILD_NUMERIC_FIELDS:
            metric = profile["build_metrics"][field]
            cells.append(f"{fmt_number(metric['average'])} ({metric['known_runs']}/{profile['run_count']} known)")
        lines.append("| " + " | ".join(cells) + " |")
    lines.extend(["", "### Included sessions", ""])
    for profile in report["profiles"]:
        for run in profile["runs"]:
            task = f" — {run['task']}" if run["task"] else ""
            lines.append(f"- {md_escape(profile['profile'])} / {profile['scale']} / {profile['workflow']} "
                         f"`{run['session_id']}`{md_escape(task)}")
    lines.append("")
    lines.append("Agent counts exclude Codex auto-review threads. `-` indicates no known outcome observations.")
    return "\n".join(lines)


def thread_labels(ids):
    """Keep short IDs when unique, expanding collisions in concurrent sessions."""
    prefixes = Counter(item[:8] for item in ids if item)
    labels = {}
    for item in ids:
        if not item:
            labels[item] = "unknown"
        else:
            labels[item] = item if prefixes[item[:8]] > 1 else item[:8]
    return labels


def render_markdown(root_id: str, threads: list[dict], include_guardian: bool) -> str:
    root = next((t for t in threads if t["role"] == "root"), None)
    counted = [t for t in threads if include_guardian or not is_guardian(t["role"])]
    skipped = [t for t in threads if t not in counted]
    labels = thread_labels([t["id"] for t in threads])

    starts = [t["started"] for t in threads if t["started"]]
    ends = [t["ended"] for t in threads if t["ended"]]
    wall = fmt_duration(min(starts), max(ends)) if starts and ends else "-"

    lines: list[str] = []
    lines.append(f"### Session `{root_id[:8]}`")
    lines.append("")
    if root:
        lines.append(f"- cwd: `{root['cwd']}`")
        lines.append(f"- codex: `{root['cli_version']}`")
    lines.append(f"- threads: {len(threads)} ({len(counted)} counted, {len(skipped)} auto-review skipped)")
    lines.append(f"- wall time: {wall}")
    if root and root["rate_first"] and root["rate_last"]:
        rf, rl = root["rate_first"], root["rate_last"]
        plan = rl.get("plan_type") or "-"
        lines.append(
            f"- rate limit ({plan}): 5h {fmt_pct(rf, 'primary')} -> {fmt_pct(rl, 'primary')}, "
            f"7d {fmt_pct(rf, 'secondary')} -> {fmt_pct(rl, 'secondary')}"
        )
    lines.append("")

    lines.append("| Thread | Role | Model / effort | Responses | Uncached in | Cached in | Output | Reasoning | Total | Duration |")
    lines.append("|---|---|---|---:|---:|---:|---:|---:|---:|---:|")
    grand = empty_usage()
    by_model: dict[str, dict[str, int]] = defaultdict(empty_usage)
    by_model_responses: dict[str, int] = defaultdict(int)
    for t in counted:
        for model, usage in sorted(t["per_model"].items()):
            uncached = usage["input_tokens"] - usage["cached_input_tokens"]
            label = t["role"] + (f" ({t['nickname']})" if t["nickname"] else "")
            efforts = {item["effort"] for item in t["context_transitions"] if item["model"] == model}
            effort = "mixed" if len(efforts) > 1 else (next(iter(efforts), None) or "unknown")
            lines.append(
                f"| `{labels[t['id']]}` | {label} | {model} / {effort} | {t['responses'].get(model, 0)} | "
                f"{fmt_int(uncached)} | {fmt_int(usage['cached_input_tokens'])} | {fmt_int(usage['output_tokens'])} | "
                f"{fmt_int(usage['reasoning_output_tokens'])} | {fmt_int(usage['total_tokens'])} | "
                f"{fmt_duration(t['started'], t['ended'])} |"
            )
            add_usage(grand, usage)
            add_usage(by_model[model], usage)
            by_model_responses[model] += t["responses"].get(model, 0)
    lines.append("")

    lines.extend(["### Observed model and effort by thread", ""])
    for t in counted:
        states = " -> ".join(
            f"{item['model'] or 'unknown model'} / {item['effort'] or 'unknown effort'}"
            for item in t["context_transitions"]
        )
        lines.append(f"- {t['role']} (`{labels[t['id']]}`) {states or 'no turn_context recorded'}")
    lines.extend(["", "A logged context alone cannot establish how a model was selected.", ""])

    lines.append("| Model | Threads | Responses | Uncached in | Cached in | Output | Reasoning | Total |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|")
    for model, usage in sorted(by_model.items()):
        n_threads = sum(1 for t in counted if model in t["per_model"])
        uncached = usage["input_tokens"] - usage["cached_input_tokens"]
        lines.append(
            f"| {model} | {n_threads} | {by_model_responses[model]} | {fmt_int(uncached)} | "
            f"{fmt_int(usage['cached_input_tokens'])} | {fmt_int(usage['output_tokens'])} | "
            f"{fmt_int(usage['reasoning_output_tokens'])} | {fmt_int(usage['total_tokens'])} |"
        )
    g_uncached = grand["input_tokens"] - grand["cached_input_tokens"]
    lines.append(
        f"| **all** | {len(counted)} | {sum(by_model_responses.values())} | {fmt_int(g_uncached)} | "
        f"{fmt_int(grand['cached_input_tokens'])} | {fmt_int(grand['output_tokens'])} | "
        f"{fmt_int(grand['reasoning_output_tokens'])} | {fmt_int(grand['total_tokens'])} |"
    )
    if grand["input_tokens"]:
        pct = 100.0 * grand["cached_input_tokens"] / grand["input_tokens"]
        lines.append("")
        lines.append(f"Cache hit rate on input: {pct:.1f}%")
    if skipped:
        lines.append("")
        lines.append(
            "Skipped auto-review threads: "
            + ", ".join(f"`{labels[t['id']]}` ({t['model'] or 'unknown'})" for t in skipped)
            + ". Pass `--include-guardian` to count them."
        )
    return "\n".join(lines)


def to_json(root_id: str, threads: list[dict], include_guardian: bool) -> str:
    def clean(t: dict) -> dict:
        out = dict(t)
        out["started"] = t["started"].isoformat() if t["started"] else None
        out["ended"] = t["ended"].isoformat() if t["ended"] else None
        out["counted"] = include_guardian or not is_guardian(t["role"])
        return out

    return json.dumps({"root": root_id, "threads": [clean(t) for t in threads]}, indent=2)


def list_sessions(sessions: dict[str, list[tuple[Path, dict]]], limit: int) -> None:
    rows = []
    for root_id, items in sessions.items():
        metas = [m for _, m in items]
        root_meta = next((m for m in metas if m.get("id") == root_id), None)
        started = parse_ts((root_meta or metas[0]).get("timestamp"))
        roles = [thread_role(m)[0] for m in metas if m.get("id") != root_id]
        n_sub = sum(1 for r in roles if not is_guardian(r))
        rows.append((started or datetime.min.replace(tzinfo=timezone.utc), root_id, n_sub, (root_meta or metas[0]).get("cwd")))
    rows.sort(reverse=True)
    labels = thread_labels(list(sessions))
    print("started (UTC)       root id   subagents  cwd")
    for started, root_id, n_sub, cwd in rows[:limit]:
        print(f"{started.strftime('%Y-%m-%d %H:%M'):<19} {labels[root_id]}  {n_sub:>9}  {cwd}")


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    codex_home = Path(os.environ.get("CODEX_HOME") or "~/.codex").expanduser()
    parser.add_argument("--sessions-dir", default=codex_home / "sessions")
    parser.add_argument("--date", help="Only scan rollouts for this day (YYYY-MM-DD). Much faster.")
    parser.add_argument("--list", action="store_true", help="List root sessions and their subagent counts.")
    parser.add_argument("--limit", type=int, default=20, help="Rows to show with --list.")
    parser.add_argument("--root", help="Root thread id (or unique prefix) to report on.")
    parser.add_argument("--latest", action="store_true", help="Report on the most recent session that spawned subagents.")
    parser.add_argument("--compare", metavar="MANIFEST", help="Compare sessions named in a JSON benchmark manifest.")
    parser.add_argument("--include-guardian", action="store_true", help="Count Codex auto-review threads in totals.")
    parser.add_argument("--format", choices=("md", "json"), default="md")
    args = parser.parse_args(argv)

    selected_modes = sum((args.list, bool(args.root), args.latest, bool(args.compare)))
    if selected_modes != 1:
        parser.error("choose exactly one of --list, --root, --latest, or --compare")

    sessions_dir = Path(args.sessions_dir)
    if not sessions_dir.is_dir():
        print(f"sessions dir not found: {sessions_dir}", file=sys.stderr)
        return 2

    sessions = collect_sessions(sessions_dir, args.date)
    if not sessions and not args.compare:
        print("no rollouts found", file=sys.stderr)
        return 1

    if args.compare:
        try:
            manifest_runs = read_comparison_manifest(Path(args.compare))
            report = build_comparison(manifest_runs, sessions, args.include_guardian)
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            return 2
        if args.format == "json":
            print(json.dumps(report, indent=2))
        else:
            print(render_comparison_markdown(report))
        return 0

    if args.list:
        list_sessions(sessions, args.limit)
        return 0

    root_id = None
    if args.root:
        matches = [r for r in sessions if r.startswith(args.root)]
        if len(matches) != 1:
            print(f"--root matched {len(matches)} sessions; give a longer prefix", file=sys.stderr)
            return 2
        root_id = matches[0]
    elif args.latest:
        candidates = []
        for rid, items in sessions.items():
            subs = [m for _, m in items if m.get("id") != rid and not is_guardian(thread_role(m)[0])]
            if subs:
                root_meta = next((m for _, m in items if m.get("id") == rid), items[0][1])
                candidates.append((parse_ts(root_meta.get("timestamp")) or datetime.min.replace(tzinfo=timezone.utc), rid))
        if not candidates:
            print("no session with subagents found", file=sys.stderr)
            return 1
        root_id = max(candidates)[1]
    else:
        parser.print_help()
        return 2

    threads = [analyze_thread(path, meta) for path, meta in sessions[root_id]]
    order = {"root": 0}
    threads.sort(key=lambda t: (order.get(t["role"], 1), t["started"] or datetime.max.replace(tzinfo=timezone.utc)))

    if args.format == "json":
        print(to_json(root_id, threads, args.include_guardian))
    else:
        print(render_markdown(root_id, threads, args.include_guardian))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
