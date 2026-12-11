---
name: rewrite-fidelity
description: "Use after any rewrite, simplification, or plain-language pass, in English or Russian, to check that the new text still says what the original said: same numbers, same code and identifiers, same conditions and exceptions, same requirement strength (MUST/SHOULD/MAY, должен/следует/можно), same hedges (may have / возможно), same negations and scope, same threshold direction (at least vs at most, не менее vs не более), same comparison direction (A beats B vs B beats A), no stronger claim (suggests vs proves, возможно vs точно). Pairs with asd-ste100, asd-ste100-ru and any other rewrite skill. Triggers: check the rewrite, did the rewrite change the meaning, verify nothing was lost, fidelity check, проверь, не изменился ли смысл после переписывания, сверь исходный текст и новую версию, проверка точности пересказа. Not a style checker: it never judges whether the rewrite reads better."
version: 0.1.2-ru.1
---

# Rewrite Fidelity

A simplifying rewrite has two ways to fail. It can stay hard to read, and style linters catch that. Or it can read well and say something different, and style linters cannot catch that, because they only see one text. This skill compares the original with the rewrite and looks for the second failure.

The costly changes are small. Dropping "may have" turns a guess into a fact. Dropping "unless" widens an instruction. Changing "должен" to "следует" turns a requirement into advice. Changing "около 5 секунд" to "5 секунд" claims a precision the author did not have. Each of these makes the sentence shorter and cleaner, so a rewriter is tempted to make them.

This fork supports English and Russian. If the text has Cyrillic, read `references/ru.md` before Pass 2.

## When to Use

- After you rewrite text with any simplification skill (asd-ste100, asd-ste100-ru, or a plain request to "make this clearer").
- When the user asks whether a rewrite kept the meaning, or wants an audit of someone else's edit.
- Before you ship a rewritten tool description, error message, system prompt, or procedure.

Do not use it to judge style. It has no opinion about whether the rewrite reads better.

## Process

Run both passes. The script is fast and never forgets a number. The model pass catches what the script cannot see: a condition that is still present but now attaches to a different action, or a negation that moved to a different verb.

### Pass 1 - mechanical check

Save the original and the rewrite to two files, then run:

```bash
python3 scripts/fidelity.py original.txt rewrite.txt
```

The script compares:

| Check | What must match | Severity when lost |
|---|---|---|
| `literal.*` | code spans and blocks, URLs, paths, file names, flags, identifiers, error codes, versions - verbatim | error |
| `number` | every number, normalized (`три` = `3` = `three`, `0,5` = `0.5`) | error, also when a number is **added** |
| `modal.require` / `modal.prohibit` | must, shall, Do not ..., должен, необходимо, нельзя, запрещено, не используйте ... | error in both directions |
| `modal.possibility` | may have, might, could, likely, возможно, вероятно, наверное ... | error when lost |
| `modal.approx` | about, ~, около, примерно, приблизительно ... | error when lost |
| `modal.not-recommend` / `modal.not-required` | should not, need not, не следует, не нужно ... | error when lost |
| `modal.not-recommend.soft` | had better not, лучше не, желательно не ... | warning. Kept apart from `not-recommend` on purpose: in an agreement eval readers took "default: no" for the soft form and "left to the reader" for the plain form |
| `condition` | if, unless, until, otherwise, before, если, кроме, иначе, пока, перед ... | error when lost |
| `scope.limit` | at most, only, more than, не менее, не более, только, свыше ... | error when lost |
| `negation` | not, never, without, не, нет, без ... | warning |
| `scope` | all, every, some, все, каждый, некоторые ... | warning |
| `modal.recommend` / `permit` / `ability` / `may` | should, can, may, следует, можно, может ... | warning |
| `literal.quoted` | "UI labels", «текст ошибки» | warning |
| `compare.op` | threshold direction. Words and symbols share four buckets: >= (at least, не менее, и более), <= (at most, не более, и менее), > (exceeds, свыше, превышает), < (менее, ниже). The same total moving between buckets is a **flipped bound** (error): не более -> более, at least -> at most, `p < 0.05` -> `p > 0.05`. Fewer thresholds is a lost bound (warning). More thresholds is left to `scope.limit`. "и более" -> >= is not a change | error / warning |
| `compare.dir` | who beats whom between two things (thresholds such as "exceeds 5" are `compare.op`, not this check): each comparison ("A is better than B", "A лучше, чем B", "A превосходит/уступает B", "A > B") becomes a (winner, loser) pair. A pair that returns **reversed** is an error; a lost or new comparison is a warning. Operands are matched fuzzily (a trailing label such as "method A" must match exactly) | error / warning |
| `strength` | claim-strengthening words. Unambiguous ones (proves, definitely, guarantees, доказано, несомненно, гарантирует) are an **error** when the rewrite has more. Ambiguous ones (always, clearly, всегда, полностью, очевидно) only warn. Fewer of either is a warning | error / warning |

Errors exit 1. The text output ends with `RESULT: FAIL | PASS WITH WARNINGS | PASS` (`result` in `--json`); quote that line when you hand the check on to another skill or a person. A PASS means nothing mechanical changed, not that the meaning is equivalent. `--json` gives structured output. `--strict` also fails on warnings. `--ignore scope,negation` skips checks by name prefix.

A count that goes **up** is usually a split sentence that repeats "if" or "не". Read it, but expect it to be harmless. The exception is a new requirement or prohibition: that is a new instruction, so it stays an error.

### Pass 2 - claim check (model)

Matching counts do not prove matching meaning. "Retry unless the job is running" and "Run the job unless you retry" have the same markers. For each sentence of the original:

1. List its atomic claims: one actor, one action or state, plus its condition, scope, strength, and certainty. Write them as short lines, not prose.
2. Find each claim in the rewrite. Check that the condition still attaches to the same action, the negation to the same verb, and the scope word to the same noun.
3. Find each claim in the rewrite that has no source in the original. A new cause, frequency, actor, or mechanism is an added fact, even when it is probably true.

Go through the findings from Pass 1 one by one. For each one, say whether it is a real change or a harmless restructuring, and why.

### Output

Default output, when the user only wants a verdict:

```
Fidelity: <PASS | CHANGES FOUND>
- <check>: <original phrase> -> <rewrite phrase>. <one-sentence consequence>.
```

List only real changes. Do not list harmless restructurings unless the user asks for the full audit. If there are changes, offer a corrected rewrite that keeps the improved style and restores the lost content. Do not revert to the original wording without a reason. Write the report in the language of the user's request.

When the user asks for the full audit, add a table with one row for each original claim: `claim | found in rewrite | status (kept / changed / lost / added)`.

## Boundaries

**Will:**
- Report every number, literal, modal, condition, negation, and scope marker that the rewrite lost or added.
- Separate real meaning changes from harmless restructuring, and give a reason for each call.
- Suggest a fix that keeps the new style and restores the meaning.

**Will not:**
- Claim that a rewrite is meaning-preserving because the script found no differences. The script checks markers, not meaning. Say "no mechanical differences found" and then report the result of Pass 2.
- Judge readability, tone, or style.
- Treat a hedge as noise. "May have failed" and "failed" are different claims.
- Translate. The two texts must be in the same language. Mixed English and Russian text is supported.

## Known Limits

- Regex heuristics, not a parser. Expect some false positives. Read the context snippet before you act on a finding. Russian-specific limits are in `references/ru.md`.
- English "may" is both permission and possibility. The script counts it in its own bucket and leaves the decision to Pass 2. Russian "может" works the same way.
- Units are not normalized: "30 s" and "30 с" match on the value 30, and the script does not compare units.
- `compare.op` buckets are matched by word lists. A bound written in words not on the lists ("no greater than", "не дольше") is not counted, so a flip involving only such words is not seen. `strength` is a word-count heuristic: it cannot tell a strengthened claim from a rewrite that merely uses a different intensifier.
- `compare.dir` reads a short span on each side of the comparison marker, so long or nested operands and comparisons expressed without a marker ("A leads B by 3 points", "B, unlike A, fails") are not seen; a comparison reworded beyond recognition shows up as a lost + added warning pair, which Pass 2 must resolve by reading.
- Bare "one" and "один" count as numbers only before time or size units, so that articles and pronouns are not counted as numbers.

## Additional Resources

- `scripts/fidelity.py` - the mechanical check. Stdlib only, Python 3.8+. `--selftest` runs the built-in cases.
- `examples/` - original/rewrite pairs with expected findings. `examples/run-examples.sh` runs them all.
- `references/ru.md` - Russian markers, how the script handles them, and what to watch for in Pass 2. Read it only for Russian text.
- `references/integration.md` - how to call this check from asd-ste100, asd-ste100-ru, or a CI job.
- `README.md` - upstream link, base commit and the update procedure.
