# Integration

## From another rewrite skill

Add one step before the output step of the rewrite skill's process. The wording below is the one that asd-ste100 and asd-ste100-ru use.

```markdown
5. Check whether a `rewrite-fidelity` folder sits next to the folder of this skill. If it does, do this step
   before you answer, even for a short text. First read the `SKILL.md` in the `rewrite-fidelity` folder.
   Save the original text and the rewrite in two files. Run
   `python3 "<rewrite-fidelity folder>/scripts/fidelity.py" original.txt rewrite.txt`. On Windows the command
   is `python`. Then do Pass 2 (the claim check) from that `SKILL.md`. Fix every change of meaning. The answer
   contains only the rewritten text. Do not add a line about the check, its result or what you fixed, unless
   the user asked for it.
```

The step tests for the folder, so the host skill still works without it. Keep the order (read `SKILL.md` first), one action per sentence, and the answer rule at the end: a shorter "if installed, run the script" wording lets a model skip Pass 2.

## In CI

The script exits 1 on error-level findings, so it can gate a pull request that rewrites docs. Keep the pre-rewrite text from the base branch:

```yaml
- name: Fidelity check on rewritten tool descriptions
  run: |
    for f in $(git diff --name-only origin/main -- 'tools/*.md'); do
      git show origin/main:"$f" > /tmp/original.md || continue
      python3 rewrite-fidelity/scripts/fidelity.py /tmp/original.md "$f"
    done
```

This only makes sense for a pull request whose purpose is to rewrite text. A pull request that changes behavior also changes the facts, and the check will report those changes as errors.

## As a library

```python
from fidelity import compare   # scripts/ on sys.path
findings = compare(original_text, rewrite_text)
errors = [f for f in findings if f["severity"] == "error"]
```

Each finding is a dict with these keys: `severity`, `check`, `change`, `original`, `rewrite`, `items`, `message`.
