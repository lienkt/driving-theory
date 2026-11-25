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
   content/law/<act>/act.yaml          the act: key, NUMAC, dates, title and official_url {fr, nl, en}
   content/law/<act>/structure.yaml    the nested outline (kind, number, heading {…}, verified, children)
   content/signs/categories.yaml       the sign categories (ADR-004)
   content/signs/<act>/<CAT>.yaml      one list of signs per category (code, names, relations, …)
   content/<chapter>/_chapter.yaml     position, title {en, fr, nl}, description {…} (optional),
                                       lessons: [{slug, regions, provisions}] in sidebar order
   content/<chapter>/<lesson>.<lang>.md
                                       front matter: title, meta_description; body: Markdown
   content/<chapter>/questions.yaml    list of: key, lesson, provision, regions, is_serious_fault,
                                       prompt {…}, explanation {…}, options [{key, correct, text {…}}]
   ```
   Nothing else may sit at the root of `content/`: only folders.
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
5. **Law references (provisions, ADR-004):**
   - Cite a provision as `<act>:<key>`, for example `code-2024:art-10` or `code-2024:art-10.p-1.pt-3`. Lessons list them in `provisions`, and a question cites one in `provision`.
   - The provision must already be in `content/law/<act>/structure.yaml`. If it isn't, add it to the outline with `verified: false` and show it to the owner. The outline comes from the Vias outline, and the wording from the Moniteur belge (D9).
   - Never set `verified: true` yourself. Until the owner checks the article, it stays "TODO: verify".
6. **Questions:**
   - Give each one a stable `key` that is unique across all chapters, and never reuse an old key.
   - Each question has a `lesson` from the same chapter, one `provision`, exactly one option with `correct: true`, at least two options, and an explanation.
   - Set `is_serious_fault: true` only when the law classes the error as serious, and mark it "TODO: verify" for the owner.
7. **Never delete** an act, provision, sign category, sign, chapter, lesson, question or option from `content/` once it has been imported. The import will fail and list it. Ask the owner instead.
8. **Road signs:** add them to `content/signs/<act>/<CAT>.yaml` (ADR-004). Images must be our own SVG or a Wikimedia Commons file (D7):
   - put the file in `content/signs/<act>/<CAT>/` and list it under the sign: `images: [{variant: "50", value: "50", file: C43-50.svg, source: own, license: CC0-1.0}]`;
   - a Wikimedia Commons file also needs `source_url`, `author` and `license_url`;
   - SVGs must be plain drawings: no scripts, event handlers, external links or DOCTYPE, and a `viewBox`;
   - the first image is the one shown in lists. Show new drawings to the owner before importing them.
9. **Validate** with `make validate-content`, and fix every error. It needs no database.
10. **Stop and show me:**
    - the changed files
    - the cited provisions that are still unverified ("TODO: verify")
    - the missing translations

    Wait for approval.
11. **Import** (asks): `make import-content`. A second run must say "nothing changed".
12. **Build and check:** run `make build`. Then confirm:
    - `build/client/{en,fr,nl}/<chapter>/<lesson>/index.html` exist and contain the lesson title;
    - fallback pages show the notice and their canonical URL points to the English page;
    - fallback pages are not in `sitemap.xml`.
