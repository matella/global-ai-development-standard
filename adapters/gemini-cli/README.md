# Gemini CLI adapter

**Status: unit-tested; not yet validated with a live Gemini CLI runtime.** See
[Validation](#validation) before relying on the guard.

**Who it is for:** Gemini CLI with a paid Gemini API key or an enterprise Gemini Code Assist licence. Since 18 June 2026, Google AI Pro and Ultra subscribers and free users get the Antigravity CLI instead; use the [Antigravity adapter](../antigravity/README.md) for them.

The adapter is opt-in. Install it with `--gemini`; later upgrades keep it, because the installer
records it in `gads/install.json`:

```bash
python scripts/install.py /path/to/target-repository --gemini
# or, on an existing installation:
python scripts/install.py /path/to/target-repository --upgrade --gemini
```

The installer derives these files from the portable kit. Do not edit the installed copies; change the
kit and run `install.py --upgrade`.

| Installed path | Source | Purpose |
|---|---|---|
| `GEMINI.md` | `adapters/gemini-cli/GEMINI.md` | Imports `@./AGENTS.md` and `@./gads/PROJECT.md` |
| `.gemini/agents/gads-<role>.md` | `agents/<role>.md` | Subagents rendered from the canonical roles |
| `.gemini/settings.json` | `adapters/gemini-cli/settings.json` | `BeforeTool` guard hook |
| `gads/hooks/guard_gemini.py` | `adapters/gemini-cli/hooks/guard_gemini.py` | Hook entry point for Gemini CLI |
| `gads/hooks/guard_bash.py` | `adapters/claude-code/hooks/guard_bash.py` | Shared R3/R4 rules, also used by Claude Code |

## Instructions

Gemini CLI loads `GEMINI.md` by default, so the adapter does not change `context.fileName`.
`GEMINI.md` imports `AGENTS.md` and `gads/PROJECT.md` with Gemini CLI's `@./file.md` import syntax,
the same way `CLAUDE.md` does for Claude Code. If the project already lists `AGENTS.md` in
`context.fileName`, remove it there, or `AGENTS.md` is loaded twice.

## Subagents

Each canonical role declares a portable `access` level. The adapter maps it to Gemini CLI tools:

| `access` | Gemini CLI `tools` |
|---|---|
| `read-only` | `read_file`, `grep_search`, `glob`, `list_directory`, `run_shell_command` (no `write_file` or `replace`) |
| `read-write` | All tools (field omitted) |

`run_shell_command` stays available to read-only roles so they can run `git diff` and tests. The
role text forbids edits; the tool list cannot enforce that through the shell. Gemini CLI subagents
cannot call other subagents, so the main agent coordinates every handoff. Descriptions are written as
JSON strings, which are valid YAML, so a colon or quote in a role description cannot break the
frontmatter.

## Settings and guard hook

- The hook uses the same rules as the Claude Code guard: `guard_gemini.py` imports `decide` and the
  secrets-file pattern from `guard_bash.py`. Fix or extend a rule once, in `guard_bash.py`.
- **Every "ask" is a "deny".** Gemini CLI hooks can allow or deny a tool call but cannot prompt the
  user. Commands the Claude Code guard routes to a human (force-push, history rewrites, publishing,
  infrastructure changes, shell access to secrets files) are blocked, and the reason goes back to the
  agent as a tool error. `GEMINI.md` tells the agent to report the command and ask the user instead of
  working around the block. The user runs approved commands themselves.
- The hook also blocks `read_file` and `read_many_files` when any argument names a secrets file:
  `.env` and `.env.*` (but not `.env.example`), `*.pem`, `*.key`, and SSH private keys. This replaces
  the Claude Code `permissions.deny` rules. Every string argument is checked, so the rule still holds
  if a Gemini CLI version renames a path parameter. `grep_search` and `glob` are not covered.
- The matcher is anchored, `^(run_shell_command|read_file|read_many_files)$`, so MCP tools whose names
  contain those words are not affected.
- The hook fails closed: an event it cannot evaluate is denied. The launcher command finds the first
  working Python 3 among `python3`, `python`, and `py -3`, and exits with code 2, which Gemini CLI
  treats as a block, when none works or the guard fails to run, for example when `guard_bash.py` is
  missing. It locates the guard through `$GEMINI_PROJECT_DIR`.
- `.gemini/settings.json` is created only when absent. If the project already has one, the installer
  skips it, even with `--force`, and prints a warning that the guard is not active. Merge
  `hooks.BeforeTool` by hand. `repo_audit.py` warns until the hook is wired.
- Gemini CLI fingerprints project hooks and warns before running a new or changed one, so the first
  session after installing or upgrading asks you to trust the hook.
- Pattern matching is a safety net, not a security boundary. Keep branch protection, required
  reviews, and least-privilege credentials in place.

## Other Gemini surfaces

This adapter targets Gemini CLI. Android Studio's Gemini agent reads `AGENTS.md` files, so it gets the
GADS rules but not the guard hook or the subagents. Other Gemini harnesses were not reviewed.

## Validation

Covered by `tests/test_gemini_adapter.py`: guard decisions for shell commands and file reads, the hook
launcher with and without Python, the anchored matcher, opt-in installation, upgrade, audit, and
uninstall.

The hook input and output formats follow the Gemini CLI documentation (hooks reference and
`run_shell_command` arguments) as read on 2026-12-05. Not validated against a live Gemini CLI
session: hook trust prompts, the deny message as the agent sees it, `@./` imports, subagent
discovery, and Windows. Before relying on the guard, run a throwaway repository with
`gemini` and confirm that `git push --force` and reading `.env` are blocked, as in
[pilot/PILOT_CHECKLIST.md](../../pilot/PILOT_CHECKLIST.md).
