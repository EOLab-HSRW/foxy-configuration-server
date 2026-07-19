"""Shared Linux backend utilities."""
from __future__ import annotations
import os
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence
from .errors import BackendError


@dataclass(frozen=True)
class CommandResult:
    stdout: str
    stderr: str
    returncode: int


class CommandRunner:
    def run(self, args: Sequence[str], *, timeout: int = 30, check: bool = True) -> CommandResult:
        env = os.environ.copy()
        env["LC_ALL"] = "C"
        try:
            completed = subprocess.run(
                list(args), text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                timeout=timeout, env=env, check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise BackendError("timeout", f"Operation timed out while running {args[0]}") from exc
        result = CommandResult(completed.stdout, completed.stderr, completed.returncode)
        if check and result.returncode != 0:
            detail = (result.stderr or result.stdout).strip()
            raise BackendError("operation_failed", detail or f"Command failed: {args[0]}")
        return result


def atomic_write(path: Path, content: str, mode: int = 0o644) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(temporary, mode)
        os.replace(temporary, path)
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
