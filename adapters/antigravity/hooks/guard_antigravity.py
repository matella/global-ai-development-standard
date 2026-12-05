#!/usr/bin/env python3
"""Antigravity PreToolUse hook: route GADS R3/R4 shell commands to a human, block secrets-file reads.

Reads the hook event as JSON on stdin (camelCase: the tool is `toolCall.name`, its arguments
`toolCall.args`). Applies the same rules as the Claude Code guard by importing them from
guard_bash.py, installed beside this file in gads/hooks/. A command the Claude Code guard asks
about gets "force_ask", which prompts the user every time, even when "Always Allow" is set; a
command it denies gets "deny". Prints nothing for calls it lets through. Pattern matching is a
safety net, not a security boundary: a determined agent can obfuscate a command.
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Installed: guard_bash.py sits beside this file. In the GADS kit: the Claude Code adapter.
for candidate in (HERE, HERE.parents[1] / "claude-code" / "hooks"):
    if (candidate / "guard_bash.py").is_file():
        sys.path.insert(0, str(candidate))
        break
from guard_bash import SECRET_FILE, decide  # noqa: E402

SHELL_TOOLS = {"run_command"}
# File tools whose arguments name paths to read. Any string argument is checked, so the rule
# holds when an Antigravity version renames `Path`.
READ_TOOLS = {"read_file"}
DECISIONS = {"ask": "force_ask", "deny": "deny"}


def strings(value):
    """Yield every string inside a JSON value."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)


def evaluate(event):
    """Return (decision, reason) for the tool call, or None to let it run."""
    call = event.get("toolCall") or {}
    tool, args = call.get("name"), call.get("args") or {}
    if tool in SHELL_TOOLS:
        result = decide(args.get("CommandLine"))
        return (DECISIONS[result[0]], result[1]) if result else None
    if tool in READ_TOOLS and any(re.search(SECRET_FILE, s.replace("\\", "/")) for s in strings(args)):
        return "deny", "R3: reads a secrets file"
    return None


def main():
    try:
        result = evaluate(json.load(sys.stdin))
    except Exception:  # noqa: BLE001 - fail closed on any error, never silently allow
        result = ("deny", "GADS guard could not evaluate the hook input")
    if result:
        decision, reason = result
        suffix = ("Explicit human approval is required." if decision == "force_ask"
                  else "Blocked: ask the user to approve or run it themselves.")
        print(json.dumps({"decision": decision, "reason": f"GADS {reason}. {suffix}"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
