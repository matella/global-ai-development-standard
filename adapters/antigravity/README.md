# Antigravity adapter

**Status: unit-tested; not yet validated with a live Antigravity runtime.** See
[Validation](#validation) before relying on the guard.

Use this adapter with Google Antigravity: the desktop app and the Antigravity CLI (`agy`). Since
18 June 2026, Google AI Pro and Ultra subscribers use the Antigravity CLI instead of Gemini CLI;
the [Gemini CLI adapter](../gemini-cli/README.md) is for Gemini CLI with a paid API key or an
enterprise licence.

The adapter is opt-in. Install it with `--antigravity`; later upgrades keep it, because the installer
records it in `gads/install.json`:

```bash
python scripts/install.py /path/to/target-repository --antigravity
# or, on an existing installation:
python scripts/install.py /path/to/target-repository --upgrade --antigravity
```

The installer derives these files from the portable kit. Do not edit the installed copies; change the
kit and run `install.py --upgrade`.

| Installed path | Source | Purpose |
|---|---|---|
| `.agents/agents/gads-<role>.md` | `agents/<role>.md` | Custom subagents rendered from the canonical roles |
| `.agents/hooks.json` | `adapters/antigravity/hooks.json` | `PreToolUse` guard hook |
| `gads/hooks/guard_antigravity.py` | `adapters/antigravity/hooks/guard_antigravity.py` | Hook entry point for Antigravity |
| `gads/hooks/guard_bash.py` | `adapters/claude-code/hooks/guard_bash.py` | Shared R3/R4 rules, also used by Claude Code |

## Instructions

Antigravity reads `AGENTS.md` (and `GEMINI.md`) from the workspace, so the adapter adds no entry
file. `AGENTS.md` tells the agent to open `gads/PROJECT.md`. If the Gemini CLI adapter is installed
too, Antigravity also loads its `GEMINI.md`, which imports `AGENTS.md` a second time; the rules are the
same, only repeated.

## Subagents

Antigravity grants a custom subagent no tools unless they are listed, and warns that an unknown tool
name can make a subagent hang. The adapter therefore lists only tool names from Antigravity's
documentation:

| `access` | Antigravity `tools` |
|---|---|
| `read-only` | `read_file`, `run_command`, `send_message` |
| `read-write` | `read_file`, `edit_file`, `write_file`, `run_command`, `send_message` |

`run_command` stays available to read-only roles so they can run `git diff` and tests; the role text
forbids edits. Other fields (`model`, `commandExecutionPolicy`, `subagent`, `mainAgent`) keep
Antigravity's defaults; the command policy default is `sandbox`. Descriptions are written as JSON
strings, which are valid YAML.

## Settings and guard hook

- The hook uses the same rules as the Claude Code guard: `guard_antigravity.py` imports `decide` and
  the secrets-file pattern from `guard_bash.py`. Fix or extend a rule once, in `guard_bash.py`.
- Commands the Claude Code guard asks about get **`force_ask`**: Antigravity prompts the user every
  time, even when "Always Allow" is set for that command. Recursive deletion of `/` or `~` gets
  `deny`.
- `read_file` is denied when any argument names a secrets file: `.env` and `.env.*` (but not
  `.env.example`), `*.pem`, `*.key`, and SSH private keys. Every string argument is checked, so the
  rule still holds if a version renames `Path`. Other search tools are not covered.
- The matcher is anchored, `^(run_command|read_file)$`, so tools whose names contain those words are
  not affected.
- The hook fails closed without relying on exit codes, which the Antigravity documentation does not
  describe: the launcher prints a `deny` decision itself when it cannot find
  `gads/hooks/guard_antigravity.py`, finds no Python 3 among `python3`, `python`, and `py -3`, or the
  guard fails. An event the guard cannot parse is denied.
- The launcher finds the repository root with `git rev-parse --show-toplevel`, falling back to the
  current directory, because the documentation names no project-directory variable for hooks.
- `.agents/hooks.json` is created only when absent. If the project already has one, the installer
  skips it, even with `--force`, and prints a warning that the guard is not active. Merge the
  `gads-guard` entry by hand. `repo_audit.py` warns until the hook is wired. Hooks in
  `~/.gemini/antigravity-cli/settings.json` are not loaded by Antigravity, so do not put it there.
- Pattern matching is a safety net, not a security boundary. Keep branch protection, required
  reviews, and least-privilege credentials in place.

## Validation

Covered by `tests/test_antigravity_adapter.py`: guard decisions for shell commands and file reads, the
hook launcher from the repository root and a subfolder, without Python, and with missing guard files,
the anchored matcher, opt-in installation alongside the Gemini CLI adapter, upgrade, audit, and
uninstall.

Formats follow the Antigravity documentation (hooks, custom subagents, Gemini CLI migration) as read
on 2026-12-05. Not validated against a live session: the hook's working directory, how the
`force_ask` prompt appears, whether workspace hooks need trusting first, subagent discovery and tool
names, and Windows. Before relying on the guard, run `agy` in a throwaway repository and confirm that
`git push --force` prompts and reading `.env` is blocked, as in
[pilot/PILOT_CHECKLIST.md](../../pilot/PILOT_CHECKLIST.md).
