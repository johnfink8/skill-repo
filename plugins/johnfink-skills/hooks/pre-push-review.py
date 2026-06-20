#!/usr/bin/env python3
"""PreToolUse hook: nudge the pre-push reviewers before ``git push``.

When a Bash command is a real ``git push`` (not ``--dry-run`` / ``--help``),
inject a model-visible reminder to run the review agents on the outgoing
changeset first — ``fail-loud-reviewer`` (correctness / failure-displacement)
and, for Python/TS, ``code-style-reviewer`` (style). A *strong suggestion*, not a
block — same warn-don't-block stance as bash-anti-patterns.py.

Input:  JSON on stdin (Claude Code PreToolUse format).
Output: JSON on stdout with ``additionalContext`` when a push is detected, else
        nothing. Always exits 0 — never blocks, never errors out a tool call.
"""

import json
import shlex
import sys

# git global options that consume the next token as their value, so we don't
# mistake that value for the subcommand when scanning ``git … push``.
_VALUE_OPTS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path"}

REMINDER = (
    "Before this `git push` is done, run the review agents (Task tool) on the "
    "outgoing changeset (`git diff @{upstream}...HEAD`) and address their findings:\n"
    "- `fail-loud-reviewer` — correctness: failure-displacement (silent fallbacks, "
    "optional-skips, swallowed errors, late validation, phantom success).\n"
    "- `code-style-reviewer` — Python/TS style: over-commenting, weak naming, "
    "import policy, organize-by-capability layout, idiom.\n"
    "Skip a reviewer only if you've already run it on this exact changeset "
    "(code-style applies to Python/TS only)."
)


def _is_git_push(tokens: list) -> bool:
    """True if ``tokens`` is a ``git … push`` that isn't a dry-run/help."""
    if "git" not in tokens:
        return False
    i = tokens.index("git") + 1
    while i < len(tokens):
        tok = tokens[i]
        if tok in _VALUE_OPTS:
            i += 2
            continue
        if tok.startswith("-"):  # other global flags (incl. ``--opt=value``)
            i += 1
            continue
        if tok != "push":  # first positional is the subcommand
            return False
        rest = set(tokens[i + 1 :])
        return not ({"--dry-run", "-n", "--help"} & rest)
    return False


_SEPARATORS = {";", "&", "&&", "|", "||", "\n"}


def _segments(command: str) -> list:
    """Tokenize the whole command (quotes respected), then split into segments on
    shell separators (``;`` ``&&`` ``||`` ``|`` ``&``).

    Tokenizing *first* is the point: a separator inside a quoted argument — e.g.
    ``git push origin "main; rm -rf /"`` — stays part of that argument instead of
    shattering the command and hiding a real push. ``punctuation_chars`` makes the
    lexer emit ``;`` / ``&&`` / ``|`` as their own tokens even without surrounding
    spaces. Best-effort: an untokenizable command (unbalanced quotes) yields no
    segments, so the reminder simply doesn't fire — fine for an advisory hook.
    """
    lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    try:
        tokens = list(lexer)
    except ValueError:
        return []

    segments: list = []
    current: list = []
    for tok in tokens:
        if tok in _SEPARATORS:
            if current:
                segments.append(current)
                current = []
        else:
            current.append(tok)
    if current:
        segments.append(current)
    return segments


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

    if any(_is_git_push(seg) for seg in _segments(command)):
        print(
            json.dumps(
                {
                    "hookSpecificOutput": {
                        "hookEventName": "PreToolUse",
                        "additionalContext": REMINDER,
                    }
                }
            )
        )

    sys.exit(0)


if __name__ == "__main__":
    main()
