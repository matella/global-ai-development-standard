# Installation

## Requirements

- Python 3.15 or newer for the included scripts (the most recent Python release, supported until October 2031).
- Git repository with a clean understanding of existing local changes.
- Write access to the target repository.

## Install

Preview, then install:

```bash
python scripts/install.py /path/to/target-repository --dry-run
python scripts/install.py /path/to/target-repository
```

| Kit source | Installed path | Owner |
|---|---|---|
| `AGENTS.md` | `AGENTS.md` | GADS |
| `CLAUDE.md` | `CLAUDE.md` (imports `@AGENTS.md` and `@gads/PROJECT.md`) | GADS |
| `standard/`, `agents/`, `templates/` | `gads/standard/`, `gads/agents/`, `gads/templates/` | GADS |
| `agents/<role>.md` | `.claude/agents/gads-<role>.md` (rendered subagent) | GADS |
| `adapters/claude-code/settings.json` | `.claude/settings.json` (only when absent) | GADS |
| `adapters/claude-code/hooks/guard_bash.py` | `gads/hooks/guard_bash.py` | GADS |
| `templates/PROJECT.md` | `gads/PROJECT.md` | Project |

With `--gemini`, the installer also writes the Gemini CLI adapter: `GEMINI.md`, `.gemini/agents/gads-<role>.md`, `.gemini/settings.json` (only when absent), and `gads/hooks/guard_gemini.py`. The choice is recorded in `gads/install.json`, so `--upgrade` keeps the adapter; add it to an existing installation with `--upgrade --gemini`. See [Gemini CLI adapter](../adapters/gemini-cli/README.md).

With `--antigravity`, the installer writes the Antigravity adapter: `.agents/agents/gads-<role>.md`, `.agents/hooks.json` (only when absent), and `gads/hooks/guard_antigravity.py`. It is recorded and kept on upgrade the same way, and can be combined with `--gemini`. See [Antigravity adapter](../adapters/antigravity/README.md).

Markdown references to `standard/`, `agents/`, and `templates/` are rewritten to their `gads/` paths.

The installer records the version and the SHA-256 of every file it writes in `gads/install.json`. Commit that file with the others. Hashes treat CRLF as LF, so a Windows checkout with `core.autocrlf=true` still counts as unmodified.

Existing files block the install unless `--force` is supplied. With `--force`, each differing file is first renamed to `<name>.gads-backup-<timestamp>`. An existing `.claude/settings.json`, `.gemini/settings.json`, or `.agents/hooks.json` is never replaced; merge its entries by hand (see the [Claude Code](../adapters/claude-code/README.md), [Gemini CLI](../adapters/gemini-cli/README.md), and [Antigravity](../adapters/antigravity/README.md) adapters).

Verify the result:

```bash
python scripts/repo_audit.py /path/to/target-repository
```

## Project-specific rules

Write project rules in `gads/PROJECT.md`, not in the GADS-managed files. The installer creates it once and never overwrites or removes it. Claude Code imports it through `CLAUDE.md` and Gemini CLI through `GEMINI.md`; `AGENTS.md` names it for other agents.

## Upgrade

Check out the new kit version (a pinned tag), then:

```bash
python scripts/install.py /path/to/target-repository --upgrade --dry-run
python scripts/install.py /path/to/target-repository --upgrade
```

The upgrade compares each file with the hash recorded at install time:

- unmodified files are replaced with the new version;
- locally modified files are kept, and the new version is written beside them as `<name>.gads-new` for a manual merge;
- unmodified files that the new version no longer ships are removed.

`gads/PROJECT.md` is never touched. Review the diff before committing.

## Manual installation

Follow the table above, rewrite the references, and adapt project-specific rules in `gads/PROJECT.md`. Without `gads/install.json`, the upgrade and uninstall commands are unavailable.

## Uninstall

```bash
python scripts/uninstall.py /path/to/target-repository --dry-run
python scripts/uninstall.py /path/to/target-repository
```

The uninstaller removes only the files listed in `gads/install.json`. It checks every file first. If any file changed since install, it removes nothing unless `--force` is supplied. `--force` also removes those local edits, so back them up first. `gads/PROJECT.md`, a `.claude/settings.json`, `.gemini/settings.json`, or `.agents/hooks.json` edited by the project (even with `--force`), backups, and `.gads-new` files are kept.
