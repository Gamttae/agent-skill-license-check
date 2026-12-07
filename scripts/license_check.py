# SPDX-License-Identifier: MIT
"""Check a repo's license setup.

Rules (exit 0 clean, 2 findings, 1 usage error):
  LC001 error    no LICENSE / LICENCE / COPYING file in the repo root
  LC002 error    LICENSE file present but its SPDX identifier cannot
                 be recognised
  LC003 warning  LICENSE file has no copyright line
  LC004 warning  pyproject.toml / package.json / Cargo.toml declares
                 a license that does not match the LICENSE file
  LC005 info     more than half of the source files have no license
                 header comment (only when the repo has >= 5)
  LC006 warning  LICENSE file is empty or under 20 bytes

Usage:
  license_check.py [dir] [--format json]
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

LICENSE_NAMES = ("LICENSE", "LICENCE", "COPYING")

# (SPDX id, distinctive phrases that must all appear). Order matters:
# LGPL before GPL (a real LGPL file contains the GPL text), BSD-3
# before BSD-2 (a BSD-3 file contains the BSD-2 phrases).
SPDX_PHRASES: list[tuple[str, list[str]]] = [
    ("LGPL-3.0", ["GNU LESSER GENERAL PUBLIC LICENSE", "Version 3"]),
    ("GPL-3.0", ["GNU GENERAL PUBLIC LICENSE", "Version 3"]),
    ("GPL-2.0", ["GNU GENERAL PUBLIC LICENSE", "Version 2"]),
    ("Apache-2.0", ["Apache License", "Version 2.0"]),
    ("MPL-2.0", ["Mozilla Public License Version 2.0"]),
    ("CC0-1.0", ["CC0 1.0 Universal"]),
    ("MIT", ["Permission is hereby granted, free of charge"]),
    ("ISC", ["Permission to use, copy, modify, and/or distribute"]),
    ("BSD-3-Clause", ["Redistribution and use in source and binary forms", "Neither the name"]),
    ("BSD-2-Clause", ["Redistribution and use in source and binary forms"]),
]
KNOWN_SPDX = {spdx for spdx, _ in SPDX_PHRASES}

SPDX_ID_RE = re.compile(
    r"SPDX-License-Identifier:\s*([A-Za-z0-9.+\-]+)", re.IGNORECASE
)
COPYRIGHT_RE = re.compile(r"Copyright\s*(\(c\)|©|\d{4})", re.IGNORECASE)
HEADER_RE = re.compile(r"(?i)(copyright|spdx-license-identifier|licensed under)")

SOURCE_EXTS = {".py", ".js", ".ts"}
SKIP_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "__pycache__",
    ".venv", "venv", ".tox", "dist", "build",
}


def detect_spdx(text: str) -> str | None:
    """Return the SPDX id the license text matches, or None."""
    match = SPDX_ID_RE.search(text)
    if match and match.group(1) in KNOWN_SPDX:
        return match.group(1)
    upper = text.upper()
    for spdx, phrases in SPDX_PHRASES:
        if all(phrase.upper() in upper for phrase in phrases):
            return spdx
    return None


def find_license_file(root: pathlib.Path) -> pathlib.Path | None:
    """The license file in the repo root, or None.

    Accepts LICENSE, LICENCE or COPYING, with or without an extension
    (LICENSE.md, LICENSE.txt). LICENSE wins over LICENCE over COPYING.
    """
    try:
        entries = [p for p in root.iterdir() if p.is_file()]
    except OSError:
        return None
    for base in LICENSE_NAMES:
        matches = sorted(
            p
            for p in entries
            if p.name.upper() == base or p.name.upper().startswith(base + ".")
        )
        if matches:
            return matches[0]
    return None


def _line_of(text: str, pattern: str) -> int | None:
    """1-based line number of the first regex match, or None."""
    match = re.search(pattern, text, re.MULTILINE)
    if match is None:
        return None
    return text[: match.start()].count("\n") + 1


def _declared_from_pyproject(root: pathlib.Path) -> tuple[str | None, int | None]:
    """Declared license from pyproject.toml, or (None, None).

    Uses tomllib when available. On Python 3.9/3.10 there is no
    tomllib, so the pyproject check is skipped gracefully.
    """
    try:
        import tomllib
    except ImportError:  # Python < 3.11
        return None, None
    path = root / "pyproject.toml"
    if not path.is_file():
        return None, None
    try:
        raw = path.read_text(errors="ignore")
        data = tomllib.loads(raw)
    except (OSError, ValueError):
        return None, None
    lic = data.get("project", {}).get("license")
    if isinstance(lic, str):
        declared = lic
    elif isinstance(lic, dict):
        declared = lic.get("text")
    else:
        declared = None
    if not isinstance(declared, str):
        return None, None
    return declared, _line_of(raw, r"(?m)^license\s*=")


def _declared_from_package_json(root: pathlib.Path) -> tuple[str | None, int | None]:
    path = root / "package.json"
    if not path.is_file():
        return None, None
    try:
        raw = path.read_text(errors="ignore")
        data = json.loads(raw)
    except (OSError, ValueError):
        return None, None
    lic = data.get("license")
    if isinstance(lic, str):
        declared = lic
    elif isinstance(lic, dict):
        declared = lic.get("type")
    else:
        declared = None
    if not isinstance(declared, str):
        return None, None
    return declared, _line_of(raw, r'(?m)"license"\s*:')


def _declared_from_cargo(root: pathlib.Path) -> tuple[str | None, int | None]:
    path = root / "Cargo.toml"
    if not path.is_file():
        return None, None
    try:
        raw = path.read_text(errors="ignore")
    except OSError:
        return None, None
    match = re.search(r'(?m)^\s*license\s*=\s*"([^"]+)"', raw)
    if match is None:
        return None, None
    return match.group(1), raw[: match.start()].count("\n") + 1


def _license_tokens(declared: str) -> list[str]:
    """Split "MIT OR Apache-2.0" into ["MIT", "Apache-2.0"]."""
    return [
        token.strip()
        for token in re.split(r"\s+(?:OR|AND|WITH)\s+|[/,]", declared)
        if token.strip()
    ]


def check_declared(root: pathlib.Path, spdx: str) -> list[dict]:
    """LC004: a declared license that does not match the LICENSE file."""
    findings: list[dict] = []
    for filename, declared, line in [
        ("pyproject.toml", *_declared_from_pyproject(root)),
        ("package.json", *_declared_from_package_json(root)),
        ("Cargo.toml", *_declared_from_cargo(root)),
    ]:
        if declared is None:
            continue
        if spdx not in _license_tokens(declared):
            findings.append(
                {
                    "path": filename,
                    "line": line,
                    "rule": "LC004",
                    "severity": "warning",
                    "message": (
                        f'declared license "{declared}" does not match '
                        f"LICENSE file ({spdx})"
                    ),
                }
            )
    return findings


def check_source_headers(root: pathlib.Path) -> list[dict]:
    """LC005: more than half of the source files have no license header."""
    files: list[pathlib.Path] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix not in SOURCE_EXTS:
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(root).parts):
            continue
        files.append(path)
    if len(files) < 5:
        return []
    missing = 0
    for path in files:
        try:
            head = "".join(path.read_text(errors="ignore").splitlines(True)[:5])
        except OSError:
            continue
        if not HEADER_RE.search(head):
            missing += 1
    if missing > len(files) / 2:
        return [
            {
                "path": str(root),
                "line": None,
                "rule": "LC005",
                "severity": "info",
                "message": (
                    f"{missing} of {len(files)} source files "
                    "have no license header"
                ),
            }
        ]
    return []


def check(root: pathlib.Path) -> list[dict]:
    """All findings for a repo root, in rule order."""
    findings: list[dict] = []
    license_file = find_license_file(root)
    spdx: str | None = None
    if license_file is None:
        findings.append(
            {
                "path": str(root),
                "line": None,
                "rule": "LC001",
                "severity": "error",
                "message": "no LICENSE, LICENCE or COPYING file in the repo root",
            }
        )
    else:
        try:
            data = license_file.read_bytes()
        except OSError:
            data = b""
        text = data.decode("utf-8", errors="ignore")
        spdx = detect_spdx(text)
        if spdx is None:
            findings.append(
                {
                    "path": license_file.name,
                    "line": None,
                    "rule": "LC002",
                    "severity": "error",
                    "message": "LICENSE file does not match a recognised SPDX license",
                }
            )
        if not COPYRIGHT_RE.search(text):
            findings.append(
                {
                    "path": license_file.name,
                    "line": None,
                    "rule": "LC003",
                    "severity": "warning",
                    "message": "LICENSE file has no copyright line",
                }
            )
        if len(data) < 20:
            findings.append(
                {
                    "path": license_file.name,
                    "line": None,
                    "rule": "LC006",
                    "severity": "warning",
                    "message": "LICENSE file is empty or under 20 bytes",
                }
            )
    if spdx is not None:
        findings.extend(check_declared(root, spdx))
    findings.extend(check_source_headers(root))
    return findings


class _Parser(argparse.ArgumentParser):
    """argparse exits 2 on usage errors; this skill uses 1."""

    def error(self, message: str) -> None:
        self.print_usage(sys.stderr)
        print(f"{self.prog}: error: {message}", file=sys.stderr)
        raise SystemExit(1)


def main(argv: list[str] | None = None) -> int:
    parser = _Parser(
        prog="license-check",
        description="Check a repo's license setup.",
    )
    parser.add_argument("path", nargs="?", default=".", help="repo directory")
    parser.add_argument(
        "--format", choices=["text", "json"], default="text",
        help="output format",
    )
    args = parser.parse_args(argv)
    root = pathlib.Path(args.path)
    if not root.is_dir():
        print(f"license-check: not a directory: {args.path}", file=sys.stderr)
        return 1

    findings = check(root)
    if args.format == "json":
        print(json.dumps({"ok": not findings, "findings": findings}, indent=2))
    elif findings:
        for finding in findings:
            location = finding["path"]
            if finding["line"] is not None:
                location = f"{location}:{finding['line']}"
            print(
                f"{location}: {finding['rule']} "
                f"{finding['severity']}: {finding['message']}"
            )
    else:
        print("License check passed.")
    return 2 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
