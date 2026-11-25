# Architecture decision records

One short file per decision: why we chose something, and what it costs. An accepted ADR is not edited later. When a decision changes, a new ADR supersedes it.

| ADR | Title | Status |
|---|---|---|
| [ADR-001](ADR-001-i18n-and-urls.md) | Languages and URL scheme | Accepted (2026-11-25) |
| [ADR-002](ADR-002-content-as-files.md) | Content as files in the repository | Accepted (2026-11-25) |
| [ADR-003](ADR-003-prerendering-build-data.md) | Pre-rendering, and where build-time data comes from | Accepted (2026-11-25) |
| [ADR-004](ADR-004-law-structure-and-sign-catalogue.md) | The law as a structure, and a road-sign catalogue | Accepted (2026-11-25) |

## Template

```markdown
# ADR-NNN: Title

- Status: Proposed | Accepted (date) | Superseded by ADR-NNN
- Related: CONTEXT.md decision Dn, other ADRs

## Context
What problem we are solving and what constrains the choice.

## Decision
What we do, stated plainly.

## Alternatives considered
Each option, and why it lost.

## Consequences
What gets easier, what gets harder, and what must be done because of this.
```
