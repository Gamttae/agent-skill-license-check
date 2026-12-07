# agent-skill-license-check

A portable agent skill for checking a repo's license setup: the
license file exists, it is a license anyone recognises, it names
a copyright holder, the manifests agree with it, and the source
files carry a header. It works in Claude Code, Codex, and Gemini
CLI as a skill, and in ChatGPT or Gemini chat as a pasted playbook.

A repo without a license is not open source -- it is all rights
reserved, and nobody may legally use it. A repo with a license
file that disagrees with what `pyproject.toml` declares is a
lawsuit waiting for a reader.

## Install

```bash
git clone https://github.com/Gamttae/agent-skill-license-check.git
```

Then copy the directory into your agent's skills folder (same `SKILL.md`
format works in all of them):

| Tool | Skills folder |
| --- | --- |
| Claude Code | `~/.claude/skills/license-check` |
| Codex | `~/.codex/skills/license-check` |
| Gemini CLI | `~/.gemini/skills/license-check` |
| ChatGPT / Gemini chat | paste `SKILL.md` into a Custom GPT's or Gem's instructions, or attach it and say "follow this skill" |

`SKILL.md` at the repo root is the skill; `scripts/` holds its tool.

## Use the script directly

No Claude needed — the script is plain Python 3.9+, zero dependencies.

```bash
python scripts/license_check.py
python scripts/license_check.py /path/to/repo
python scripts/license_check.py . --format json
```

Exit codes: `0` clean, `2` findings, `1` usage error.

## The six rules

| Rule | Severity | Meaning |
| --- | --- | --- |
| LC001 | error | No `LICENSE` / `LICENCE` / `COPYING` file in the repo root |
| LC002 | error | LICENSE file present but its SPDX identifier cannot be recognised |
| LC003 | warning | LICENSE file has no copyright line |
| LC004 | warning | `pyproject.toml` / `package.json` / `Cargo.toml` declares a license that does not match the LICENSE file |
| LC005 | info | More than half of the source files (`.py` / `.js` / `.ts`) have no license header comment (only when the repo has 5 or more) |
| LC006 | warning | LICENSE file is empty or under 20 bytes |

Recognised SPDX ids: MIT, Apache-2.0, BSD-2-Clause, BSD-3-Clause,
GPL-2.0, GPL-3.0, LGPL-3.0, MPL-2.0, ISC, CC0-1.0 -- matched by
their distinctive text, or by an `SPDX-License-Identifier:` line.
An `OR` expression such as `MIT OR Apache-2.0` in a manifest
matches when the file's license is one of the listed ids.
On Python 3.9/3.10 there is no `tomllib`, so the `pyproject.toml`
part of LC004 is skipped gracefully.

## Example

A demo repo with an MIT `LICENSE` that has no copyright line,
and a `pyproject.toml` declaring `Apache-2.0`:

```bash
$ python3 scripts/license_check.py /tmp/license-demo
LICENSE: LC003 warning: LICENSE file has no copyright line
pyproject.toml:4: LC004 warning: declared license "Apache-2.0" does not match LICENSE file (MIT)
$ echo $?
2
```

Add the copyright line to `LICENSE` and change the declared
license to `MIT`:

```bash
$ python3 scripts/license_check.py /tmp/license-demo
License check passed.
$ echo $?
0
```

## Development

Tests need pytest (`pip install pytest`); `python -m unittest` finds
0 tests because the suite is plain test functions, not unittest.TestCase classes.

```bash
python -m pytest          # 46 tests
```

## License

MIT
