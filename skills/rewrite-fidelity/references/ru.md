# Russian text

Read this file when the original or the rewrite has Cyrillic text. It does not replace `SKILL.md`.

## What the script matches

| Check | Examples |
|---|---|
| `modal.require` | должен, обязан, необходимо, нужно, надо, требуется, обязательно |
| `modal.prohibit` | нельзя, запрещено, не должен, не допускается, недопустимо, не разрешается, ни в коем случае, "не используйте" (a polite negative imperative) |
| `modal.not-recommend` / `.soft` | не следует, не рекомендуется, не стоит, нежелательно / лучше не, желательно не, старайтесь не, избегайте |
| `modal.not-required` | не нужно, не надо, не требуется, необязательно, не обязан, нет необходимости |
| `modal.possibility` | возможно, возможная (причина), вероятно, наверное, по-видимому, кажется, похоже, скорее всего, не исключено, маловероятно |
| `modal.approx` | примерно, приблизительно, ориентировочно, около / порядка / почти before a number |
| `modal.recommend` | следует, рекомендуется, советуем, желательно, целесообразно, предпочтительно |
| `modal.may` | может, могут, можете (permission, possibility or ability) |
| `condition` | если, когда, пока, иначе, кроме, за исключением, в противном случае, при условии, в случае, как только, перед, после |
| `scope.limit` / `compare.op` | не более, не менее, максимум, минимум, свыше, более 5, "90% и более", только, лишь |

Numbers: Russian number words in all case forms (`двух`, `трёх`, `пятью`) equal digits. "один" counts only before a unit ("один раз"). A decimal comma equals a decimal point. "Шаг 3", "пункт 2" and "3-й" are labels, not numbers.

## What to check in Pass 2

- "должен" -> "следует" or "можно": the requirement became advice or permission.
- "может" dropped: the script only warns. Decide whether it was a hedge ("сервер может упасть") or ability ("может быть пустым").
- "не" moved to another verb: "не рекомендуется удалять" and "рекомендуется не удалять" differ in scope.
- "только" or "лишь" moved to another noun: "только на сервере db-1" and "на сервере только db-1" are different claims.
- A condition split off from its instruction: "Кроме случаев, когда ..." became its own sentence. See `examples/ru-detached-condition`.
- Imperatives ("Проверьте", "Не удаляйте") carry a requirement or a ban, but the script counts only "не + imperative" (as a prohibition). A plain imperative is not counted. So "необходимо проверить" -> "Проверьте" gives an error on `modal.require`: this is expected. Decide in Pass 2 whether the imperative keeps the same strength, then report it as a real change or as a harmless restructuring.
- "около", "примерно" before a number word ("около двух часов") are counted. "где-то" before a noun is not.

## Known limits

- Stems and case forms are listed by hand. A rare form is not matched.
- "до" ("до 5", "от 1 до 5") is not a bound.
- "1 000" (space as thousands separator) counts as two numbers. Write "1000" or "1 000" the same way in both texts.
- A Latin letter and a Cyrillic letter that look the same ("A" and "А") are different labels in the comparison check.
- "лучше", "больше", "выше" and similar words are also adverbs or modal words ("лучше не удалять"). The comparison check skips "лучше не", but a rare sentence can still give a false "added" or "lost" warning. Read it.
