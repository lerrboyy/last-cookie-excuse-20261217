"""Last Cookie Excuse: write one funny excuse line to entry.txt.

Deterministic and dependency-free: the line is a constant, the output
directory comes from MAKEFUN_OUTPUT_DIR (default /output), and the
written bytes are read back and compared before exiting.
"""

import os
import shutil
import sys

LINE = (
    "In my defense, it was witness protection: "
    "that last Christmas cookie saw what happened to the other eleven."
)
MAX_CHARS = 120


def output_dir() -> str:
    return os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"


def clear_contents(path: str) -> None:
    """Remove everything inside path, but never path itself."""
    for name in os.listdir(path):
        target = os.path.join(path, name)
        if os.path.isdir(target) and not os.path.islink(target):
            shutil.rmtree(target)
        else:
            os.remove(target)


def gate_errors(line: str) -> list:
    """Every way the line could fail the sealed gate, checked up front."""
    errors = []
    if not 1 <= len(line) <= MAX_CHARS:
        errors.append(f"length {len(line)} outside 1..{MAX_CHARS}")
    if not line.strip():
        errors.append("line is only whitespace")
    if "\n" in line or "\r" in line:
        errors.append("line contains a newline; it must be one line")
    try:
        if line.encode("utf-8").decode("utf-8") != line:
            errors.append("line does not round-trip through UTF-8")
    except UnicodeEncodeError as exc:
        errors.append(f"line is not UTF-8 encodable: {exc}")
    return errors


def write_atomically(entry: str, payload: bytes) -> None:
    """Write via a temp file in the same directory, fsync, then replace,
    so a crash mid-write can never leave a truncated entry.txt behind."""
    tmp = entry + ".tmp"
    with open(tmp, "wb") as fh:
        fh.write(payload)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, entry)
    dir_fd = os.open(os.path.dirname(entry) or ".", os.O_RDONLY)
    try:
        os.fsync(dir_fd)
    finally:
        os.close(dir_fd)


def main() -> int:
    errors = gate_errors(LINE)
    if errors:
        for error in errors:
            print(f"gate check failed: {error}", file=sys.stderr)
        return 1
    payload = LINE.encode("utf-8")

    out = output_dir()
    os.makedirs(out, exist_ok=True)
    clear_contents(out)

    entry = os.path.join(out, "entry.txt")
    write_atomically(entry, payload)

    with open(entry, "rb") as fh:
        written = fh.read()
    if written != payload:
        print("read-back mismatch: entry.txt bytes differ", file=sys.stderr)
        return 1
    if sorted(os.listdir(out)) != ["entry.txt"]:
        print("output dir holds more than entry.txt", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
