# ADR-002: Content as files in the repository

- Status: Accepted (2026-11-25)
- Related: CONTEXT.md decisions D1, D5 and D7, ADR-003, `.claude/skills/add-content`

## Context

Lessons and questions are written by us from the official law text, in three languages. Changes must be reviewable, versioned, and easy to roll back. There is no admin panel in v1, and nobody should type content into the database by hand.

## Decision

**Files are where content is written and edited.** They live in `content/` and are reviewed in pull requests like code:

```
content/
  law-references.yaml        # key, act, article ("TODO: verify"), url_fr, url_nl, verified
  signs/                     # road-sign SVGs + signs.yaml (source, author, license, license URL)
  speed/
    _chapter.yaml            # slug, order, title + meta_description in en/fr/nl
    built-up-areas.en.md     # frontmatter: slug, order, region, law_refs, title, meta_description
    built-up-areas.fr.md
    built-up-areas.nl.md
    questions.yaml           # questions with en/fr/nl text, options, lesson_slug, law_ref, is_serious_fault
```

The exact field names follow the data model, which is fixed in Phase 1.

**The database is the single source of truth for the site (D1).** `make import-content` runs `backend/scripts/import_content.py`, and the logic lives in `backend/app/importer/`. It works in two steps:
1. **Validate everything first.** Errors are reported with file and field, for example `content/speed/questions.yaml: question 3: law_ref "x" does not exist`, and nothing is written if any file is invalid.
2. **Upsert in one transaction**, keyed by slugs and stable keys. Running it twice changes nothing, and ids stay stable for future progress and exam tables. What happens to rows whose files were removed gets decided in Phase 2.

**Rules the importer enforces:**
- every lesson and question has English text;
- every question references a law article and has exactly one correct option;
- `region` follows the convention in D5, where `[]` means "applies everywhere";
- every road sign records its source and license (D7).

Law article numbers stay `"TODO: verify"` and `verified: false` until the owner confirms them.

**Content rule:** write only from the official law text. Never copy or paraphrase other driving-theory websites or apps.

**A content change is only visible after a rebuild:** `make import-content`, then `make build`, then redeploy the static files (ADR-003).

## Alternatives considered

- **Editing the database directly.** No review, no history, and easy to break. Rejected.
- **A CMS or admin panel.** Out of scope for v1. It can be added later, since it would write to the same tables. At that point the files would stop being the place content is edited, which would need a new ADR.
- **Building pages straight from the files, without a database.** See ADR-003.

## Consequences

- Content contributors need Git, and content errors surface as validation messages in CI.
- The importer and its validation are the guard on content quality, so they need thorough tests.
- Removing or renaming a lesson slug breaks a published URL. The importer should warn about this.
