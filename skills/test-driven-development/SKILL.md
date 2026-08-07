---
name: test-driven-development
description: Use when implementing any feature or bugfix, before writing implementation code
---

# Test-Driven Development (TDD)

## Overview

Write the test first. Watch it fail. Write minimal code to pass.

**Core principle:** If you didn't watch the test fail, you don't know if it tests the right thing.

**Violating the letter of the rules is violating the spirit of the rules.**

## When to Use

**Always:**
- New features
- Bug fixes
- Refactoring
- Behavior changes

**Exceptions (ask your human partner):**
- Throwaway prototypes
- Generated code
- Configuration files

Thinking "skip TDD just this once"? Stop. That's rationalization.

## The Iron Law

```
NO PRODUCTION CODE WITHOUT A FAILING TEST FIRST
```

Write code before the test? Delete it. Start over.

"Production code" means **behavior**. An empty skeleton — real signature, no logic — is not behavior, and building one before the first test is required, not excused (see *Skeleton first*).

**No exceptions:**
- Don't keep it as "reference"
- Don't "adapt" it while writing tests
- Don't look at it
- Delete means delete

Implement fresh from tests. Period.

## Red-Green-Refactor

```dot
digraph tdd_cycle {
    rankdir=LR;
    red [label="RED\nWrite failing test", shape=box, style=filled, fillcolor="#ffcccc"];
    verify_red [label="Verify fails\ncorrectly", shape=diamond];
    green [label="GREEN\nMinimal code", shape=box, style=filled, fillcolor="#ccffcc"];
    verify_green [label="Verify passes\nAll green", shape=diamond];
    refactor [label="REFACTOR\nClean up", shape=box, style=filled, fillcolor="#ccccff"];
    next [label="Next", shape=ellipse];

    red -> verify_red;
    verify_red -> green [label="yes"];
    verify_red -> red [label="wrong\nfailure"];
    green -> verify_green;
    verify_green -> refactor [label="yes"];
    verify_green -> green [label="no"];
    refactor -> verify_green [label="stay\ngreen"];
    verify_green -> next;
    next -> red;
}
```

### RED - Write Failing Test

Write one minimal test showing what should happen.

<Good>
```typescript
test('retries failed operations 3 times', async () => {
  let attempts = 0;
  const operation = () => {
    attempts++;
    if (attempts < 3) throw new Error('fail');
    return 'success';
  };

  const result = await retryOperation(operation);

  expect(result).toBe('success');
  expect(attempts).toBe(3);
});
```
Clear name, tests real behavior, one thing
</Good>

<Bad>
```typescript
test('retry works', async () => {
  const mock = jest.fn()
    .mockRejectedValueOnce(new Error())
    .mockRejectedValueOnce(new Error())
    .mockResolvedValueOnce('success');
  await retryOperation(mock);
  expect(mock).toHaveBeenCalledTimes(3);
});
```
Vague name, tests mock not code
</Bad>

**Requirements:**
- One behavior
- Clear name
- Real code (no mocks unless unavoidable)
- A failure mode worth knowing (below)

#### The test must be able to fail for a reason worth knowing

Before writing it, name the wrong implementation it would catch. A test whose only failure mode is "the code isn't typed yet" is an echo of the diff, not a test: it fails at RED, passes at GREEN, and thereafter fails only when someone deliberately edits the literal it mirrors.

Echoes — each passes the full RED/GREEN ritual and proves nothing:

- Asserting a static string, constant, or config value contains the words you are about to write into it
- Asserting a declaration exists — a field is on the dataclass, a key is in the dict
- Asserting a mock was called, with no observation of the effect
- Asserting a wrapper forwards to the library it wraps

Behavior is logic that could be wrong in more than one way. Restating a literal is not behavior.

A rendered-string assertion earns its place only where construction is *conditional* and the assertion measures which branch was taken. Then the string is an outcome measure over real logic.

#### No behavior, no test

Some changes have nothing that could be wrong in more than one way — a static string edit, a constant rename, a config value. The right number of new tests is zero. Run the existing suite to confirm nothing regressed, and record why there is no new test.

This is a conclusion about the change, not a way out of TDD. You reach it only by naming the wrong implementation and finding none. "I can't think of a good test" means you haven't found the behavior yet — keep looking. "There is no behavior here, only a literal" is the finding.

Writing an echo to satisfy the Iron Law is worse than writing nothing: it buys no confidence and taxes every future refactor.

### Verify RED - Watch It Fail

**MANDATORY. Never skip.**

```bash
npm test path/to/test.test.ts
```

Confirm:
- The test **fails an assertion**. It does not error
- The failure message is the one you expected
- A plausible wrong implementation would produce that same failure

**Test passes?** You're testing existing behavior. Fix test.

**Test errors?** That is not RED. See below.

#### A missing symbol is not RED

A test that dies before it reaches its assertion — unresolved import, undefined name, module not found, a compile or collection error — proves only that you haven't typed the name yet. Nothing ran, nothing was measured. It is the same non-information as an echo: a missing symbol is not a wrong implementation, it is the absence of one.

`Expected: FAIL — function not defined` is a broken RED step, not a satisfied one.

#### Skeleton first, then progressive TDD

For anything new — function, method, class, module, component — build the skeleton *before* the first test:

1. **Skeleton.** Create the real name, signature, and return type, with a body that does nothing meaningful — throw a not-implemented error, or return an empty value of the right type. No logic. This is not "production code without a test": it is the surface the tests address, and it contains no behavior to get wrong.
2. **RED.** Write the first test against that surface. It now fails on its assertion — `expected 'Email required', got undefined` — because the *behavior* is missing, which is the thing you're about to add.
3. **GREEN.** Implement that one behavior.
4. **Repeat** for the next behavior against the same stable surface.

Designing the signature up front is where "write the wished-for API first" actually happens. Bolting it on inside a GREEN step, under pressure to make an import resolve, is how signatures end up shaped by the first test instead of by the design.

Progressive TDD against a stable skeleton also stops each new test churning the module's shape — a real cost when several tests land in one task.

### GREEN - Minimal Code

Write simplest code to pass the test.

<Good>
```typescript
async function retryOperation<T>(fn: () => Promise<T>): Promise<T> {
  for (let i = 0; i < 3; i++) {
    try {
      return await fn();
    } catch (e) {
      if (i === 2) throw e;
    }
  }
  throw new Error('unreachable');
}
```
Just enough to pass
</Good>

<Bad>
```typescript
async function retryOperation<T>(
  fn: () => Promise<T>,
  options?: {
    maxRetries?: number;
    backoff?: 'linear' | 'exponential';
    onRetry?: (attempt: number) => void;
  }
): Promise<T> {
  // YAGNI
}
```
Over-engineered
</Bad>

Don't add features, refactor other code, or "improve" beyond the test.

### Verify GREEN - Watch It Pass

**MANDATORY.**

```bash
npm test path/to/test.test.ts
```

Confirm:
- Test passes
- Other tests still pass
- Output pristine (no errors, warnings)

**Test fails?** Fix code, not test.

**Other tests fail?** Fix now.

### REFACTOR - Clean Up

After green only:
- Remove duplication
- Improve names
- Extract helpers

Keep tests green. Don't add behavior.

### Repeat

Next failing test for next feature.

## Every RED Before Any Implementation

A change often has two checks: a fast unit test, and a slower one that is the real proof — a live run, a model's behavior on a real input, a screenshot baseline, manual QA.

**Take every RED observation while the baseline still exists.** The moment you edit, the pre-change behavior is gone. RED then costs a stash-run-restore round trip, which is churn, easy to skip, and easy to fake from memory.

The shape that causes it:

```
Step 1: unit test          Step 2: verify FAIL
Step 3: implement          Step 4: verify PASS
Step 7: validate against a live run "on the pre-change code"   ← gone
```

By Step 7 there is no pre-change code. Worse, a baseline that turns out not to reproduce the problem was supposed to *stop the work* — at Step 7 there is nothing left to stop.

The shape that works:

```
Step 1: unit test          Step 2: verify FAIL (assertion)
Step 3: run the slow check against unchanged code; SAVE the output as the RED artifact.
        It must show the problem. If it doesn't, the fixture is wrong — stop here.
Step 4: implement          Step 5: verify PASS
Step 6: re-run the slow check; compare against the saved RED artifact.
```

**Save the RED output, don't just look at it.** For any check you can't re-run cheaply, the artifact is the only evidence the baseline ever failed, and the only thing GREEN has to compare against.

The cheap test does not get to claim the RED slot on the expensive one's behalf. A passing unit assertion proves the string changed, not that the behavior did.

## Good Tests

| Quality | Good | Bad |
|---------|------|-----|
| **Minimal** | One thing. "and" in name? Split it. | `test('validates email and domain and whitespace')` |
| **Clear** | Name describes behavior | `test('test1')` |
| **Shows intent** | Demonstrates desired API | Obscures what code should do |
| **Can fail informatively** | A plausible wrong implementation fails it | Fails only because the literal isn't typed yet |

## Why Order Matters

**"I'll write tests after to verify it works"**

Tests written after code pass immediately. Passing immediately proves nothing:
- Might test wrong thing
- Might test implementation, not behavior
- Might miss edge cases you forgot
- You never saw it catch the bug

Test-first forces you to see the test fail, proving it actually tests something.

**"I already manually tested all the edge cases"**

Manual testing is ad-hoc. You think you tested everything but:
- No record of what you tested
- Can't re-run when code changes
- Easy to forget cases under pressure
- "It worked when I tried it" ≠ comprehensive

Automated tests are systematic. They run the same way every time.

**"Deleting X hours of work is wasteful"**

Sunk cost fallacy. The time is already gone. Your choice now:
- Delete and rewrite with TDD (X more hours, high confidence)
- Keep it and add tests after (30 min, low confidence, likely bugs)

The "waste" is keeping code you can't trust. Working code without real tests is technical debt.

**"TDD is dogmatic, being pragmatic means adapting"**

TDD IS pragmatic:
- Finds bugs before commit (faster than debugging after)
- Prevents regressions (tests catch breaks immediately)
- Documents behavior (tests show how to use code)
- Enables refactoring (change freely, tests catch breaks)

"Pragmatic" shortcuts = debugging in production = slower.

**"Tests after achieve the same goals - it's spirit not ritual"**

No. Tests-after answer "What does this do?" Tests-first answer "What should this do?"

Tests-after are biased by your implementation. You test what you built, not what's required. You verify remembered edge cases, not discovered ones.

Tests-first force edge case discovery before implementing. Tests-after verify you remembered everything (you didn't).

30 minutes of tests after ≠ TDD. You get coverage, lose proof tests work.

## Common Rationalizations

| Excuse | Reality |
|--------|---------|
| "Too simple to test" | Simple *logic* breaks — test it. Only a change with no behavior at all takes no test, and then it takes none, not an echo. |
| "It's only a string/constant, but the Iron Law says test it" | The Law demands a test for behavior. Manufacturing an echo to satisfy it is ritual, not discipline. |
| "I'll assert the prompt contains the new wording" | That assertion mirrors the literal you just wrote. Only worth it where construction is conditional and it measures which branch ran. |
| "The test fails with 'not defined' — that's my RED" | Nothing executed. Build the skeleton, then get a failing assertion. |
| "I'll do the real/live validation at the end" | The baseline expires the moment you edit. Take it first, and save the output. |
| "I'll stash the change to get the baseline back" | You're paying to undo an ordering mistake. Order it right instead. |
| "I'll test after" | Tests passing immediately prove nothing. |
| "Tests after achieve same goals" | Tests-after = "what does this do?" Tests-first = "what should this do?" |
| "Already manually tested" | Ad-hoc ≠ systematic. No record, can't re-run. |
| "Deleting X hours is wasteful" | Sunk cost fallacy. Keeping unverified code is technical debt. |
| "Keep as reference, write tests first" | You'll adapt it. That's testing after. Delete means delete. |
| "Need to explore first" | Fine. Throw away exploration, start with TDD. |
| "Test hard = design unclear" | Listen to test. Hard to test = hard to use. |
| "TDD will slow me down" | TDD faster than debugging. Pragmatic = test-first. |
| "Manual test faster" | Manual doesn't prove edge cases. You'll re-test every change. |
| "Existing code has no tests" | You're improving it. Add tests for existing code. |

## Red Flags - STOP and Start Over

- Code before test
- Test after implementation
- Test passes immediately
- Can't explain why test failed
- Tests added "later"
- Rationalizing "just this once"
- "I already manually tested it"
- "Tests after achieve the same purpose"
- "It's about spirit not ritual"
- "Keep as reference" or "adapt existing code"
- "Already spent X hours, deleting is wasteful"
- "TDD is dogmatic, I'm being pragmatic"
- "This is different because..."

**All of these mean: Delete code. Start over with TDD.**

## Red Flags - STOP and Rewrite the Test

Different failure: the cycle ran, but RED proved nothing.

- `Expected: FAIL — not defined` / `module not found` / a collection or compile error
- The assertion restates a literal, constant, or prompt string being added in the same change
- You can't name a wrong implementation that would fail it
- The only slow/live/manual check is scheduled after the implementation step
- Reverting or stashing to observe a baseline
- A behavioral claim ("the model stops emitting nitpicks") resting on a unit assertion that a string changed

**These mean: fix the test or the step order. Not: delete the implementation.** Deleting is for code written before any test existed; these are cases where a test existed but was uninformative.

## Example: Bug Fix

**Bug:** Empty email accepted

**RED**
```typescript
test('rejects empty email', async () => {
  const result = await submitForm({ email: '' });
  expect(result.error).toBe('Email required');
});
```

**Verify RED**
```bash
$ npm test
FAIL: expected 'Email required', got undefined
```

**GREEN**
```typescript
function submitForm(data: FormData) {
  if (!data.email?.trim()) {
    return { error: 'Email required' };
  }
  // ...
}
```

**Verify GREEN**
```bash
$ npm test
PASS
```

**REFACTOR**
Extract validation for multiple fields if needed.

## Verification Checklist

Before marking work complete:

- [ ] Every new behavior has a test; every change with no behavior has a stated reason for having none
- [ ] For each test, you can name the wrong implementation it catches
- [ ] Watched each test fail before implementing
- [ ] Each test failed on an **assertion**, not an unresolved name, import, or compile error
- [ ] Every slow/live/manual baseline was captured *before* the implementation, and its output saved
- [ ] Wrote minimal code to pass each test
- [ ] All tests pass
- [ ] Output pristine (no errors, warnings)
- [ ] Tests use real code (mocks only if unavoidable)
- [ ] Edge cases and errors covered

Can't check all boxes? You skipped TDD. Start over.

## When Stuck

| Problem | Solution |
|---------|----------|
| Don't know how to test | Write wished-for API. Write assertion first. Ask your human partner. |
| Test too complicated | Design too complicated. Simplify interface. |
| Must mock everything | Code too coupled. Use dependency injection. |
| Test setup huge | Extract helpers. Still complex? Simplify design. |

## Debugging Integration

Bug found? Write failing test reproducing it. Follow TDD cycle. Test proves fix and prevents regression.

Never fix bugs without a test.

## Testing Anti-Patterns

When adding mocks or test utilities, read [testing-anti-patterns.md](testing-anti-patterns.md) to avoid common pitfalls:
- Testing mock behavior instead of real behavior
- Adding test-only methods to production classes
- Mocking without understanding dependencies

## Final Rule

```
Production code → test exists and failed first
Otherwise → not TDD
```

No exceptions without your human partner's permission.
