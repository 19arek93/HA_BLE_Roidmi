#!/usr/bin/env python3
"""Check files for sensitive or personal data before they are published.

The check scans tracked files or the staged snapshot for real Bluetooth MAC
addresses, IPv4 addresses, email addresses, local filesystem paths and common
secret formats. It reports only the file, line and rule name so that CI logs do
not repeat the sensitive value.

Usage:
    python tools/check_privacy.py
    python tools/check_privacy.py --staged
"""

from __future__ import annotations

import argparse
import hashlib
import re
import subprocess
import sys
from collections.abc import Iterable, Sequence
from pathlib import Path

ALLOWED_MACS = frozenset(
    {
        "aa:bb:cc:dd:ee:ff",
        "00:11:22:33:44:55",
        "ff:ff:ff:ff:ff:ff",
    }
)
ALLOWED_EMAILS = frozenset(
    {
        "19arek93@users.noreply.github.com",
        "noreply@github.com",
    }
)
ALLOWED_IPS = frozenset({"0.0.0.0", "127.0.0.1"})
BLOCKED_TOKEN_HASHES = frozenset(
    {
        "d2a71456b49ce833ab82f2f64566c815f18e1e4c7a2a58537f876816744ea972",
    }
)
WORD_PATTERN = re.compile(r"[A-Za-z0-9._-]+")

RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "mac-address",
        re.compile(r"(?i)\b(?:[0-9a-f]{2}[:-]){5}[0-9a-f]{2}\b"),
    ),
    (
        "ipv4-address",
        re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"),
    ),
    (
        "email-address",
        re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
    ),
    (
        "local-path",
        re.compile(
            r"(?i)(?:\b[a-z]:\\(?:users|home|opencode|homelab)\b"
            r"|/home/[a-z0-9._-]+/"
            r"|/users/[a-z0-9._-]+/)"
        ),
    ),
    (
        "github-token",
        re.compile(
            r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b"
        ),
    ),
    (
        "aws-access-key",
        re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    ),
    (
        "google-api-key",
        re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"),
    ),
    (
        "slack-token",
        re.compile(r"\bxox[baprs]-[0-9A-Za-z-]{10,}\b"),
    ),
    (
        "private-key",
        re.compile(r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----"),
    ),
    (
        "bearer-token",
        re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]{16,}"),
    ),
    (
        "credential-assignment",
        re.compile(
            r"(?i)\b(?:password|passwd|secret|api[_-]?key|access[_-]?token"
            r"|auth[_-]?token|client[_-]?secret|private[_-]?key)\b"
            r"\s*[:=]\s*[\"'][^\"'\s]{6,}[\"']"
        ),
    ),
)

Violation = tuple[str, int, str]


def _git(root: Path, *args: str) -> bytes:
    return subprocess.check_output(
        ["git", "-C", str(root), *args],
        stderr=subprocess.DEVNULL,
    )


def _repo_root() -> Path:
    output = _git(Path.cwd(), "rev-parse", "--show-toplevel")
    return Path(output.decode("utf-8").strip())


def _is_allowed(rule: str, value: str) -> bool:
    lowered = value.lower()
    if rule == "mac-address":
        return lowered in ALLOWED_MACS
    if rule == "ipv4-address":
        if lowered in ALLOWED_IPS:
            return True
        return any(int(part) > 255 for part in lowered.split("."))
    if rule == "email-address":
        return lowered in ALLOWED_EMAILS
    return False


def _scan_text(path: str, text: str) -> Iterable[Violation]:
    seen: set[tuple[int, str]] = set()
    for line_number, line in enumerate(text.splitlines(), start=1):
        for rule, pattern in RULES:
            for match in pattern.finditer(line):
                if _is_allowed(rule, match.group(0)):
                    continue
                key = (line_number, rule)
                if key not in seen:
                    seen.add(key)
                    yield path, line_number, rule
        for word in WORD_PATTERN.findall(line):
            digest = hashlib.sha256(word.lower().encode("utf-8")).hexdigest()
            if digest in BLOCKED_TOKEN_HASHES:
                key = (line_number, "personal-identifier")
                if key not in seen:
                    seen.add(key)
                    yield path, line_number, "personal-identifier"


def _scan_bytes(path: str, data: bytes) -> Iterable[Violation]:
    if b"\x00" in data:
        return
    yield from _scan_text(path, data.decode("utf-8", errors="ignore"))


def _tracked_paths(root: Path) -> list[str]:
    raw = _git(root, "ls-files", "-z")
    return [
        item.decode("utf-8", errors="surrogateescape")
        for item in raw.split(b"\x00")
        if item
    ]


def _staged_paths(root: Path) -> list[str]:
    raw = _git(root, "diff", "--cached", "--name-only", "-z", "--diff-filter=ACMR")
    return [
        item.decode("utf-8", errors="surrogateescape")
        for item in raw.split(b"\x00")
        if item
    ]


def _scan_working_tree(root: Path) -> int:
    violations: list[Violation] = []
    paths = _tracked_paths(root)
    for path in paths:
        file_path = root / path
        if not file_path.is_file():
            continue
        violations.extend(_scan_bytes(path, file_path.read_bytes()))
    return _report(violations, len(paths))


def _scan_staged(root: Path) -> int:
    violations: list[Violation] = []
    paths = _staged_paths(root)
    for path in paths:
        data = _git(root, "show", f":{path}")
        violations.extend(_scan_bytes(path, data))
    return _report(violations, len(paths))


def _report(violations: list[Violation], file_count: int) -> int:
    for path, line_number, rule in violations:
        print(f"{path}:{line_number}: [{rule}] sensitive data pattern found")
    if violations:
        print(
            f"\nPrivacy check failed: {len(violations)} issue(s) in {file_count} file(s). "
            "Replace the value with an example placeholder or remove it."
        )
        return 1
    print(f"Privacy check passed ({file_count} file(s) scanned).")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--staged",
        action="store_true",
        help="scan the staged snapshot instead of tracked working-tree files",
    )
    args = parser.parse_args(argv)
    root = _repo_root()
    if args.staged:
        return _scan_staged(root)
    return _scan_working_tree(root)


if __name__ == "__main__":
    sys.exit(main())
