---
name: refine-doc
description: Refine an idea or a draft plan in the project docs (docs/ideas/, docs/plans/) through interview rounds and small experiments, and write the results back into that file. Use when the user asks to clarify, refine, stress-test or decide the open questions of an idea or plan document.
disable-model-invocation: true
---

# Refine an idea or plan document

The document is the only record. Write every fact and decision into it, not into chat notes or new files.

1. Read the document and `docs/README.md`. If `docs/` is missing, ask the user for the document path and do not create `docs/`. Find its open questions. If it has none, list the unknowns between its goal and its steps, and add them as open questions.
2. Sort each question:
   - A fact: the answer is in the code, the tools, the docs or the web. Find it yourself, or with a subagent if one is available. Never ask the user for a fact.
   - A decision: the user must choose.
3. Settle facts first. For a fact that only a test shows, run a small experiment in a scratch directory, not in the repo. Write each fact into the document with its source: a command and its result, `path:line`, or a URL.
4. Ask decisions in rounds:
   - Ask only questions whose answers are not blocked by another open question. Ask at most four per round, the ones that remove the most other questions first.
   - Number each question. Give your recommended answer first, with the tradeoff of each option.
   - Always include the smallest option: do nothing, reuse what exists, or defer. Recommend it unless you can name a concrete case where it fails.
   - Use the host's question tool if it has one; otherwise ask in chat. Wait for the answers.
5. After each round, update the document:
   - Move each settled question to "Decisions" with the answer and the reason.
   - Add the new questions the answers raise.
   - Change the affected sections (roles, steps, verification) to match.
6. Stop when no open question changes what gets built. Then propose one next step: an experiment, moving the idea to `docs/plans/`, or an ADR from `docs/adr/template.md`.

Do not implement the plan or commit unless the user asks. Do not edit `archive/` folders.
