"""Patch only supported scalar TOML assignments, verifying the entire resulting document."""

import copy
import json
import re
import tomllib

ROOT_EFFORT = "model_reasoning_effort"
ROOT_KEYS = ("model", ROOT_EFFORT)
PERMISSIONS = ("approval_policy", "sandbox_mode")
LIMIT = "max_concurrent_threads_per_session"
LEGACY_LIMIT = "max_threads"
AGENT_KEYS = ("enabled", LIMIT, "default_subagent_model", "default_subagent_reasoning_effort")
MISSING = object()
ASSIGN = re.compile(r"^([ \t]*([\w-]+)[ \t]*=[ \t]*)")
HEADER = re.compile(r"^\s*\[agents\]\s*(?:#.*)?$")


def parse(data):
    doc = tomllib.loads(data.decode("utf-8"))
    agents = doc.get("agents", {})
    if not isinstance(agents, dict):
        raise ValueError("Expected an [agents] table")
    if LIMIT in agents and LEGACY_LIMIT in agents:
        raise ValueError(f"Both agents.{LIMIT} and agents.max_threads are set")
    return doc


def thread_limit(doc):
    agents = doc.get("agents", {})
    return agents.get(LIMIT, agents.get(LEGACY_LIMIT))


def valid_limit(value):
    return type(value) is int and value > 0  # TOML booleans are not thread counts.


def settings(doc, include_permissions):
    root = ROOT_KEYS + (PERMISSIONS if include_permissions else ())
    result = {("", key): doc.get(key, MISSING) for key in root}
    agents = doc.get("agents", {})
    for name in AGENT_KEYS:
        key = LEGACY_LIMIT if name == LIMIT and LEGACY_LIMIT in agents else name
        result[("agents", key)] = agents.get(key, MISSING)
    return result


def replace_value(line, match, value):
    # Keep whitespace, trailing comments and the original newline. Locate a
    # comment by parsing the prefix, so a '#' inside a quoted value is safe.
    end = len(line)
    for comment in re.finditer("#", line):
        try:
            tomllib.loads(line[:comment.start()])
        except tomllib.TOMLDecodeError:
            continue
        end = comment.start()
        break
    tail = line[len(line[:end].rstrip()):]
    return match[1] + json.dumps(value, ensure_ascii=False) + tail


def edit(data, doc, changes, *, remove_table=False):
    """Apply a validated set of insertions, replacements and deletions in one pass."""
    expected = copy.deepcopy(doc)
    for (section, key), value in changes.items():
        table = expected.setdefault(section, {}) if section else expected
        old = table.get(key, MISSING)
        if old is not MISSING and type(old) not in (str, int, bool):
            raise ValueError(f"Unsupported value for {key}")
        if value is MISSING:
            table.pop(key, None)
        else:
            table[key] = value
    remove_table = remove_table and expected.get("agents") == {}
    if remove_table:
        del expected["agents"]

    lines = data.decode("utf-8").splitlines(keepends=True)
    newline = "\r\n" if b"\r\n" in data else "\n"
    section = ""
    header = None
    pending = dict(changes)
    for i, line in enumerate(lines):
        if line.lstrip().startswith("["):
            section = "agents" if HEADER.match(line) else None
            if section == "agents":
                header = i
                if remove_table:
                    lines[i] = ""
            continue
        match = ASSIGN.match(line)
        if match and (section, match[2]) in pending:
            value = pending.pop((section, match[2]))
            lines[i] = "" if value is MISSING else replace_value(line, match, value)

    additions = {"": [], "agents": []}
    for (section, key), value in pending.items():
        if value is MISSING or key in (doc.get(section, {}) if section else doc):
            raise ValueError(f"Unsupported TOML layout for {key}. Use plain keys and an [agents] table.")
        additions[section].append(f"{key} = {json.dumps(value, ensure_ascii=False)}{newline}")
    if additions["agents"]:
        if header is None:
            if lines and not lines[-1].endswith("\n"):
                lines.append(newline)
            lines.extend([newline, "[agents]" + newline, *additions["agents"]])
        else:
            if not lines[header].endswith("\n"):
                lines[header] += newline
            lines[header + 1:header + 1] = additions["agents"]
    result = "".join(additions[""] + lines).encode("utf-8")
    if parse(result) != expected:
        raise ValueError("Unsupported TOML layout. Cannot preserve unrelated settings.")
    return result


def merge_config(current: bytes, profile: bytes, *, global_install: bool, keep_effort=False) -> bytes:
    profile_doc = parse(profile)
    if not current and not global_install:
        return profile
    doc = parse(current)
    changes = settings(profile_doc, not global_install)
    if keep_effort:
        changes.pop(("", ROOT_EFFORT))
    for key in PERMISSIONS:
        if key in doc:
            changes.pop(("", key), None)
    if LEGACY_LIMIT in doc.get("agents", {}):
        changes[("agents", LEGACY_LIMIT)] = changes.pop(("agents", LIMIT))
    return edit(current, doc, changes)


def restore_config(current: bytes, installed: bytes, original: bytes, *, global_install: bool) -> bytes:
    """Revert profile settings, retaining unrelated edits made since installation."""
    if current == installed:
        return original
    doc, previous, baseline = map(parse, (current, installed, original))
    now = settings(doc, not global_install)
    before = settings(baseline, not global_install)
    changes = {}
    for path, value in settings(previous, not global_install).items():
        if path[1] in PERMISSIONS and path[1] in baseline:
            continue  # Project permissions already set by the user are never managed.
        if now.get(path) != value or type(now.get(path)) is not type(value):
            if path == ("", ROOT_EFFORT) and isinstance(now[path], str) and now[path].strip():
                # Leave the local choice in the user's baseline, including on uninstall.
                continue
            if path[1] in (LIMIT, LEGACY_LIMIT) and valid_limit(thread_limit(doc)):
                # Keep the locally selected value and spelling in the uninstall baseline.
                continue
            raise ValueError(f"Restore conflict: {path[1]} changed since installation")
        changes[path] = before.get(path, MISSING)
    return edit(current, doc, changes, remove_table="agents" not in baseline)
