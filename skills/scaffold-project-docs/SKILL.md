---
name: scaffold-project-docs
description: Scaffold or adapt a project's docs workflow for ideas, plans, architecture decisions, and archives. Use when establishing reusable documentation conventions in a fresh or existing repository, rather than generating application code or CI.
disable-model-invocation: true
---

# Scaffold Project Docs

Set up a small documentation workflow with clear placement and lifecycle rules.
Use English unless the user requests another language. Preserve existing project
conventions and custom content; the supplied layout is a default for unset paths.

## Inspect before writing

Resolve the target project from the request or current directory. Read its agent
instructions, root README, existing docs index, and any configured domain paths
(including `docs/agents/domain.md` when present). Inventory existing ideas,
plans, ADRs, templates, and references before choosing locations.

Reuse configured paths even if the files do not exist yet. In particular,
`docs/adr/` and `docs/decisions/` serve the same purpose: preserve the chosen
one, not both. Use `docs/adr/` when the project has neither. Preserve existing glossary names and locations without creating
a glossary. Do not impose a source layout, framework, or application structure.

`docs/ideas/` is the backlog: one idea per file, kept for later. Do not scaffold
or merge `docs/ideation/`: the supermatt `ideate` skill writes ranked reports
there, one dated snapshot per run. Leave those files in place. A survivor worth
keeping becomes a new file in `docs/ideas/`.

For conflicting conventions, ask which to keep. Do not rename or relocate
existing documents during ordinary setup. If migration is requested, show the
source/destination map and obtain agreement on unresolved moves before editing;
a request that already specifies the moves supplies that agreement.

## Scaffold the workflow

Use [the docs index template](assets/docs-readme.md) for `docs/README.md` and
[the ADR template](assets/adr-template.md) for `docs/adr/template.md`.
Adapt paths and examples to the resolved layout. Keep templates generic: do not
copy the current project's name, stack, tracker, or infrastructure into them.

On a fresh project, create only the docs index, ADR template, and a short agent
instruction pointer. Create content directories and archives lazily; no empty
folders, `.gitkeep` files, sample decisions, or invented plans. The template is
real content and justifies its containing ADR directory.

On an existing project, merge missing lifecycle guidance into the docs index and
reuse its ADR template. Preserve custom sections and names. A rerun should
produce no changes when the workflow is already established. Do not replace a
whole document with the template or silently rewrite accepted decisions.

Update the existing agent instruction file at its documentation section. Follow
any existing delegation between `AGENTS.md` and `CLAUDE.md`; if both independently
own conflicting documentation rules, ask which is authoritative. If neither
exists, create `AGENTS.md` with just this pointer, adapted to the resolved path:

```markdown
## Project documentation

Follow [docs/README.md](docs/README.md) for placement, naming, and lifecycle rules.
Skip `archive/` folders unless the task requires history.
```

Add or update a docs link in the root README if that file exists. Do not create
a root project README solely to add the link. Keep new links relative to the
file containing them.

Keep application code, CI, tracker configuration, labels, and external peer
settings outside this skill's scope. Preserve existing `docs/agents/` settings;
their setup remains a separate task with no dependency on this skill.

## Verify and report

Review the diff for preserved user content and consistent configured paths.
Check new links, including the docs index's template link and agent pointers.
Paths documented for future content need not exist yet. Ensure reruns will
find and reuse the sections just written rather than append duplicates.

For an approved migration, preserve filenames unless a rename was requested,
repair inbound and outbound relative links, and retain existing outcome notes.
Do not infer completion from age or archive work with unresolved items.

Report the files changed and any unresolved convention conflict or verification
gap. Ordinary documentation scaffolding does not require application tests.
