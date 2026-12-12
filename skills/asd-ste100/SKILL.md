---
name: asd-ste100
description: "Rewrite English text so it cannot be misread: tool descriptions, error messages, system prompts, inter-agent instructions, status messages, README and docs wording. Use when text must be parsed without a human to resolve ambiguity and misreading has a real cost, and whenever the user asks to make text clearer, plainer, shorter, less wordy or less hedged, or to remove jargon, marketing words or hedges, even if they never name a standard. Also for Simplified Technical English, ASD-STE100, disambiguate, plain-language or controlled-language rewrites. Not for Russian text (use asd-ste100-ru), creative or marketing copy, typo fixes, translation, or checking whether a rewrite kept the meaning (use rewrite-fidelity)."
metadata:
  version: 0.4.1
---

# Simplified Technical English (ASD-STE100)

ASD-STE100 is a controlled-language standard built by the aerospace and defense industry to stop technicians from misreading English instructions. It removes the two biggest sources of misreading: words with more than one meaning, and sentences with more than one possible structure.

This skill applies that discipline for a different reader: an **AI agent or a downstream system** that must parse an English string (an error message, a tool description, an inter-agent instruction, a status report) with no human to resolve ambiguity. If a technician can misread "close the valve" as an adjective, so can a language model.

Use it when text reads as dense, hedged, jargon-heavy or easy to misparse, and a misreading has a real cost. Do not use it for creative or marketing copy: STE is deliberately flat and literal.

## Two Modes

Pick a mode before rewriting. If the user does not say which, infer it from the text type. Keep the choice internal unless the user asks for the rule table.

- **Strict**: procedures, error messages, tool and function descriptions, inter-agent instructions, safety text. Apply every rule below, including the length caps and one-word-one-meaning.
- **STE-flavored**: READMEs, PR descriptions, changelogs, explanatory prose. Apply the structural rules in full. Treat the lexical rules as advisory: prose needs some range, and a strict rewrite of prose reads as a personality transplant.

## Source and Scope

The skill encodes the **rule categories** of ASD-STE100 Issue 9. It does not reproduce ASD's ~900-word approved dictionary, which is not free to redistribute. It applies the principle (the plainest common word, used the same way every time) and does not claim dictionary compliance. For real maintenance documentation, check the text against the official standard. Details and sources: `references/writing-rules.md`.

## Core Rewrite Rules

**Structural rules** need no dictionary: apply them with confidence. **Lexical rules** are defined by the official dictionary: apply them as a direction of travel and say so, rather than implying compliance you cannot verify.

### Structural rules

| Rule | Do | Don't |
|---|---|---|
| Active voice | "The agent deletes the file." | "The file is deleted." Exception: the actor is unknown or irrelevant |
| No phrasal verbs (9.3) | "Remove the panel." "Start the job." | "Take off the panel." "Spin up the job." |
| One instruction per sentence | "Open the file. Read line 3." | "Open the file and read line 3, then check if it matches." |
| Sentence length | At most 20 words for instructions, 25 for descriptions | Long compound or subordinate sentences |
| No semicolons (8.1) | Split into separate sentences | Any semicolon. STE bans the mark outright. Other punctuation is allowed |
| Noun clusters | At most 3 words stacked ("fuel pump valve") | "high pressure fuel pump inlet valve assembly" |
| No ellipsis | Keep subject, verb and article explicit | "Files not backed up will be lost" (which files?) |
| Keep modality | "The request **may have** failed." stays "may have" | Turn a hedge into a fact, or invent a certainty |
| Paragraphs | One topic, at most 6 sentences | Multi-topic paragraphs |
| Lists | A numbered or bulleted list for 3+ steps or conditions | A sequence buried in one prose sentence |

### Lexical rules (direction of travel)

- One word, one meaning: pick one verb for one action and reuse it ("check", never "check"/"verify"/"confirm" for the same action).
- One part of speech per word: prefer "Apply oil to the valve" to "Oil the valve". Do not claim compliance.
- Verb, not noun (3.7): "Analyze the log", not "Perform an analysis of the log".
- Domain terms: keep necessary technical terms and define each once if it is not common English.

### Simple tenses

STE allows infinitive, imperative, simple present, simple past and simple future. It excludes present perfect: "we received the report", not "we have received the report". **Exception: where the compound form carries information the simple form cannot (current relevance, or a hedge as in "may have failed"), keep it and flag the departure.**

## Scan Checklist

Six mechanical habits cause most hard-to-parse text. Scan for all six before you rewrite.

1. **Synonym rotation**: one thing gets several names ("user", "customer", "client"). Pick one name.
2. **Hedge stacking**: helper verbs and qualifiers pile up until nothing is asserted. State the claim or delete it.
3. **Nominalization**: an action frozen into a noun ("perform an analysis of"). Use the verb.
4. **Marketing adjectives**: seamless, robust, powerful, cutting-edge. Delete, or give the measurement that earns the claim.
5. **Run-on sentences**: ideas joined by semicolons or em dashes. One idea per sentence.
6. **Soft phrasal verbs**: spin up, reach out, dive into. Use the plain verb.

## Process

1. Pick the mode (Strict or STE-flavored).
2. Read the input once for meaning. Do not rewrite before you know what it must still say afterward.
3. Walk it sentence by sentence. Flag every rule violation and every habit from the checklist. In STE-flavored mode, flag the lexical rules but do not enforce them. For a mechanical first pass, run `scripts/ste-lint.py` (stdin or file args; `--json`, `--baseline N`, `--disable rule1,rule2`; the linter has no flavored mode, so pass `--disable synonym-rotation` to drop that rule). It never flags hedges or modality.
4. Rewrite each flagged sentence and keep the meaning exactly. If a rewrite would drop necessary precision (a safety condition, a scope qualifier, a number), keep the longer phrasing and flag it.
   - **Check modality before you commit to a rewrite.** Hedges ("may", "could", "is likely to") carry the author's confidence, and confidence is content. A shorter sentence that turns a hedge into a fact is a different claim. This is the most common way a well-meant STE rewrite goes wrong.
   - Never add a fact the source did not state: a cause, a frequency, a mechanism.
5. Check whether a `rewrite-fidelity` folder sits next to the folder of this skill. If it does, do this step before you answer, even for a short text. First read the `SKILL.md` in the `rewrite-fidelity` folder. Save the original text and the rewrite in two files. Run `python3 "<rewrite-fidelity folder>/scripts/fidelity.py" original.txt rewrite.txt`. On Windows the command is `python`. Then do Pass 2 (the claim check) from that `SKILL.md`. Fix every change of meaning. The answer contains only the rewritten text. Do not add a line about the check, its result or what you fixed, unless the user asked for it.
6. Output the rewritten text (see Output Format).
7. If the input already complies, say so. Do not force changes onto compliant text.

## Output Format

**Default: the rewritten text, and nothing else.** Callers paste it into a tool description, an error string or a prompt. Add no preamble, mode announcement, violation count, summary of changes, rule table or closing offer.

One permitted addition: if step 4 kept a longer phrasing on purpose, add one line after the text, prefixed `Kept as-is:`, naming the phrase and the precision that would have been lost.

**On request** ("show the diff", "which rules did it break", "before/after"), output this table instead, then a one-line note on anything you did not simplify and why:

```markdown
| Rule violated | Original | Simplified |
|---|---|---|
| Present perfect tense | "We have received your request." | "We received your request." |

Mode: Strict. 1 violation found.
```

## Boundaries

**Will:** rewrite ambiguous or dense English into short, single-meaning, active-voice sentences. Preserve every fact, condition and scope qualifier, and the strength of every hedge. Suggest a one-line glossary entry for domain terms that must stay.

**Will not:**
- Silently drop a safety condition, exception or scope qualifier to shorten a sentence. Flag the trade-off.
- Convert "may have failed" into "failed", or "could be caused by X" into "X is the cause". Losing a hedge changes the claim.
- Simplify creative, marketing or persuasive copy where voice and nuance are the point.
- Guarantee aerospace-grade STE compliance. This is a clarity tool inspired by STE, not a certified authoring tool.
- Make weak content true or useful. STE fixes the form of a text, not its substance. If the text has nothing to say, say so instead of polishing it.
- Shorten past the point of clarity. Remove ambiguity; stop when the sentence is unambiguous, not when it is shortest.

## Additional Resources

- `references/writing-rules.md`: the 9 rule sections, dictionary structure, and sources.
- `examples/before-after.md`: worked examples.
- `scripts/ste-lint.py`: stdlib-only linter for the structural rules. Exit 1 when hard violations exceed `--baseline` (default 0). Advisory findings (passive voice, compound tenses) never fail the run.
