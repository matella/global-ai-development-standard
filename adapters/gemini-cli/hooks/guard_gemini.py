#!/usr/bin/env python3
"""Gemini CLI BeforeTool hook: block GADS R3/R4 shell commands and secrets-file reads.

Reads the hook event as JSON on stdin. Applies the same rules as the Claude Code
guard by importing them from guard_bash.py, installed beside this file in
gads/hooks/. Gemini CLI hooks can allow or deny a tool call but cannot ask the
user, so every decision the Claude Code guard would route to a human ("ask")
is a "deny" here, with the reason sent back to the agent. Prints nothing for
calls it lets through. Pattern matching is a safety net, not a security
boundary: a determined agent can obfuscate a command.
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

SHELL_TOOLS = {"run_shell_command"}
# File tools whose arguments name paths to read. Any string argument is checked, so the
# rule holds when a Gemini CLI version renames a parameter.
READ_TOOLS = {"read_file", "read_many_files"}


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
    """Return a deny reason for the tool call, or None to let it run."""
    tool, args = event.get("tool_name"), event.get("tool_input") or {}
    if tool in SHELL_TOOLS:
        result = decide(args.get("command"))
        return result[1] if result else None
    if tool in READ_TOOLS:
        if any(re.search(SECRET_FILE, s.replace("\\", "/")) for s in strings(args)):
            return "R3: reads a secrets file"
    return None


def main():
    try:
        reason = evaluate(json.load(sys.stdin))
    except Exception:  # noqa: BLE001 - fail closed on any error, never silently allow
        reason = "GADS guard could not evaluate the hook input"
    if reason:
        print(json.dumps({
            "decision": "deny",
            "reason": f"GADS {reason}. Blocked: this needs explicit human approval. "
                      "Ask the user to run it themselves or to approve it in the conversation.",
        }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
