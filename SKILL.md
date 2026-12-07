---
name: license-check
description: Check a repo's license setup -- license file present and recognisable, copyright line, declared license matches, source headers. Works in Claude Code, Codex, and Gemini CLI as a skill, and in ChatGPT or Gemini chat as a pasted playbook. Use before publishing a repo, before a first release, or when a dependency audit flags a license.
---

# License check

A repo without a license is not open source -- it is all rights
reserved, and nobody may legally use it. A repo with a license
file that disagrees with what `pyproject.toml` declares is a
lawsuit waiting for a reader. This skill checks the whole setup
in one run: the file exists, it is a license anyone recognises,
it names a copyright holder, the manifests agree with it, and
the source files carry a header.

## When to use it

- Before publishing a repo or making it public.
- Before a first release or a version tag.
- When a dependency audit flags a license.
- When a license file was copied in from somewhere else.
- When a new contributor asks "what license is this under?"

## How it works

### 1. Check the repo

```bash
python scripts/license_check.py
python scripts/license_check.py /path/to/repo
python scripts/license_check.py . --format json
```

Exit codes: `0` clean, `2` findings, `1` usage error.
`--format json` prints
`{"ok": false, "findings": [{"path": ..., "line": ..., "rule": ..., "severity": ..., "message": ...}]}`.
Run it in CI: an unlicensed repo should fail the build, not
ship quietly.

Findings print as `path:line: RULE severity: message` where a
line applies, otherwise `path: RULE severity: message`:

```text
LICENSE: LC003 warning: LICENSE file has no copyright line
pyproject.toml:4: LC004 warning: declared license "Apache-2.0" does not match LICENSE file (MIT)
```

### 2. Fix the license file first

LC001 and LC002 are errors: without a recognisable license
file, nothing else can be checked. Add the full text of the
license you mean -- MIT, Apache-2.0, BSD, GPL, LGPL, MPL-2.0,
ISC or CC0-1.0 -- in `LICENSE` at the repo root, with a
copyright line naming the holder. Do not write a one-line
"this is MIT" file: a license nobody can read is a license
nobody can rely on.

### 3. Make the manifests agree

LC004 means `pyproject.toml`, `package.json` or `Cargo.toml`
declares a different license from the file. Change the
declaration to match the file, not the other way round -- the
file is the license; the manifest is a claim about it. An
`OR` expression such as `MIT OR Apache-2.0` matches when the
file's license is one of the listed ids.

### 4. Add headers where most files lack them

LC005 fires when more than half of the `.py` / `.js` / `.ts`
files (in a repo with at least five) have no license header.
Add a one-line header to each source file, for example:

```python
# SPDX-License-Identifier: MIT
```

One line per file is enough. It is what scanners look for,
and it survives the file being copied out of the repo.

## The five license questions

Answer these before publishing a repo:

1. Is there a license file in the root? (Run the check -- LC001.)
2. Is it a license anyone recognises? (LC002 -- full text, not a summary.)
3. Does it name a copyright holder? (LC003.)
4. Do the manifests say the same thing? (LC004 -- file wins, manifest follows.)
5. Would a copied-out source file still say what license it is under? (LC005.)

## Rules

- The license file lives in the repo root: `LICENSE`, `LICENCE`
  or `COPYING`, with or without an extension.
- The file must match a recognised SPDX id: MIT, Apache-2.0,
  BSD-2-Clause, BSD-3-Clause, GPL-2.0, GPL-3.0, LGPL-3.0,
  MPL-2.0, ISC, CC0-1.0 -- by distinctive text, or by an
  `SPDX-License-Identifier:` line.
- The file must carry a copyright line and be at least 20 bytes.
- The declared license in every manifest must match the file.
- Source headers are a one-line `SPDX-License-Identifier`, not
  a pasted copy of the whole license.
- Never guess a license from a filename. `LICENSE` containing
  "do what you want" is not a license.

## Scripts

- `scripts/license_check.py` -- stdlib-only checker, `[dir]`
  argument (default `.`), `--format json`, exit `0`/`2`/`1`.

Runs on Python 3.9+ with no dependencies. On Python 3.9/3.10
there is no `tomllib`, so the `pyproject.toml` part of LC004
is skipped gracefully. Tests live in `tests/` and use pytest.

## Using this skill outside Claude Code

The skill is plain Markdown plus one standalone script, so it works
anywhere:

- **Claude Code:** copy this directory to `~/.claude/skills/license-check/`
- **Codex:** copy it to `~/.codex/skills/license-check/`
- **Gemini CLI:** copy it to `~/.gemini/skills/license-check/`
- **ChatGPT / Gemini chat:** paste this file into a Custom GPT's or a
  Gem's instructions (or attach it and say "follow this skill"), then
  run the script in a terminal.
