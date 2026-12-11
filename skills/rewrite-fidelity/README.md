# rewrite-fidelity

Compares an original text with its rewrite and finds lost or changed numbers, code, conditions, negations, bounds, threshold direction, comparison direction, claim strength and requirement strength. Use it as a skill or run the Python script alone. It supports English and Russian.

## Upstream

This is a fork of [meiluosi/rewrite-fidelity-skill](https://github.com/meiluosi/rewrite-fidelity-skill) (MIT, see `LICENSE`). The upstream version supports English and Chinese.

| | |
|---|---|
| Based on upstream commit | `042fd40a09c4a9af5c4569fa038ca09bcebf110d` (version 0.1.2) |
| Changed here | Chinese word lists, number parser, comparison patterns, examples and docs removed. Russian equivalents added. The dead `operator_counts` function removed. The CI workflow removed. |
| Not changed | The check design, the output format, the English patterns, `LICENSE`. |

### Updating from upstream

This fork is not in `external.txt`: `install-external.sh` would install the original over it. Check and port changes by hand.

1. Check for news: `git ls-remote https://github.com/meiluosi/rewrite-fidelity-skill HEAD`. If the hash equals the base commit above, stop.
2. Clone it into a temp folder and list the changes: `git log --oneline 042fd40..HEAD` and `git diff 042fd40..HEAD -- scripts/fidelity.py SKILL.md references/`.
3. Port each change by hand. Take English patterns, new checks and bug fixes as they are. For a new Chinese word list, write the Russian equivalent or skip it, and say which in the commit message.
4. For each ported change, add a case to `SELFTEST` in `scripts/fidelity.py`.
5. Run `python3 scripts/fidelity.py --selftest` and `sh examples/run-examples.sh`.
6. Set the new base commit and version in this table.

## Use

In an agent session, give both texts and ask to check the rewrite, for example "check that the rewrite kept the meaning". `SKILL.md` describes the two passes (script, then claim check by the model).

Standalone, with Python 3.8+ and no other packages:

```bash
python3 scripts/fidelity.py original.txt rewrite.txt   # exit 1 on error-level findings
python3 scripts/fidelity.py --json original.txt rewrite.txt
python3 scripts/fidelity.py --selftest
sh examples/run-examples.sh
```

## What it checks

| Original | Rewrite | What changed |
|---|---|---|
| Запрос, **возможно**, не выполнился | Запрос не выполнился | A guess became a fact. |
| Retry **at most** 3 times | Retry 3 times | A bound became an exact value. |
| Тайм-аут **около** 5 секунд | Тайм-аут 5 секунд | A precision the source did not claim. |
| Вызывающий код **должен** получить токен | Вызывающему коду **следует** получить токен | MUST became SHOULD. |
| **Не** более 200 МБ | Более 200 МБ | The bound flipped. The count did not change. |

The script extracts these from both texts and compares them: literals (code, URLs, paths, flags, identifiers, versions), numbers (normalized: `три` = `3` = `three`, `0,5` = `0.5`), modality (require, prohibit, recommend, permit, ability, hedge, approximation), conditions, negation, scope and bounds, threshold direction, comparison direction, and claim strength. `SKILL.md` has the full table.

The script is a mechanical first pass. Matching counts do not prove matching meaning: see [`examples/ru-detached-condition`](examples/ru-detached-condition), a bad rewrite with 0 script errors. So `SKILL.md` also requires a claim-by-claim check by the model.

## Limits

- The rules are regular expressions, not a parser. Expect some false positives. Read the context snippet before you act on a finding.
- Russian words are matched by stems and case forms listed by hand. A form that is not in the list is not counted.
- Russian "может" is counted in its own bucket (`modal.may`): it means permission, possibility or ability. Pass 2 decides.
- A range written "от 1 до 5" is not a bound: "до" is too common to count.
- Numbers with a space as the thousands separator ("1 000") count as two numbers.
- Only values are compared, not units.
- The comparison check reads a short span around the marker. It misses long or nested sentences and comparisons without a marker.
- Both texts must be in the same language. Mixed English and Russian text is supported. It is not a translation checker.

Related skills: `asd-ste100` and `asd-ste100-ru` rewrite text. This skill checks the result. See [`references/integration.md`](references/integration.md).
