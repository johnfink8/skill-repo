#!/usr/bin/env python3
"""PreToolUse hook: catch ephemeral-script anti-patterns in Bash commands.

Warns on multi-line interpreter scripts passed via ``-c`` or ``-e`` and
single-line scripts longer than 120 characters.

The warning nudges the model to promote the content to a real file via the
``Write`` tool and invoke that file. The rationale lives in the ``autonomy``
and ``trial-data-discipline`` skills.

Input:  JSON on stdin (Claude Code PreToolUse format).
Output: JSON on stdout with ``systemMessage`` if any pattern matched.
Always exits 0 — never block a tool call due to detector errors.
"""

import json
import re
import sys

# Language interpreters whose embedded scripts we want to discourage.
INTERPRETERS = r"python3?|node|nodejs|ruby|perl|php"

# Interpreter ``-c`` or ``-e`` flag for an inline script.
INLINE_SCRIPT_PATTERN = re.compile(rf"\b({INTERPRETERS})\s+-[ce]\b")

INLINE_SCRIPT_WARNING = (
    "Substantial inline `-c` / `-e` is string-as-code: skips your formatter "
    "and linter, lost from history, isn't a file you (or the user) can diff "
    "or re-run. Use the Write tool to create a real script file."
)


def main() -> None:
    try:
        input_data = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        sys.exit(0)

    if input_data.get("tool_name") != "Bash":
        sys.exit(0)

    command = input_data.get("tool_input", {}).get("command", "")
    if not command:
        sys.exit(0)

    inline_match = INLINE_SCRIPT_PATTERN.search(command)
    if not inline_match:
        return

    after = command[inline_match.end() :].lstrip()
    if "\n" in after or len(after) > 120:
        # `additionalContext` is the model-visible field for PreToolUse;
        # `systemMessage` would only show a user-facing banner.
        output = {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "additionalContext": INLINE_SCRIPT_WARNING,
            }
        }
        print(json.dumps(output))

    sys.exit(0)


if __name__ == "__main__":
    main()
