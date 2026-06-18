---
name: failure-displacement
description: "Use whenever you're about to write or are reviewing code that handles a thing that could be missing, wrong, or fail — a config read, an env var, an external call, a deploy/CI step, a parse, a type that doesn't line up, an error path. Triggers when you reach for a default/fallback (`?? `, `|| []`, `.get(k, FB)`), a skip (`if not present: continue`), a swallow (`try/except: pass`, `|| true`, `2>/dev/null`), a cast/escape-hatch to make types fit, a retry/sleep to get past a flake, or any 'make it work no matter what' edit. The throughline: don't relocate a failure downstream to runtime and the end user when it could fail loudly here. NOT needed for code with no error/missing/failure handling at all."
---

# Failure displacement

Most "make the function work no matter what" edits don't fix anything. They take
a failure that wanted to happen *here* — loudly, at your desk, where you can fix
it — and move it *there*: to runtime, to a customer's request, to a future
debugger holding a wrong result with no stack trace. **The failure still happens.
You've just changed who pays and made it harder to find.**

> A failure should surface to the person who can fix it, at the earliest moment
> it can be detected. Letting a broken condition pass — by defaulting, skipping,
> swallowing, coercing, or deferring it — relocates the failure downstream. That
> relocation is the bug.

## The cost gradient

Failures get cheaper to fix the further *left* they're caught:

```
type-check → lint → unit test → CI → boot/startup → deploy gate → first real request → silent wrong result in prod
```

Every shortcut in this skill shoves a failure rightward. The discipline is to
always push it left: fail at compile time over runtime, at boot over per-request,
at deploy over in prod, loudly over silently. **When in doubt, fail.** A loud stop
you didn't strictly need costs minutes; a silent wrong result costs days and a
customer.

## The nine patterns — and the leftward fix

### 1. Silent fallback / default
```python
url = os.environ.get("DATABASE_URL", "postgres://localhost/dev")  # ships dev DB to prod
timeout = config.get("timeout", 30)                                # is 30 a real default or a guess?
```
A default is right only when "absent" is a genuine, expected, documented state. A
default for something that *must* be set turns a misconfiguration into a
plausible wrong value that flows downstream.
```python
url = require_env("DATABASE_URL")  # raises at boot if unset
```

### 2. Optional-skip in an all-or-nothing operation
```bash
if aws lambda get-function --function-name "$WORKER" >/dev/null 2>&1; then
  roll "$WORKER"
else
  echo "NOTICE: $WORKER not provisioned — skipping"   # exits 0; half-deploy reported green
fi
```
An atomic operation has **no optional pieces**. Every step happens or the whole
thing fails. A "do whatever can be done, skip the rest, exit green" fork is a
slot machine that reports success on a partial result.
```bash
aws lambda get-function --function-name "$WORKER" >/dev/null \
  || { echo "ERROR: $WORKER missing — aborting deploy" >&2; exit 1; }
roll "$WORKER"
```

### 3. Swallowed error
```python
try:
    cache.write(key, value)
except Exception:
    pass            # now a broken cache is indistinguishable from a working one
```
```ts
const data = await fetch(url).catch(() => []);  // network down looks like "no results"
```
Let it propagate, or catch *narrowly* and re-raise with context, or handle it for
real and log loudly. `pass` / `catch {}` / `|| true` / `2>/dev/null` are how
"this is broken" becomes "this is fine."

### 4. Over-broad catch
```python
try:
    return parse_record(row[key])
except Exception:        # meant to tolerate a missing key; also eats parse bugs
    return None
```
Catch the narrowest type that covers the case you actually anticipated; let
everything else fly.
```python
try:
    raw = row[key]
except KeyError:
    return None
return parse_record(raw)   # a parse bug now raises, as it should
```

### 5. Late validation
Validating a required prerequisite deep in a request handler means it fails on a
*customer* instead of at startup. Validate every required prereq at boot and
refuse to start if it's missing or malformed — make it physically impossible to
serve traffic in a broken config. (The deploy is the boot's older sibling: gate
the new version behind a boot-check *before* it takes traffic, never smoke-test it
after.)

### 6. Coerce-to-fit
```ts
const user = resp.data as any;          // compile-time signal → runtime crash
const id = (record as unknown as Row).id;
```
A cast to make types line up is a lie to the compiler that surfaces as
`undefined is not a function` in prod. Fix the type, or validate at the boundary
(`zod`/`pydantic`). See the **type-safety** skill for the full treatment — it's
the same principle (don't silence the checker) applied to types.

### 7. Widen-to-succeed
```python
def get_orders(user_id) -> list:
    rows = db.query(...)
    return rows or []     # DB error? returns [] — "no orders" and "broken" look identical
```
Don't loosen a contract so nothing ever errors. An endpoint that 200s on bad
input, a parser that best-efforts garbage into a partial object, a function that
returns empty for every failure — all make "wrong" indistinguishable from "fine."
Keep the contract strict; reject bad input at the door.

### 8. Retry / sleep as cover
```js
await page.click("#submit");
await page.waitForTimeout(3000);   // papering over a race
```
```
pytest --retries=3   // a test that passes 3-of-4 is a failing test
```
A fixed sleep or a retry count hides a determinism bug as intermittent prod
flakiness. Wait on the real condition; fix the race. Retries are legitimate only
for genuinely transient *external* faults, and only when exhaustion surfaces
loudly. See the **e2e-testing** skill.

### 9. Phantom success
```python
def sync_all(items):
    for it in items:
        try: sync(it)
        except Exception: continue
    return {"status": "ok"}   # returns ok even if every item failed
```
A success signal — exit 0, 2xx, "done" in the log — must *mean* the work
happened. Return failure when it didn't.

## Is it actually a displacement? (don't over-correct)

Not every default or catch is a bug — and reflexively flagging legitimate ones is
its own noise. A fallback is fine when **the signal survives**: the handled case
is a documented part of the contract (optional param, feature-flag off, cache
miss → source), OR it's deliberate resilience that still surfaces (retry that
logs and gives up loudly, circuit breaker with an alarm, UI degradation that
*tells the user and reports upstream*). The test is always: **if this fires in
prod, does someone who can fix it find out?** If yes, it's resilience. If no,
it's displacement.

## This is a project-wide stance, not a one-line rule

"Just get whatever can be done, done" optional forks are almost always wrong, and
they breed — one skipped step teaches the next. Treat fail-loud as the default
everywhere: config, deploys, parsers, error paths, type boundaries, tests. When
you *do* take a shortcut, **say so up front and offer the loud alternative**
(that's the house rule) rather than burying it in a silent fallback.

## Catch it before it ships

This skill is the authoring-time half. The review half is the
**`fail-loud-reviewer`** agent: an adversarial reviewer whose whole worldview is
this principle. Run it before any `git push` is considered done — a push-time
hook reminds you, but run it yourself when you finish a change rather than waiting
for the nudge.

## Common failure modes

| Symptom | Fix |
|---|---|
| `?? DEFAULT` / `.get(k, FB)` on something that must be set | `require`/raise — no default for required config |
| `if not present: skip … exit 0` in an atomic op | Hard precondition; abort the whole operation |
| `except: pass`, `catch {}`, `\|\| true`, `2>/dev/null` | Propagate, or catch narrowly + re-raise with context |
| `except Exception` for one expected case | Catch the narrowest type; let the rest fly |
| Required prereq checked per-request | Validate at boot; refuse to start if missing |
| `as any` / `as unknown as X` / `cast` to fit | Fix the type or validate at the boundary (type-safety) |
| Returns `[]`/`null`/200 for every bad input | Keep the contract strict; reject at the door |
| `waitForTimeout` / `--retries=N` over a flake | Wait on the real condition; fix the race (e2e-testing) |
| exit 0 / "done" on a path that did nothing | Make the success signal mean the work happened |
| Took a shortcut and stayed quiet about it | Say so up front; offer the loud alternative |
