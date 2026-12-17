"""Record a local investigation batch. This helper never runs agents or builds."""

import argparse
import hashlib
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

PHASES = ("investigate", "implement", "review", "validate", "build")
KINDS = PHASES[:3]


def project_file(root, name):
    path = root / name
    if (
        Path(name).anchor
        or ".." in Path(name).parts
        or root not in path.parents
        or any(part.is_symlink() for part in (path, *path.parents) if root in part.parents)
        or path.resolve() != path
        or (path.exists() and not path.is_file())
    ):
        raise ValueError(f"expected a project-relative file: {name}")
    return path


def candidate(board):
    """Fingerprint only declared inputs, including deletions, without loading whole files."""
    root = Path(board["root"])
    if not root.is_dir():
        raise ValueError("project root unavailable")
    digest = hashlib.sha256()
    names = {name for task in board["tasks"].values() for name in task["files"]}
    for name in sorted(names):
        path = project_file(root, name)
        digest.update(name.encode() + b"\0")
        if path.exists():
            with path.open("rb") as stream:
                digest.update(b"+" + hashlib.file_digest(stream, "sha256").digest())
        else:
            digest.update(b"-")
    return digest.hexdigest()


def current_tasks(board):
    return [task for task in board["tasks"].values() if task["cycle"] == board["cycle"]]


def check_gaps(board):
    for task in current_tasks(board):
        for area, (status, _) in task["coverage"].items():
            if status == "gap":
                raise ValueError(f"open coverage gap: {area}")


def check_capacity(board, owner):
    owners = [t["owner"] for t in board["tasks"].values() if t["state"] == "active"]
    if board["runner"]:
        owners.append(board["runner"])
    if owner in owners:
        raise ValueError(f"already active: {owner}")
    if owner != "root" and sum(o != "root" for o in owners) >= board["cap"]:
        raise ValueError("subagent cap reached")


def start(board, task, owner):
    kind = task["kind"]
    lead = kind == "investigate" and board["phase"] == "build"
    if task["state"] != "queued" or task["cycle"] != board["cycle"] + int(lead):
        raise ValueError("expected a queued task in the current cycle")
    if kind != board["phase"] and not lead:
        raise ValueError(f"cannot start {kind} during {board['phase']}")
    check_capacity(board, owner)
    if kind == "implement":
        writers = [t for t in current_tasks(board) if t["state"] == "active" and t["kind"] == kind]
        if len(writers) >= 4:
            raise ValueError("writer cap reached")
        for writer in writers:
            if set(map(Path, writer["files"])).intersection(map(Path, task["files"])):
                raise ValueError(f"file ownership conflict with {writer['owner']}")
    if kind == "review":
        if any(t["kind"] == "implement" and t["owner"] == owner for t in current_tasks(board)):
            raise ValueError("use an independent reviewer")
        task["digest"] = candidate(board)
    task.update(state="active", owner=owner)


def reopen(board):
    for task in current_tasks(board):
        if task["state"] == "queued":
            task["state"] = "deferred"
    board.update(cycle=board["cycle"] + 1, phase="investigate", reviewed=None, ready=None)


def advance(board, target):
    phase = board["phase"]
    tasks = current_tasks(board)
    if board["runner"] or any(t["state"] == "active" for t in tasks):
        raise ValueError("finish active tasks and release the runner first")
    if target == "investigate" and phase != "investigate":
        reopen(board)
        return
    if target == "review" and phase == "validate":
        board.update(phase="review", reviewed=None, ready=None)
        return
    if phase not in PHASES or PHASES.index(target) != PHASES.index(phase) + 1:
        raise ValueError(f"cannot advance from {phase} to {target}")
    check_gaps(board)
    required = [t for t in tasks if t["kind"] == phase]
    if phase in KINDS and (not required or any(t["state"] != "done" for t in required)):
        raise ValueError(f"complete all {phase} tasks first")
    if phase == "investigate" and any(not t["evidence"] for t in required):
        raise ValueError("record evidence for each investigation")
    if phase == "review":
        digest = candidate(board)
        if not any(t["digest"] == digest for t in required):
            raise ValueError("review the current candidate first")
        board.update(reviewed=digest, ready=None)
    if target == "build" and board["ready"] != candidate(board):
        raise ValueError("missing or stale validation")
    board["phase"] = target


def add(board, args):
    if args.id in board["tasks"]:
        raise ValueError(f"duplicate task ID: {args.id}")
    if board["phase"] == "build" and (args.kind != "investigate" or args.file):
        raise ValueError("during a build only queue read-only leads without changing candidate inputs")
    if board["phase"] == "complete":
        raise ValueError("use a new board for the next batch")
    if board["phase"] != "build" and PHASES.index(args.kind) < PHASES.index(board["phase"]):
        raise ValueError("reopen the appropriate phase before adding this task")
    if args.kind == "implement" and not args.file:
        raise ValueError("declare writer ownership with --file")
    root = Path(board["root"])
    files = [project_file(root, name).relative_to(root).as_posix() for name in args.file]
    board["tasks"][args.id] = {
        "title": args.title,
        "kind": args.kind,
        # Leads found during a build belong to the next cycle regardless of outcome.
        "cycle": board["cycle"] + int(board["phase"] == "build"),
        "state": "queued",
        "owner": None,
        "files": files,
        "related": args.related,
        "coverage": {},
        "evidence": [],
    }


def runner(board, args):
    owner = args.owner
    if args.command == "runner" and args.action == "acquire":
        if board["runner"] or board["phase"] not in ("investigate", "build"):
            raise ValueError("runner unavailable")
        check_capacity(board, owner)
        if board["phase"] == "build":
            check_gaps(board)
            if board["ready"] != candidate(board):
                raise ValueError("candidate changed before build")
        board["runner"] = owner
        return
    if board["runner"] != owner:
        raise ValueError("runner not held by this owner")
    if args.command == "build-result":
        if board["phase"] != "build":
            raise ValueError("no build in progress")
        if args.result == "pass":
            check_gaps(board)
            if board["ready"] != candidate(board):
                raise ValueError("candidate changed during build, record failure or interruption")
            board["phase"] = "complete"
        board["results"].append(["build", board["cycle"], board["ready"], args.result, args.note])
        if args.result != "pass":
            reopen(board)
    board["runner"] = None


def apply(board, args):
    command = args.command
    if command == "add":
        add(board, args)
    elif command == "phase":
        advance(board, args.target)
    elif command in ("runner", "build-result"):
        runner(board, args)
    elif command == "validate":
        if board["phase"] != "validate" or board["reviewed"] != candidate(board):
            raise ValueError("review the current candidate before validation")
        board["ready"] = board["reviewed"] if args.result == "pass" else None
        board["results"].append(["validation", board["cycle"], board["reviewed"], args.result, args.note])
    else:
        task = board["tasks"].get(args.id)
        if task is None:
            raise ValueError(f"unknown task: {args.id}")
        if command == "start":
            start(board, task, args.owner)
        elif command == "finish":
            if task["state"] != "active":
                raise ValueError("task is not active")
            task["state"] = "done"
        elif command == "evidence":
            task["evidence"].append(args.text)
        elif command == "coverage":
            task["coverage"][args.area] = [args.status, args.evidence]


def status(board, args):
    print(
        f"phase: {board['phase']}  cycle: {board['cycle']}  cap: {board['cap']}  runner: {board['runner'] or '-'}"
    )
    for key, task in board["tasks"].items():
        if args.task and key != args.task:
            continue
        gap = any(state == "gap" for state, _ in task["coverage"].values())
        if args.summary and task["state"] in ("done", "deferred") and not gap:
            continue
        print(
            f"{key} [cycle {task['cycle']} {task['kind']}/{task['state']}] {task['title']}  owner: {task['owner'] or '-'}"
        )
        if not args.summary:
            for label in ("related", "files", "evidence"):
                for value in task[label]:
                    print(f"  {label}: {value}")
        for area, (state, note) in task["coverage"].items():
            print(f"  coverage: {area}={state} ({note})")
    if not args.task:
        results = board["results"][-1:] if args.summary else board["results"]
        for stage, cycle, digest, result, note in results:
            print(f"{stage} {result} (cycle {cycle}, {digest[:12]}): {note}")


def run(args):
    # One private snapshot per batch. Serialize read/check/write so simultaneous
    # reservations cannot both consume the final slot or claim the same file.
    path = Path(args.board)
    if args.command == "init":
        root = Path(args.root).resolve()
        if not root.is_dir() or args.max_active < 1:
            raise ValueError("supply a project directory and a positive cap")
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        path.touch(mode=0o600, exist_ok=False)
    if path.is_symlink() or not path.is_file():
        raise ValueError("expected an existing local board file")
    with closing(sqlite3.connect(path.as_uri() + "?mode=rw", uri=True, timeout=10)) as db, db:
        if args.command == "init":
            db.execute("CREATE TABLE astra_v3 (id INTEGER PRIMARY KEY, snapshot TEXT NOT NULL)")
            board = {
                "root": str(root),
                "cap": args.max_active,
                "cycle": 1,
                "phase": "investigate",
                "tasks": {},
                "results": [],
                "reviewed": None,
                "ready": None,
                "runner": None,
            }
        else:
            if args.command != "status":
                db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT snapshot FROM astra_v3 WHERE id=1").fetchone()
            if not row:
                raise ValueError("empty board")
            board = json.loads(row[0])
            if args.command == "status":
                return status(board, args)
            apply(board, args)
        db.execute("INSERT OR REPLACE INTO astra_v3 VALUES(1,?)", (json.dumps(board),))
    print(f"{args.command} recorded, phase: {board['phase']}")


def nonempty(value):
    if not value.strip():
        raise argparse.ArgumentTypeError("value cannot be blank")
    return value.strip()


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--board",
        required=True,
        type=lambda value: Path(value).absolute(),
        help="private SQLite path for this batch",
    )
    sub = p.add_subparsers(dest="command", required=True)
    init = sub.add_parser("init", help="create a board for a new batch")
    init.add_argument("--root", default=".")
    init.add_argument("--max-active", type=int, required=True, help="effective concurrent subagent cap")
    for name in ("add", "start", "finish", "evidence", "coverage"):
        task = sub.add_parser(name)
        task.add_argument("id", type=nonempty)
        if name == "add":
            task.add_argument("--kind", choices=KINDS, required=True)
            task.add_argument("--title", type=nonempty, required=True)
            task.add_argument("--file", action="append", default=[], help="repeat per project-relative file")
            task.add_argument("--related", action="append", default=[])
        elif name == "start":
            task.add_argument("--owner", type=nonempty, required=True)
        elif name == "evidence":
            task.add_argument("text", type=nonempty)
        elif name == "coverage":
            task.add_argument("--area", type=nonempty, required=True)
            task.add_argument("--status", choices=("covered", "gap"), required=True)
            task.add_argument("--evidence", type=nonempty, required=True)
    sub.add_parser("phase").add_argument("target", choices=PHASES)
    for command in ("validate", "build-result"):
        result = sub.add_parser(command)
        outcomes = ["pass", "fail"] if command == "validate" else ["pass", "fail", "interrupted"]
        result.add_argument("--result", choices=outcomes, required=True)
        result.add_argument("--note", type=nonempty, required=True)
        if command == "build-result":
            result.add_argument("--owner", type=nonempty, required=True)
    lock = sub.add_parser("runner")
    lock.add_argument("action", choices=("acquire", "release"))
    lock.add_argument("--owner", type=nonempty, required=True)
    view = sub.add_parser("status")
    view.add_argument("--summary", action="store_true", help="only open work and latest result")
    view.add_argument("--task", help="inspect one task and its evidence")
    return p


if __name__ == "__main__":
    try:
        run(parser().parse_args())
    except (ValueError, OSError, sqlite3.Error) as error:
        sys.exit(f"board: {error}")
