# SPDX-License-Identifier: MIT
"""Tests for license-check: SPDX detection, every rule, CLI, JSON."""

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from license_check import check, detect_spdx  # noqa: E402

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"

MIT_TEXT = """MIT License

Copyright (c) 2026 Example

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:
"""

APACHE_TEXT = """Apache License
Version 2.0, January 2004
http://www.apache.org/licenses/

Copyright 2026 Example

TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION
"""

BSD_2_TEXT = """BSD 2-Clause License

Copyright (c) 2026 Example
All rights reserved.

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are met:

1. Redistributions of source code must retain the above copyright notice,
   this list of conditions and the following disclaimer.
2. Redistributions in binary form must reproduce the above copyright notice,
   this list of conditions and the following disclaimer in the documentation
   and/or other materials provided with the distribution.
"""

BSD_3_TEXT = BSD_2_TEXT + """
3. Neither the name of the copyright holder nor the names of its
   contributors may be used to endorse or promote products derived from
   this software without specific prior written permission.
"""

GPL_2_TEXT = """GNU GENERAL PUBLIC LICENSE
Version 2, June 1991

Copyright (C) 1989, 1991 Free Software Foundation, Inc.
"""

GPL_3_TEXT = """GNU GENERAL PUBLIC LICENSE
Version 3, 29 June 2007

Copyright (C) 2007 Free Software Foundation, Inc.
"""

LGPL_3_TEXT = """GNU LESSER GENERAL PUBLIC LICENSE
Version 3, 29 June 2007

Copyright (C) 2007 Free Software Foundation, Inc.
"""

MPL_2_TEXT = """Mozilla Public License Version 2.0
==================================

1. Definitions

Copyright (c) 2026 Example
"""

ISC_TEXT = """ISC License

Copyright (c) 2026 Example

Permission to use, copy, modify, and/or distribute this software for any
purpose with or without fee is hereby granted, provided that the above
copyright notice and this permission notice appear in all copies.
"""

CC0_TEXT = """CC0 1.0 Universal

Copyright (c) 2026 Example

The person who associated a work with this deed has dedicated the work to
the public domain by waiving all of their rights to the work worldwide
under copyright law, including all related and neighboring rights, to the
extent allowed by law.
"""

SPDX_TEXTS = [
    ("MIT", MIT_TEXT),
    ("Apache-2.0", APACHE_TEXT),
    ("BSD-2-Clause", BSD_2_TEXT),
    ("BSD-3-Clause", BSD_3_TEXT),
    ("GPL-2.0", GPL_2_TEXT),
    ("GPL-3.0", GPL_3_TEXT),
    ("LGPL-3.0", LGPL_3_TEXT),
    ("MPL-2.0", MPL_2_TEXT),
    ("ISC", ISC_TEXT),
    ("CC0-1.0", CC0_TEXT),
]


def rules(findings):
    return [f["rule"] for f in findings]


def make_repo(tmp_path, license_text=MIT_TEXT, license_name="LICENSE"):
    if license_text is not None:
        (tmp_path / license_name).write_text(license_text)
    return tmp_path


def write_sources(tmp_path, count, with_header):
    for i in range(count):
        header = "# Copyright (c) 2026 Example\n" if i < with_header else ""
        (tmp_path / f"mod{i}.py").write_text(header + "x = 1\n")


# --- SPDX detection ---


def test_detect_mit():
    assert detect_spdx(MIT_TEXT) == "MIT"


def test_detect_apache():
    assert detect_spdx(APACHE_TEXT) == "Apache-2.0"


def test_detect_bsd_2():
    assert detect_spdx(BSD_2_TEXT) == "BSD-2-Clause"


def test_detect_bsd_3():
    assert detect_spdx(BSD_3_TEXT) == "BSD-3-Clause"


def test_detect_gpl_2():
    assert detect_spdx(GPL_2_TEXT) == "GPL-2.0"


def test_detect_gpl_3():
    assert detect_spdx(GPL_3_TEXT) == "GPL-3.0"


def test_detect_lgpl_3():
    assert detect_spdx(LGPL_3_TEXT) == "LGPL-3.0"


def test_detect_mpl_2():
    assert detect_spdx(MPL_2_TEXT) == "MPL-2.0"


def test_detect_isc():
    assert detect_spdx(ISC_TEXT) == "ISC"


def test_detect_cc0():
    assert detect_spdx(CC0_TEXT) == "CC0-1.0"


def test_detect_spdx_identifier_line():
    assert detect_spdx("My project.\n\nSPDX-License-Identifier: MIT\n") == "MIT"


def test_detect_unknown_returns_none():
    assert detect_spdx("Some made-up license nobody recognises.\n") is None


# --- LC001: missing license file ---


def test_lc001_missing_license(tmp_path):
    assert rules(check(tmp_path)) == ["LC001"]


def test_lc001_licence_spelling_accepted(tmp_path):
    make_repo(tmp_path, license_name="LICENCE")
    assert "LC001" not in rules(check(tmp_path))


def test_lc001_copying_accepted(tmp_path):
    make_repo(tmp_path, license_name="COPYING")
    assert "LC001" not in rules(check(tmp_path))


def test_lc001_license_md_accepted(tmp_path):
    make_repo(tmp_path, license_name="LICENSE.md")
    assert "LC001" not in rules(check(tmp_path))


def test_lc001_skips_lc004_without_spdx(tmp_path):
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "demo"\nlicense = "Apache-2.0"\n'
    )
    assert rules(check(tmp_path)) == ["LC001"]


# --- LC002: unrecognised license ---


def test_lc002_unrecognised_license(tmp_path):
    make_repo(tmp_path, license_text="Copyright (c) 2026 Example\n\nDo what you want.\n")
    assert rules(check(tmp_path)) == ["LC002"]


def test_lc002_not_raised_for_known_license(tmp_path):
    make_repo(tmp_path)
    assert "LC002" not in rules(check(tmp_path))


# --- LC003: no copyright line ---


def test_lc003_no_copyright_line(tmp_path):
    text = MIT_TEXT.replace("Copyright (c) 2026 Example\n\n", "")
    make_repo(tmp_path, license_text=text)
    assert rules(check(tmp_path)) == ["LC003"]


def test_lc003_copyright_symbol_accepted(tmp_path):
    text = MIT_TEXT.replace("Copyright (c)", "Copyright ©")
    make_repo(tmp_path, license_text=text)
    assert "LC003" not in rules(check(tmp_path))


def test_lc003_bare_year_accepted(tmp_path):
    text = MIT_TEXT.replace("Copyright (c) 2026 Example", "Copyright 2026 Example")
    make_repo(tmp_path, license_text=text)
    assert "LC003" not in rules(check(tmp_path))


# --- LC004: declared license mismatch ---


def test_lc004_pyproject_mismatch(tmp_path):
    make_repo(tmp_path)
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "demo"\nlicense = "Apache-2.0"\n'
    )
    findings = check(tmp_path)
    assert rules(findings) == ["LC004"]
    assert findings[0]["path"] == "pyproject.toml"
    assert findings[0]["line"] == 3


def test_lc004_pyproject_match(tmp_path):
    make_repo(tmp_path)
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "demo"\nlicense = "MIT"\n'
    )
    assert check(tmp_path) == []


def test_lc004_pyproject_dict_license(tmp_path):
    make_repo(tmp_path)
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "demo"\nlicense = {text = "Apache-2.0"}\n'
    )
    assert rules(check(tmp_path)) == ["LC004"]


def test_lc004_or_expression_match(tmp_path):
    make_repo(tmp_path)
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "demo"\nlicense = "MIT OR Apache-2.0"\n'
    )
    assert check(tmp_path) == []


def test_lc004_package_json_mismatch(tmp_path):
    make_repo(tmp_path)
    (tmp_path / "package.json").write_text(
        '{\n  "name": "demo",\n  "license": "Apache-2.0"\n}\n'
    )
    findings = check(tmp_path)
    assert rules(findings) == ["LC004"]
    assert findings[0]["path"] == "package.json"
    assert findings[0]["line"] == 3


def test_lc004_package_json_match(tmp_path):
    make_repo(tmp_path)
    (tmp_path / "package.json").write_text('{"name": "demo", "license": "MIT"}\n')
    assert check(tmp_path) == []


def test_lc004_cargo_mismatch(tmp_path):
    make_repo(tmp_path)
    (tmp_path / "Cargo.toml").write_text(
        '[package]\nname = "demo"\nlicense = "Apache-2.0"\n'
    )
    findings = check(tmp_path)
    assert rules(findings) == ["LC004"]
    assert findings[0]["path"] == "Cargo.toml"
    assert findings[0]["line"] == 3


def test_lc004_cargo_match(tmp_path):
    make_repo(tmp_path)
    (tmp_path / "Cargo.toml").write_text('[package]\nname = "demo"\nlicense = "MIT"\n')
    assert check(tmp_path) == []


# --- LC005: source file headers ---


def test_lc005_majority_missing_headers(tmp_path):
    make_repo(tmp_path)
    write_sources(tmp_path, count=6, with_header=2)
    findings = check(tmp_path)
    assert rules(findings) == ["LC005"]
    assert findings[0]["severity"] == "info"
    assert "4 of 6" in findings[0]["message"]


def test_lc005_exactly_half_missing_is_ok(tmp_path):
    make_repo(tmp_path)
    write_sources(tmp_path, count=6, with_header=3)
    assert "LC005" not in rules(check(tmp_path))


def test_lc005_minority_missing_is_ok(tmp_path):
    make_repo(tmp_path)
    write_sources(tmp_path, count=6, with_header=5)
    assert "LC005" not in rules(check(tmp_path))


def test_lc005_fewer_than_five_files_skipped(tmp_path):
    make_repo(tmp_path)
    write_sources(tmp_path, count=4, with_header=0)
    assert "LC005" not in rules(check(tmp_path))


def test_lc005_spdx_header_counts(tmp_path):
    make_repo(tmp_path)
    for i in range(5):
        (tmp_path / f"mod{i}.py").write_text("# SPDX-License-Identifier: MIT\nx = 1\n")
    assert "LC005" not in rules(check(tmp_path))


# --- LC006: empty or tiny license ---


def test_lc006_empty_license(tmp_path):
    make_repo(tmp_path, license_text="")
    findings = check(tmp_path)
    assert "LC002" in rules(findings)  # empty text matches no SPDX id
    assert "LC006" in rules(findings)
    assert "LC003" in rules(findings)


def test_lc006_tiny_license(tmp_path):
    make_repo(tmp_path, license_text="MIT\n")
    assert "LC006" in rules(check(tmp_path))


def test_lc006_20_bytes_is_ok(tmp_path):
    # 20 bytes of MIT text: recognisable, and not under the limit.
    text = "Permission is hereby granted, free of charge, to any person"
    assert len(text.encode()) >= 20
    make_repo(tmp_path, license_text=text)
    assert "LC006" not in rules(check(tmp_path))


# --- clean repo ---


def test_check_clean_repo(tmp_path):
    make_repo(tmp_path)
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "demo"\nlicense = "MIT"\n'
    )
    write_sources(tmp_path, count=5, with_header=5)
    assert check(tmp_path) == []


# --- CLI ---


def run_cli(*args):
    return subprocess.run(
        [sys.executable, str(SCRIPTS / "license_check.py"), *args],
        capture_output=True,
        text=True,
    )


def test_cli_clean_exits_zero(tmp_path):
    make_repo(tmp_path)
    result = run_cli(str(tmp_path))
    assert result.returncode == 0
    assert result.stdout.strip() == "License check passed."


def test_cli_findings_exit_two(tmp_path):
    result = run_cli(str(tmp_path))
    assert result.returncode == 2
    assert "LC001" in result.stdout
    assert "error" in result.stdout


def test_cli_text_format_path_line(tmp_path):
    make_repo(tmp_path)
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "demo"\nlicense = "Apache-2.0"\n'
    )
    result = run_cli(str(tmp_path))
    assert result.returncode == 2
    assert 'pyproject.toml:3: LC004 warning: declared license "Apache-2.0"' in result.stdout


def test_cli_json_output(tmp_path):
    result = run_cli(str(tmp_path), "--format", "json")
    assert result.returncode == 2
    data = json.loads(result.stdout)
    assert data["ok"] is False
    assert data["findings"][0]["rule"] == "LC001"
    assert data["findings"][0]["severity"] == "error"
    assert data["findings"][0]["line"] is None


def test_cli_json_clean(tmp_path):
    make_repo(tmp_path)
    result = run_cli(str(tmp_path), "--format", "json")
    assert result.returncode == 0
    assert json.loads(result.stdout) == {"ok": True, "findings": []}


def test_cli_missing_dir_exits_one(tmp_path):
    result = run_cli(str(tmp_path / "nope"))
    assert result.returncode == 1
    assert "not a directory" in result.stderr


def test_cli_bad_format_exits_one(tmp_path):
    result = run_cli(str(tmp_path), "--format", "yaml")
    assert result.returncode == 1
