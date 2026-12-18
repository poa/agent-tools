# Project Documentation

Project documentation records open ideas, planned work, the current architecture,
and decisions with their rationale. Application code, runtime configuration, and
component documentation remain with their owners.

| Path | Holds | File name |
|---|---|---|
| `ideas/` | Open ideas, questions, and observations, one per file. | `YYYY-MM-DD-<slug>.md` |
| `ideas/archive/` | Completed or dropped ideas. | Same name, moved. |
| `ideation/` | Reports from the `ideate` skill: ranked ideas and cut ideas, one snapshot per run. Move a survivor worth keeping to `ideas/`. | `YYYY-MM-DD-<topic>.md` |
| `plans/` | Unfinished plans: draft, approved, or in progress. Include context, steps, and verification. | `YYYY-MM-DD-<slug>.md` for new plans. |
| `plans/archive/` | Finished or dropped plans, kept as a record. | Same name, moved. |
| `adr/` | Architecture decision records (ADRs), one decision per file. | `NNNN-<slug>.md`, from [the template](adr/template.md). |
| `arch/` | The current system: components, boundaries, data flow, and deployment. | `<slug>.md` |
| `troubleshooting/` | Current diagnostic procedures and known issues. | `<slug>.md` |

## Lifecycle

The folder is the state: files directly under `docs/ideas/` and `docs/plans/`
show what is still in play. Agents skip `archive/` folders unless the task needs
history. Create directories only when the first file belongs there.

Before archiving an idea or plan, record its outcome near the top: completed or
dropped, the date, and the reason. For completed plans, record verification
results and any gaps; for superseded documents, link to the successor. Move the
file into its own `archive/` directory with the same name and update inbound and
outbound relative links. Keep plans with unresolved work active unless that work
has been explicitly dropped or transferred to a linked successor. Preserve
existing filenames; use the date format above for new plans.

Accepted ADRs stay in `adr/`; do not archive them or rewrite their decision
and rationale. Record a changed decision in a new ADR linked to the old one.
The old record may receive status updates, a superseding ADR link, and corrections
to typos or links that preserve its meaning. Allocate the next unused sequential
number across all ADRs, including superseded ones. Do not reuse numbers.

`arch/` describes the system as it is now and is edited in place. `adr/` records why a decision was made and is never rewritten. When a new ADR changes the system, update the matching `arch/` page in the same change.
