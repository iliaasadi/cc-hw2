"""FIFO queue stored as one UTF-8 name per line."""

import fcntl
import os
import tempfile
from pathlib import Path


def clean_name(name: str) -> str:
    if not isinstance(name, str) or "\n" in name or "\r" in name:
        raise ValueError("invalid name")
    name = name.strip()
    if not name or len(name) > 40:
        raise ValueError("invalid name")

    return name


def join(path: str | Path, name: str) -> int:
    name = clean_name(name)
    path = Path(path)
    with path.with_suffix(".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        with path.open("a+", encoding="utf-8") as file:
            file.seek(0)
            number = sum(1 for _ in file) + 1
            file.write(name + "\n")
        return number


def take(path: str | Path) -> str:
    path = Path(path)
    with path.with_suffix(".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            with path.open(encoding="utf-8") as file:
                first = file.readline()
                remaining = file.read()
        except FileNotFoundError:
            raise LookupError("empty") from None
        if not first:
            raise LookupError("empty")

        temporary = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=path.parent, delete=False
            ) as file:
                temporary = Path(file.name)
                file.write(remaining)
            os.replace(temporary, path)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
        return first.rstrip("\n")
