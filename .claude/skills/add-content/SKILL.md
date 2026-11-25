---
name: add-content
description: Use when adding or changing lessons, quiz questions, law references or road signs in content/.
---

# Add or change content

**Content rule:**
- Write only from the official law text.
- Never copy or paraphrase text, questions, images or road signs from other driving-theory websites or apps.
- If the official text isn't available, stop and ask the owner. Never write rules from memory.

1. **Find the chapter.** Each folder in `content/` is one chapter, and the folder name is its slug. The layout (ADR-002):
   ```
   content/law-references.yaml         list of: key, act, article, url_fr, url_nl, verified
   content/<chapter>/_chapter.yaml     position, title {en, fr, nl}, description {…} (optional),
                                       lessons: [{slug, regions, law_refs}] in sidebar order
   content/<chapter>/<lesson>.<lang>.md
                                       front matter: title, meta_description; body: Markdown
   content/<chapter>/questions.yaml    list of: key, lesson, law_ref, regions, is_serious_fault,
                                       prompt {…}, explanation {…}, options [{key, correct, text {…}}]
   content/signs/                      road signs: not imported yet (CONTEXT.md open question 4)
   ```
2. **Add a lesson** by listing it under `lessons:` in `_chapter.yaml` and creating `<lesson>.en.md`, plus `.fr.md` and `.nl.md` when they're ready.
   - Positions come from list order, so never write `position` or `order` for lessons, questions or options.
   - Slugs and keys are lowercase kebab-case and never change once published. The importer refuses a rename, because it counts as a removal.
   - `quiz` is a reserved lesson slug.
3. **Region** is a list.
   - `[]` (or leaving it out) means the rule applies everywhere.
   - Otherwise list only the specific regions, such as `[brussels]` or `[flanders, wallonia]`.
   - Never list all three regions.
4. **Languages:** English is required everywhere.
   - A translation that isn't ready is simply absent: no `.fr.md` file, or no `fr:` key. Until it exists, the site shows English with a notice.
   - For a question, the prompt, the explanation and every option must have the same languages.
5. **Law references:**
   - Add new ones to `content/law-references.yaml` with `article: "TODO: verify"` and `verified: false`.
   - Fill in `url_fr` and `url_nl` (https). Lessons cite them in `law_refs`, and questions cite one in `law_ref`.
   - Never set `verified: true` yourself.
6. **Questions:**
   - Give each one a stable `key` that is unique across all chapters, and never reuse an old key.
   - Each question has a `lesson` from the same chapter, one `law_ref`, exactly one option with `correct: true`, at least two options, and an explanation.
   - Set `is_serious_fault: true` only when the law classes the error as serious, and mark it "TODO: verify" for the owner.
7. **Never delete** a chapter, lesson, question, option or law reference from `content/` once it has been imported. The import will fail and list it. Ask the owner instead.
8. **Road signs:** use our own SVG or a Wikimedia Commons file, and record the source URL, author, license and license URL. The format is not decided yet (open question 4), so ask first.
9. **Validate** with `make validate-content`, and fix every error. It needs no database.
10. **Stop and show me:**
    - the changed files
    - the law references still marked "TODO: verify" (the validate output lists them)
    - the missing translations

    Wait for approval.
11. **Import** (asks): `make import-content`. A second run must say "nothing changed".
12. **Build and check:** run `make build`. Then confirm:
    - `build/client/{en,fr,nl}/<chapter>/<lesson>/index.html` exist and contain the lesson title;
    - fallback pages show the notice and their canonical URL points to the English page;
    - fallback pages are not in `sitemap.xml`.
