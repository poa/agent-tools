# Integration

## From another rewrite skill

Add one step at the end of the rewrite skill's process. The wording below fits the `## Process` section of asd-ste100 and asd-ste100-ru.

```markdown
5. If the rewrite-fidelity skill is installed, save the original and the rewrite to two files and run
   `python3 <rewrite-fidelity>/scripts/fidelity.py original.txt rewrite.txt`.
   Fix every error-level finding that is a real meaning change. Then do the claim check in
   rewrite-fidelity's SKILL.md (Pass 2). Do not show this check to the user unless they asked for it.
```

The step says "if installed" so the host skill still works without it.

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
