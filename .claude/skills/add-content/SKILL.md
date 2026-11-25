---
name: add-content
description: Use when adding or changing lessons, quiz questions, law references or road signs in content/.
---

# Add or change content

**Content rule:**
- Write only from the official law text.
- Never copy or paraphrase text, questions, images or road signs from other driving-theory websites or apps.

1. **Find the chapter.** Chapter slugs and order are in `content/chapters.yaml`. The layout below is from CONTEXT.md §2, is proposed, and gets fixed at scaffold time:
   ```
   content/<chapter>/lessons/<lesson>/lesson.yaml    slug, order, region, law_refs
   content/<chapter>/lessons/<lesson>/en.md|fr.md|nl.md
                                                     frontmatter: title, meta_description; body in Markdown
   content/<chapter>/questions.yaml                  questions for the chapter quiz
   content/law-references.yaml                       key, act, article, url_fr, url_nl, verified
   content/signs/ + signs.yaml                       road-sign SVGs with source and license
   ```
2. **Fill the required fields:** `slug`, `order`, `region`, `law_refs`, and `meta_description` for each language.
   - Slugs are kebab-case and never change once published.
   - `quiz` is a reserved slug.
3. **Region** is a list.
   - `[]` means the rule applies everywhere.
   - Otherwise list only the specific regions, such as `[brussels]` or `[flanders, wallonia]`.
   - Never list all three regions.
4. **Write all three languages** (en, fr, nl).
   - If a translation isn't ready, mark it "not yet translated" (the exact marker gets fixed at scaffold time).
   - Until it exists, the site shows English with a notice.
5. **Law references:**
   - Add new ones to `content/law-references.yaml` with `article: "TODO: verify"` and `verified: false`.
   - Fill in `url_fr` and `url_nl`.
   - Never set `verified: true` yourself.
6. **Questions:**
   - Give each one a stable `key`, and never reuse an old key.
   - Each question has one related lesson, one law reference, `region`, exactly one correct option, and an explanation in every language.
   - Set `is_serious_fault: true` only when the law classes the error as serious, and mark it "TODO: verify" for the owner.
7. **Road signs:** use our own SVG or a Wikimedia Commons file. Record the source URL, author, license and license URL in `content/signs/signs.yaml`.
8. **Validate** with `make validate-content` (proposed target), and fix every error.
9. **Stop and show me:**
   - the changed files
   - the law references still marked "TODO: verify"
   - the missing translations

   Wait for approval.
10. **Import** (asks): `make import-content`.
11. **Build and check:** run `make build`. Then confirm:
    - `build/client/{en,fr,nl}/<chapter>/<lesson>/index.html` exist and contain the lesson title;
    - fallback pages show the notice and their canonical URL points to the English page;
    - fallback pages are not in `sitemap.xml`.
