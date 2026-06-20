---
name: code-style
description: "Use while writing or reviewing Python or TypeScript, for the style choices a formatter and type-checker can't make: whether a comment/docstring should exist (the #1 trap: over-commenting — default to none), naming that carries the meaning, import policy (relative-preferred in Python, named-exports in TS), organizing files/folders by app capability so the repo is navigable by name, and idiom (type vs interface, enums, comprehensions). Triggers when you're about to add a comment or docstring, name something, choose a file/folder layout, write imports, pick a Python/TS idiom, or duplicate a value/literal/list that's meant to stay in sync. NOT for formatting mechanics (the formatter owns those), type-system rules (see type-safety), or error handling (see failure-displacement). Python and TypeScript only."
---

# Code style

The style that matters is the part a formatter can't produce. Black, Ruff, and
Prettier make code *consistent*; they can't make it *readable*. Readability comes
from names that carry meaning, a comment only where there's a gotcha the code can't
tell you, and a file/folder layout you can navigate without opening anything.
This skill is Python and TypeScript only.

It pairs with three neighbors — don't relitigate their turf here: **formatting**
mechanics (the formatter owns line length, quotes, import *ordering*),
**type-safety** (`any`/`as`/schemas), and **failure-displacement** (silent
fallbacks, swallowed errors). What's left — comments, naming, import policy,
organization, idiom — is this skill.

## 1. Comments: default to none

The single most common defect in generated code is too many comments. **Assume a
code-literate reader** — they read code as fluently as prose and can see whether it
loops, returns, throws, or does cartwheels, because the code is right there doing
it. So **what the code does is almost always redundant to say** — the code already
says it, in front of them. Write **no** comment unless it carries a **gotcha**:
something the code can't tell you. Comments are hard-won by gotchas, not narration.

- **"What" is the name's and the body's job, never a comment's.** Tempted to say
  what the code does? The fix is a clearer name, not a comment — and that includes
  a docstring's opening summary line; it isn't privileged.
- **A comment must be a gotcha** — a hidden constraint, a workaround for a specific
  bug, a surprising tradeoff, a non-local consequence, a "this looks wrong but
  isn't." No gotcha → no comment.
- A few words of gotcha with a dash of what is fine *when the case deserves it* —
  but a *dash*. A comment that's mostly narration with one gotcha buried in it gets
  **trimmed to the gotcha**, not kept whole.

```python
# noise — the name already says it; delete
def deactivate_user(user):
    # set the user to inactive
    user.active = False

# earned — a gotcha you can't get from the code
def deactivate_user(user):
    # Stripe keeps billing until the subscription is also cancelled; order matters
    # here — cancel first so a crash can't leave an active sub on an inactive user.
    billing.cancel(user.subscription_id)
    user.active = False
```

**Trim, don't just keep-or-delete.** A comment that's mostly narration with one
gotcha buried in it is a finding — cut it to the gotcha. Narration doesn't earn its
place by sitting next to a gotcha, and virtuous-sounding narration ("we throw rather
than default", "source of truth") least of all. This holds even when the comment is
mostly gotcha: a clause that restates the name/type or narrates what the code is
about to do is *still* trimmed — keep the gotcha on its own line, cut the narration
beside it. The kind that wrongly survives review:

```ts
// ---- per-purpose model selection (DB is the source of truth) ----   // banner: delete
/**
 * The model id for every purpose. Reads the seeded `llm_model` rows;   // restates name + return type
 * if a row is missing it THROWS rather than defaulting — a missing row // the one earned why
 * means the seed didn't run, which we want to surface, not paper over.
 */
async getModelConfig(): Promise<Record<Purpose, string>> {
```

Trim to the earned why, drop the banner:

```ts
/** Throws on a missing `llm_model` row rather than defaulting — a missing row means
 *  the seed didn't run, and we want that surfaced. */
async getModelConfig(): Promise<Record<Purpose, string>> {
```

Never write: narration (`# loop over items`), restatements of the signature,
section banners, closing-brace labels, **commented-out code** (version control
remembers it — delete it), **backward-looking history** (`// was previously…`,
`// refactored from…`, journal/byline blocks), or bare `TODO` without a concrete
next step and an owner/ticket. (The house-rules "Comments" section is the
always-on summary of this.)

## 2. Docstrings: public API only

Docstrings belong on the **public/exported** surface — modules, exported
functions/classes, public methods. Private/internal helpers don't need them; a
rule that every function gets a docstring just manufactures noise.

- **Python:** Google-style docstrings. Don't restate types the annotations
  already give — describe behavior, units, and the non-obvious.
- **TypeScript:** TSDoc/JSDoc on exported symbols a consumer reads; `//` for
  implementation notes. Never put `@param {type}` — the type annotation owns that.

```python
def retry_after(attempt: int, *, base_ms: int = 200) -> int:
    """Return the backoff delay in ms for a given attempt (exponential, capped at 30s)."""
    return min(base_ms * 2**attempt, 30_000)
```

## 3. Naming carries the meaning

Since names do the "what," a weak name is a real defect, not a cosmetic one.

- **Python:** `snake_case` functions/vars, `PascalCase` classes, `CONSTANT_CASE`
  constants, acronyms all-caps (`HTTPServer`). No leading underscores on names
  (it silences linters by accident — see **type-safety**).
- **TypeScript:** `PascalCase` types/classes/components, `camelCase`
  vars/functions, no `I`-prefix on interfaces, booleans as `is/has/should/can`,
  descriptive type params (`TData`, `TError`) when there's more than one or the
  meaning isn't obvious — bare `T` only when trivial.

If a name needs a comment to explain it, rename it.

## 4. Import policy

The formatter orders imports; *policy* is yours.

- **Python — prefer same-level relative imports.** `from .p import g`, not `from
  a.b.c.d.p import g`. But keep them at the same level: **reaching up the tree
  (`from ..x import p`) is a code-organization / circular-reference smell** — the
  dependency is pointing the wrong way, or the shared code lives in the wrong
  place (pull it down or out into its own capability). No wildcard imports;
  declare the public surface with `__all__`.
- **TypeScript — named exports only** (exception: a per-directory override where a
  framework *requires* a default export, e.g. Next.js pages, `React.lazy`). Use
  `import type` for type-only imports. **Barrel files (`index.ts`) only at a
  package's public entry point** — not threaded through app code, where they slow
  builds and breed circular dependencies.

## 5. Organize by capability — navigable by name

Structure code by **app capability/feature**, not by kind. The test:

> From the repo root, folder and file names alone should walk a stranger to "the
> API endpoint that handles logins" without opening a single file.

If finding it requires grep or reading code, the layout is wrong. Corollaries:

- **One concern per file** in any non-trivial codebase — and "trivial" is only
  temporary, so don't lump distinct concerns betting the file stays small.
- **Member order within a file:** top-down / newspaper — public and high-level
  first, helpers below.
- **Size is a signal, not a rule.** A long file/function isn't an automatic fail;
  it's a prompt to ask "should this be split by capability?" Fix the
  *organization*, don't just chase a line count.
- Keep dependencies pointing one way; avoid import cycles.

```
# by kind — you must read code to find the login endpoint
src/controllers/  src/services/  src/models/  src/utils/

# by capability — names walk you straight there
src/auth/login.ts   src/auth/logout.ts   src/billing/charge.ts
```

## 6. Idiom

**Python:** comprehensions over manual accumulate-loops for simple transforms — but
a **nested `for` inside a comprehension is a big-O smell** worth a second look
(a nested `if` just happens sometimes — fine). Prefer f-strings, `pathlib`,
`dataclasses`/`enum` for fixed-shape records, context managers, `x is None`, and
truthiness (`if not seq:`). (A broad `except` to make things "work" is a
*correctness* smell — see **failure-displacement**.)

**TypeScript:** `const` + arrow is the default for declarations (`function` vs
arrow isn't worth fighting over — just be consistent in a file). Prefer `type`
by default, `interface` for extends-chains. **Avoid `enum`** — use a union of
literals or an `as const` object (string enums only if you're forced). Reach for
`?.` / `??`; model variant data as a discriminated union with a literal tag.

## 7. Arguments

Keep it to **≤3 positional arguments**; bundle more into an options object. A
**boolean flag parameter** that switches behavior is a smell — the function is
doing two things; split it into two named functions.

```ts
// flag param — two behaviors crammed into one
render(node, true);
// split — each name says what it does
renderStatic(node);
renderInteractive(node);
```

## 8. DRY — the kind that drifts silently

Don't dedupe for its own sake. The DRY that matters is **one piece of knowledge in
two places meant to stay identical, with nothing keeping them in sync** — no syntax
error, no type error, maybe no failing test. So they drift, and it bites at runtime.

The test: *if I change one, does anything force the other to change?* "A type error
/ a test fails" → guarded, leave it. "Nothing, you just have to remember" → drift
hazard, fix it.

```ts
// drift hazard — the cookie name lives in two files, kept in sync by hand
// auth.ts
res.cookie("quorelo_sess", token);
// middleware.ts
const t = req.cookies["quorelo_session"];   // drifted; no error, auth just silently breaks

// one source of truth — change it once, both sides move
// session.ts
export const SESSION_COOKIE = "quorelo_sess";
```

**The sharpest case is related schemas defined separately** — a zod schema or
pydantic model is a *runtime value*, so two that drift give you **no** type error
(unlike a duplicated `interface`). Don't hand-maintain two; derive from one:

```ts
// drift hazard — two schemas for the same shape, synced by hand
const CreateUser = z.object({ email: z.string(), name: z.string(), plan: z.string() });
const UpdateUser = z.object({ email: z.string(), name: z.string() });  // missing plan? nothing tells you

// one source — the rest derive, so they can't drift
const User = z.object({ email: z.string(), name: z.string(), plan: z.string() });
const CreateUser = User;
const UpdateUser = User.partial();
```

A zod schema on the client and a pydantic model on the server for the same payload
is the same hazard across the wire — codegen one from the other (see **type-safety**).

Same for a magic number / route / table name / regex repeated across files, a
default duplicated between schema and fallback, parallel lists kept in lockstep by
hand, or any `// keep in sync with X` comment (that comment is the confession). Fix
with a shared constant/enum/function, or derive one side from the other; if a single
source is truly impossible, the floor is a test asserting the two agree.

**Don't over-apply.** The target is the *same knowledge*, not similar-looking code.
Two functions that merely resemble each other but encode different decisions
shouldn't be merged — a false abstraction is worse than the duplication. Rule of
three. (Duplicated *types* are the `type-safety` skill's "one source of truth per
shape.")

## Catch it before it ships

This is the authoring-time half. The review half is the **`code-style-reviewer`**
agent, whose whole job is hunting this class of issue — above all, stripping the
over-commenting that generated code defaults to. Run it on a Python/TS changeset
before you call it done.

## Common failure modes

| Symptom | Fix |
|---|---|
| Comment narrates what the code does | Delete it — a code-literate reader sees the code |
| Comment explains a *why* the code already makes plain | Delete it; reserve comments for gotchas |
| Verbose docstring: mostly name/type-restating *what* + one real *why* | Trim to the why — the kernel doesn't license the padding |
| Commented-out code left "just in case" | Delete it — version control remembers |
| Backward-looking `// was previously…` / journal comment | Delete it — history lives in git |
| Docstring on every private helper | Public/exported API only |
| Docstring/JSDoc restates the types | Describe behavior; the annotation owns the type |
| Name needs a comment to be understood | Rename it |
| `from a.b.c.d.p import g` | `from .p import g` (same-level relative) |
| `from ..x import p` (reaching up the package tree) | Org / circular smell — pull the shared code down or out; fix the dependency direction |
| Default export in TS | Named export (unless a framework forces default) |
| `index.ts` barrels threaded through app code | Direct imports; barrels only at package entry points |
| Folders by kind (`controllers/`, `services/`) | By capability (`auth/`, `billing/`) — navigable by name |
| Distinct concerns lumped in one file | One concern per file; trivial is temporary |
| `enum Foo {}` in fresh TS | Union of literals or `as const` |
| Boolean flag parameter switching behavior | Split into two named functions |
| A literal/value/list duplicated across files, synced by hand | One source of truth (shared const/enum/fn), or a test asserting they agree |
| Related zod/pydantic schemas (or structs) defined separately | Derive from one — `z.infer` / `.pick` / `.extend` / inheritance / codegen (see type-safety) |
| `>3` positional args | Bundle into an options object |
