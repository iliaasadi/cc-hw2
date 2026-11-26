"""FIFO queue stored as one UTF-8 name per line."""

from pathlib import Path


def join(path: str | Path, name: str) -> int:
    if not isinstance(name, str) or "\n" in name or "\r" in name:
        raise ValueError("invalid name")
    name = name.strip()
    if not name or len(name) > 40:
        raise ValueError("invalid name")

    path = Path(path)
    current = path.read_text(encoding="utf-8") if path.exists() else ""
    with path.open("a", encoding="utf-8") as file:
        file.write(name + "\n")
    return len(current.split("\n")[:-1]) + 1


def take(path: str | Path) -> str:
    path = Path(path)
    current = path.read_text(encoding="utf-8") if path.exists() else ""
    first, _, remaining = current.partition("\n")
    if not first:
        raise LookupError("empty")
    path.write_text(remaining, encoding="utf-8")
    return first
