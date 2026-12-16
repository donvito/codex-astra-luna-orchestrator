#!/usr/bin/env python3
"""Install Astra Orchestrator for the current user or one project."""

import argparse
from contextlib import chdir
import os
from pathlib import Path
import sys

from check_models import check_catalog
from config_merge import ROOT_EFFORT, merge_config, parse, restore_config
from install_state import Receipt, decode, encode, read_file
from profile_data import ROLES, ROOT, load_profiles

GROUPS = {".codex": ("config", *ROLES), ".agents": ("skill",), "AGENTS.md": ("instructions",)}
WORKFLOWS = {
    "economy": "routine work with a two-agent cap",
    "balanced": "everyday features and debugging",
    "performance": "difficult cross-component changes",
    "deep-work": "complex parallel tasks",
    "sol": "a Sol 6.2 lead",
}


def arguments():
    parser = argparse.ArgumentParser(prog="setup.ps1" if os.name == "nt" else "./setup.sh",
                                     description=__doc__, allow_abbrev=False)
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--global", dest="personal", action="store_true", help="current user (default)")
    scope.add_argument("--project", nargs="?", const="", metavar="DIR",
                       help="one existing project, prompting for its path if omitted")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--status", action="store_true", help="show installed profile and local changes")
    action.add_argument("--update", action="store_true", help="refresh installed components from this checkout")
    action.add_argument("--uninstall", action="store_true", help="restore files and settings from the backup")
    parser.add_argument("--profile", help="profile name or number for install or update")
    parser.add_argument("-y", "--yes", action="store_true",
                        help="use defaults and accept changes, including existing file replacements")
    args = parser.parse_args()
    if args.profile is not None and (args.status or args.uninstall):
        parser.error("--profile applies only to install and update")
    if args.project == "" and args.yes:
        parser.error("supply a directory with --project when using --yes")
    return args


def confirm(question, default=True):
    while True:
        answer = input(question + (" [Y/n] " if default else " [y/N] ")).strip().lower()
        if not answer:
            return default
        if answer in ("y", "yes", "n", "no"):
            return answer.startswith("y")
        print("Please answer yes or no.")


def select_profile(args, existing):
    profiles = load_profiles()
    default = existing if args.update else next(p.slug for p in profiles if p.default == "yes")
    by_name = {p.slug.lower(): p for p in profiles}
    by_number = {p.number: p for p in profiles}
    selected = args.profile
    if selected is None and (args.update or args.yes):
        selected = default
    if selected is None:
        for p in profiles:
            print(f" {p.number:>2}) {p.slug} - root {p.root} ({p.effort}), Luna ({p.luna_effort}), "
                  f"reviewer {p.reviewer} ({p.review_effort}), cap {p.limit}")
    wizard = False
    while True:
        choice = selected
        if choice is None:
            choice = input(f"Select {'workflow' if wizard else 'profile'} "
                           f"(default {default}, ? for help): ").strip() or default
        key = "-".join(choice.lower().split())
        if key == "?" and selected is None:
            wizard = True
            by_number = {}
            for index, (slug, use) in enumerate(WORKFLOWS.items(), 1):
                print(f"  {index}) {slug} - {use}")
                by_number[str(index)] = by_name[slug]
            continue
        profile = by_number.get(key) or by_name.get(key)
        if profile:
            return profile
        if selected is not None:
            raise ValueError(f"Unknown profile {choice!r}")
        print("Please enter a listed number or name.")


def target(args):
    home = Path.home().resolve()
    personal = Path(os.environ.get("CODEX_HOME") or home / ".codex").expanduser().absolute()
    personal = personal.parent.resolve() / personal.name
    project = None
    if args.project is not None:
        directory = args.project or input("Target repository path: ").strip()
        project = Path(directory).expanduser().resolve()
        if not directory or not project.is_dir():
            raise ValueError("Choose an existing project directory.")
        # getcwd returns the volume's actual spelling even on a case-insensitive Mac.
        with chdir(project):
            project = Path.cwd()
        if (any(p.exists() and project.samefile(p) for p in (ROOT, home, personal))
                or project / ".codex" == personal
                or (personal.exists() and (project / ".codex").exists()
                    and (project / ".codex").samefile(personal))):
            raise ValueError("Choose a project separate from the installer, home and global Codex directory.")
    codex = project / ".codex" if project else personal
    paths = {
        "config": codex / "config.toml",
        **{name: codex / f"agents/{name}.toml" for name in ROLES},
        "skill": (project or home) / ".agents/skills/astra-orchestrator/SKILL.md",
        "instructions": (project or codex) / "AGENTS.md",
    }
    print(f"Scope: {'project' if project else 'global'} ({project or personal})")
    return Receipt(personal, project, paths)


def show_status(receipt):
    if not receipt.files:
        print("Not installed by this installer.")
        if receipt.paths["skill"].exists():
            print("An unmanaged skill already exists. No restore backup is available.")
        return
    print(f"Installed profile: {receipt.profile}\nBackup: {receipt.path}")
    for name, entry in receipt.files.items():
        path = receipt.paths[name]
        current = read_file(path)
        label = "missing" if current is None else "OK" if current == decode(entry["installed"]) else "modified"
        print(f"  {label:8} {path}")
        if name == "config" and label == "OK" and entry.get("local_effort"):
            print(f"           Local override: {ROOT_EFFORT}")


def select_components(receipt, args):
    if args.update or args.uninstall:
        return list(receipt.files)
    selected = []
    for label, names in GROUPS.items():
        if not args.yes and not confirm(f"Install {label} ({receipt.paths[names[0]]})?"):
            continue
        existing = [receipt.paths[name] for name in names if receipt.paths[name].exists()]
        if existing and label != "AGENTS.md" and not args.yes:
            print("Existing files will be backed up. Settings are merged and role or skill files replaced.")
            for path in existing:
                print(f"  {path}")
            if not confirm(f"Update {label}?", default=False):
                continue
        selected.extend(names)
    return selected


def before_install(name, current, entry, personal):
    """Recover the user's file as it would be without the installed overlay."""
    if not entry:
        return current
    installed = decode(entry["installed"])
    base = decode(entry.get("base", entry["original"]))
    if current is None or current == installed:
        return base
    if name == "config":
        restored = restore_config(current, installed, base or b"", global_install=personal)
        return None if base is None and not restored.strip() else restored
    if name == "instructions":
        added = decode(entry["block"])
        if added and current.count(added) == 1:
            remaining = current.replace(added, b"", 1)
            return remaining if remaining or base is not None else None
    raise ValueError("managed content changed. Save your edits separately and restore the installed content first.")


def plan_config(current, base, prior, source, personal, same_profile):
    """Refresh a validated config, carrying local root effort across repeated updates."""
    keep_effort = False
    current_doc = parse(current) if prior and current is not None else None
    if prior:
        # A saved override also appears in the installed snapshot on later runs.
        changed = (current_doc is not None and
                   current_doc[ROOT_EFFORT] != parse(decode(prior["installed"]))[ROOT_EFFORT])
        if changed or prior.get("local_effort"):
            keep_effort = same_profile
            if keep_effort:
                print(f"Keeping local {ROOT_EFFORT}.")
            else:
                print(f"Switching profiles. Saving local {ROOT_EFFORT} for uninstall.")
    new = merge_config(base or b"", (source / "codex/config.toml").read_bytes(),
                       global_install=personal, keep_effort=keep_effort)
    if keep_effort and current_doc is not None and parse(new) == current_doc:
        new = current  # Avoid reformatting a file when only the backup needs updating.
    return new, keep_effort


def instruction_update(current, base, prior):
    block = (ROOT / "AGENTS.md").read_bytes()
    if prior:
        # Keep later user instructions after ours, including across repeated upgrades.
        added = decode(prior["block"])
        prefix = b"\n\n" if added.startswith(b"\n\n") else b""
        updated = prefix + block
        document = current if current is not None else decode(prior["installed"])
        return document.replace(added, updated, 1), updated
    if base and block.replace(b"\r\n", b"\n").rstrip() in base.replace(b"\r\n", b"\n"):
        return base, None
    added = (b"\n\n" if base else b"") + block
    return (base or b"") + added, added


def run(args):
    receipt = target(args)
    if args.status:
        show_status(receipt)
        return
    if (args.update or args.uninstall) and not receipt.files:
        if args.update:
            raise ValueError("Not installed. Run setup without --update first.")
        show_status(receipt)
        return

    profile = None
    if not args.uninstall:
        profile = select_profile(args, receipt.profile)
        print(f"Selected profile: {profile.slug}")
        if os.environ.get("ASTRA_SKIP_MODEL_CHECK") != "1" and check_catalog(profile):
            print("Continuing with the selected profile despite catalog warnings.")
    names = select_components(receipt, args)
    if not names:
        print("No changes selected.")
        return
    selected = set(names) - {"instructions"}
    previous = receipt.files.keys() - {"instructions"}
    installed_profile = profile.slug if profile else None
    if previous and not selected and profile:
        installed_profile = receipt.profile
    if previous - selected and profile and installed_profile != receipt.profile:
        raise ValueError("Select both configuration and skill to switch profiles, or use --update --profile.")

    # Preflight every selected file before writing any component.
    changes = {}
    records = dict(receipt.files)
    for name in names:
        path = receipt.paths[name]
        current = read_file(path)
        prior = records.get(name)
        keep_effort = False
        try:
            base = before_install(name, current, prior, args.project is None)
            new = base
            if profile:
                source = ROOT / "profiles" / profile.slug
                if name == "instructions":
                    new, block = instruction_update(current, base, prior)
                elif name == "config":
                    new, keep_effort = plan_config(current, base, prior, source, args.project is None,
                                                   profile.slug == receipt.profile)
                elif name == "skill":
                    new = (source / "agents/skills/astra-orchestrator/SKILL.md").read_bytes()
                else:
                    new = (source / "codex/agents" / f"{name}.toml").read_bytes()
        except ValueError as error:
            raise ValueError(f"{path}: {error}") from error
        if new != current:
            changes[path] = (current, new)
        if args.uninstall or (name == "instructions" and new == base):
            records.pop(name, None)
        else:
            entry = {"original": prior["original"] if prior else encode(current), "installed": encode(new)}
            if name == "instructions":
                entry["block"] = encode(block)
            if keep_effort:
                entry["local_effort"] = True
            if encode(base) != entry["original"]:
                entry["base"] = encode(base)
            records[name] = entry

    if args.update or args.uninstall:
        for path, (_, data) in changes.items():
            print(f"  {'remove' if data is None else 'write'} {path}")
        if not args.yes and not confirm("Uninstall and restore previous files?" if args.uninstall
                                        else "Apply this update?", default=not args.uninstall):
            print("No changes made.")
            return
    receipt.commit(installed_profile if records else None, records, changes)
    if args.uninstall:
        print("Uninstall complete. Previous files and settings restored.")
    elif records:
        print(f"Setup complete (profile: {installed_profile}).\nBackup: {receipt.path}")
        if "skill" in records:
            print("Start a new Codex session and invoke $astra-orchestrator.")
    else:
        print("Instructions already present. No changes needed.")


if __name__ == "__main__":
    try:
        run(arguments())
    except (EOFError, KeyboardInterrupt):
        sys.exit("\nSetup cancelled.")
    except (OSError, ValueError, KeyError, TypeError) as error:
        sys.exit(f"Setup failed: {error}")
