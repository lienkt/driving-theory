# ADR-002: Content as files in the repository

- Status: Accepted (2026-11-25)
- Related: CONTEXT.md decisions D1, D5 and D7, ADR-003, `.claude/skills/add-content`

## Context

Lessons and questions are written by us from the official law text, in three languages. Changes must be reviewable, versioned, and easy to roll back. There is no admin panel in v1, and nobody should type content into the database by hand.

## Decision

**Files are where content is written and edited.** They live in `content/` and are reviewed in pull requests like code:

```
content/
  law/code-2024/             # the law outline (ADR-004): act.yaml, structure.yaml
  signs/                     # the road-sign catalogue (ADR-004): categories.yaml, code-2024/<CAT>.yaml
  speed/                     # folder name = chapter slug
    _chapter.yaml            # position, title {en, fr, nl}, description {…} (optional),
                             # lessons: list of {slug, regions, provisions}, in sidebar order
    built-up-areas.en.md     # front matter: title, meta_description; body: Markdown
    built-up-areas.fr.md
    built-up-areas.nl.md
    questions.yaml           # list of: key, lesson, provision, regions, is_serious_fault,
                             # prompt {…}, explanation {…}, options [{key, correct, text {…}}]
```

Field names follow the data model (CONTEXT.md §3). Updated 2026-11-25 when the importer was built (Phase 2), and again in Phase 8b, when `law-references.yaml` gave way to provisions of `content/law/` (ADR-004):
- **Positions are not written by hand.** Lessons, questions and options get their position from the order of their list. Chapters have an explicit `position`, because each chapter is a separate file.
- **Shared lesson data lives once**, in `_chapter.yaml` (`regions`, `provisions`). The `.md` files only hold what differs per language.
- **"Not translated yet" means the file or text is absent**, such as a missing `built-up-areas.fr.md` or a missing `fr` key. English is required everywhere. For a question, the prompt, explanation and every option must have the same languages.
- **Unknown fields and unexpected files are errors**, so typos never disappear silently.
- `make validate-content` checks everything without a database.

**The database is the single source of truth for the site (D1).** `make import-content` runs `backend/scripts/import_content.py`, and the logic lives in `backend/app/importer/`. It works in two steps:
1. **Validate everything first.** Errors are reported with file and field, for example `content/speed/questions.yaml: question 3: provision "code-2024:art-99" is not in law/code-2024/structure.yaml`, and nothing is written if any file is invalid.
2. **Upsert in one transaction**, keyed by slugs and stable keys. Running it twice changes nothing (not a single UPDATE), and ids stay stable for future progress and exam tables.

**Removed content (decided 2026-11-25, Phase 2):**
- Chapters, lessons, questions and options are never deleted by the importer. If `content/` no longer has one that is in the database, the import fails, lists them, and writes nothing. Renaming a slug or key counts as a removal, and this protects published URLs and future ids.
- Translations and lesson ↔ provision links follow the files: removing `built-up-areas.fr.md` deletes that translation, and the site falls back to English.
- Retiring content on purpose will need a separate, explicit step, to be designed when it's first needed.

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
- Removing or renaming a lesson slug breaks a published URL. The importer refuses it (see "Removed content").
