"""Per-target receipts and reversible, file-scoped changes for Astra setup."""

import base64
import hashlib
import json
import os
import stat
import tempfile
from pathlib import Path


def encode(data):
    return None if data is None else base64.b64encode(data).decode("ascii")


def decode(data):
    return None if data is None else base64.b64decode(data, validate=True)


def read_file(path):
    """Refuse symlinks, junctions and non-files along managed paths."""
    for part in (path, *path.parents):
        try:
            info = part.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError(f"Refusing to follow a link at {part}")
        if part == path and not stat.S_ISREG(info.st_mode):
            raise ValueError(f"Expected a regular file at {path}")
    return path.read_bytes() if path.exists() else None


def write_file(path, data):
    """Replace a single file atomically, keeping its existing permission bits."""
    if data is None:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        try:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
            stream.close()
            if path.exists() and os.name != "nt":
                temp.chmod(stat.S_IMODE(path.stat().st_mode) & 0o777)
            os.replace(temp, path)
        finally:
            stream.close()
            temp.unlink(missing_ok=True)


class Receipt:
    """Only the installer defines writable paths. A receipt contains no target paths to execute."""

    def __init__(self, codex_home, project, paths):
        self.paths = paths
        self.key = os.path.normcase(str(project or Path.home().resolve()))
        name = hashlib.sha256(self.key.encode()).hexdigest() if project else "global"
        self.path = codex_home / "astra-orchestrator" / (name + ".json")
        self.pending = self.path.with_suffix(".pending")
        if read_file(self.pending) is not None:
            raise ValueError(f"Setup is running or was interrupted. Check the recovery backup at {self.pending}")
        self.raw = read_file(self.path)
        self.files = {}
        self.profile = None
        self.scale = "profile"
        self.workflow = "adaptive"
        self.created = set()
        if self.raw is not None:
            state = json.loads(self.raw)
            if state["version"] != 1 or state["scope"] != self.key:
                raise ValueError(f"Unexpected installation record at {self.path}")
            self.files = state["files"]
            self.profile = state["profile"]
            self.scale = state.get("scale", "profile")
            self.workflow = state.get("workflow", "adaptive")
            self.created = set(state["created"])
            if not self.files or not self.files.keys() <= paths.keys():
                raise ValueError(f"Unknown managed files in {self.path}")

    def commit(self, profile, records, changes, *, scale="profile", workflow="adaptive"):
        """Save a private recovery copy before writes. Roll back ordinary write failures."""
        if (not changes and records == self.files and profile == self.profile
                and (scale, workflow) == (self.scale, self.workflow)):
            return
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        for path in changes:
            for parent in path.parents:
                if parent.exists():
                    break
                self.created.add(str(parent))
        data = None
        if records:
            data = json.dumps(dict(version=1, scope=self.key, profile=profile, scale=scale, workflow=workflow,
                                   files=records, created=sorted(self.created))).encode()
        # Include the receipt last so an interruption cannot leave it out of sync.
        plan = {**changes, self.path: (self.raw, data)}
        fd = os.open(self.pending, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        attempted = []
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as backup:
                json.dump({str(path): encode(old) for path, (old, _) in plan.items()}, backup)
                backup.flush()
                os.fsync(backup.fileno())
            if read_file(self.path) != self.raw:
                raise ValueError("The installation record changed during setup. Retry the command.")
            for path, (old, new) in plan.items():
                if read_file(path) != old:
                    raise ValueError(f"{path} changed during setup. Retry the command.")
                attempted.append(path)
                write_file(path, new)
        except BaseException:
            failed = []
            for path in reversed(attempted):
                old, new = plan[path]
                try:
                    current = read_file(path)
                    if current == old:
                        continue
                    if current != new:
                        failed.append(path)  # An external edit now owns this path.
                        continue
                    write_file(path, old)
                except (OSError, ValueError):
                    failed.append(path)
            if failed:
                raise OSError(f"Rollback incomplete for {failed}. Recovery copy retained at {self.pending}")
            self.pending.unlink(missing_ok=True)
            raise
        self.pending.unlink()
        if not records:
            # Never recursively delete directories or remove pre-existing ones.
            parents = {p for path in self.paths.values() for p in path.parents if str(p) in self.created}
            for parent in sorted(parents, key=lambda p: len(p.parts), reverse=True):
                try:
                    parent.rmdir()
                except OSError:
                    pass  # A user file or another installation still needs this directory.
