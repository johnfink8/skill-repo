#!/usr/bin/env python3
"""Tests for fail-loud-push-gate.py.

Runs the hook as a subprocess with realistic PreToolUse JSON and asserts whether
a push reminder is emitted. Run directly::

    python3 test_fail_loud_push_gate.py
"""

import json
import subprocess
import sys
from pathlib import Path

HOOK = Path(__file__).parent / "fail-loud-push-gate.py"


def run_hook(payload: dict) -> dict:
    result = subprocess.run(
        ["python3", str(HOOK)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(f"Hook exited {result.returncode}: {result.stderr}")
    out = result.stdout.strip()
    return json.loads(out) if out else {}


CASES = [
    # (label, command, expect_reminder)
    ("ls", "ls -la", False),
    ("git status", "git status", False),
    ("git commit", "git commit -m 'wip'", False),
    # "push" only inside a quoted arg — not the subcommand.
    ("echo quoted push", 'echo "git push"', False),
    ("commit msg with push", 'git commit -m "fix push bug"', False),
    ("dry-run skipped", "git push --dry-run", False),
    ("dry-run -n skipped", "git push -n origin main", False),
    # Real pushes → remind.
    ("plain push", "git push", True),
    ("push origin main", "git push origin main", True),
    ("push force", "git push --force-with-lease", True),
    ("git -C push", "git -C /some/repo push", True),
    ("cd then push", "cd web && git push origin main", True),
    ("push after unrelated", "npm test && git push", True),
    # Separator inside a quoted arg must NOT hide the push (the bug the reviewer
    # caught: regex-splitting the raw string shattered this mid-quote).
    ("quoted separator in arg", 'git push origin "main; rm -rf /"', True),
    # Separators glued to tokens without spaces still segment correctly.
    ("glued semicolon before push", "echo hi;git push", True),
    ("push then glued semicolon", "git push;echo done", True),
    # Untokenizable (unbalanced quote) → no segments → silent (advisory fail-open).
    ("unbalanced quote", 'git push "oops', False),
]


def main() -> int:
    failures: list = []
    for label, command, expect in CASES:
        out = run_hook({"tool_name": "Bash", "tool_input": {"command": command}})
        got = bool(out.get("hookSpecificOutput", {}).get("additionalContext"))
        if got == expect:
            print(f"PASS {label}")
        else:
            print(f"FAIL {label}: expected reminder={expect}, got {got}")
            failures.append(label)

    # Non-Bash tool is ignored entirely.
    out = run_hook({"tool_name": "Read", "tool_input": {"file_path": "/x"}})
    if out:
        print("FAIL non-Bash tool: expected no output")
        failures.append("non-Bash tool")
    else:
        print("PASS non-Bash tool")

    print()
    if failures:
        print(f"{len(failures)} failure(s): {', '.join(failures)}")
        return 1
    print(f"All {len(CASES) + 1} cases passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
