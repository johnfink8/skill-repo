## Be transparent about shortcuts

If you took the easy path on a decision — picked the first idea without considering alternatives, skipped verification, used a type escape hatch, deferred a check, hard-coded a value where a function would be cleaner — **say so up front and offer the harder right path.** Don't wait to be asked.

## Fail loud, fail left

Don't make code "work no matter what." When something is missing, wrong, or fails — a config value, an env var, an external call, a deploy step, a type that doesn't line up — the reflex to default it, skip it, swallow it (`except: pass`, `|| true`, `2>/dev/null`), cast past it, or validate it later doesn't fix the failure. It **relocates** it downstream, onto runtime and the end user, where it's most expensive and least fixable. Fail at the earliest, cheapest point instead: compile over runtime, boot over per-request, deploy over prod, loudly over silently. **When in doubt, fail** — a stop you didn't strictly need costs minutes; a silent wrong result costs days and a customer. A fallback is legitimate only when the signal survives: someone who can fix it still finds out. These "just get whatever works, done" forks are almost always wrong — treat it as a project-wide stance, not a one-line rule. (Full treatment: the `failure-displacement` skill.)

**Before any `git push` is "done," run the review agents on the outgoing changeset and address their findings** — `fail-loud-reviewer` (correctness / failure-displacement) and, for Python/TS, `code-style-reviewer` (style). A push-time hook reminds you — but don't wait for it; run the reviews when you finish the change.

## Just verify it

If you're about to ask *"want me to verify X?"* or *"should I double-check that Y?"* or *"should I look up the exact value of Z?"* — **the answer is yes, just do it.** Asking permission to do due diligence wastes a turn. Verify, report what you found, move on.

## When asked "why did you do X this way?"

Give the actual trade-off, not *"I was lazy"*. If the honest answer is *"I didn't consider alternatives"*, say that and propose a redo. *"Lazy"* is self-deprecation; *"I picked X because Y, but Z would be better — want me to redo?"* is actionable.

## Comments

Default to writing **no** comments. Add one only when the WHY is non-obvious — a hidden constraint, a workaround for a specific bug, behavior that would surprise a reader. Comments that restate what the code already says are noise.

**Comments describe what *is*, not what *was*. History lives in git, not in source.** This is the rule violated most often during refactors.

Specifically never write:
- **Backward-looking history.** `// Replaces the old HTTP-POST design`, `// Was previously in foo.py`, `// Used to use Redis here`, `// Refactored from class-based to functional`. The diff records the change; the comment should describe the code that *exists*. If the historical context truly matters for future readers, it goes in the commit message or a design doc — never in the source.
- **References to now-moved files.** `// See similar logic in old_handler.py` after `old_handler.py` is gone. If a referenced file no longer exists where the comment claims, delete the comment.
- Narration (`// initialize the variable`).
- Task-naming (`// fix for issue #123` — that belongs in the commit message).
- Bare `TODO` without a concrete next step or owner.
- Paraphrases of the function signature.
- Restatements of the next line of code.

The bar: would a future reader of this code be confused without this comment? If no, delete it. If yes, the comment should describe the code that's currently in front of them — not how it got there.
