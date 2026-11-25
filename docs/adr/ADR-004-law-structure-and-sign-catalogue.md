# ADR-004: The law as a structure, and a road-sign catalogue

- Status: Accepted (2026-11-25), and implemented the same day:
  - Phase 8a, migration `10ad45fe0a4d`: the schema;
  - Phase 8c: the importer and content;
  - Phase 8b, migration `f67ace53f043`: lessons and questions cite provisions, and `law_reference` is gone. The owner approved the provision mapping of the 7 existing lessons, and dropping their 8 old law references.
  - Phase 8d: road-sign pages under `/{lang}/signs/`.
- Related: CONTEXT.md decisions D7, D8 and D9 and open questions 2 and 4; ADR-002 (content as files)

## Context

The owner linked the legislation page at trafficrules.be, run by Vias institute. The same text is on wegcode.be (NL) and codedelaroute.be (FR). It turned out to be a **new federal code**, not the Royal Decree of 1 December 1975 that the project was built around.

**The new code:**
- Title: Royal Decree of 3 June 2024 "betreffende de Code van de openbare weg" / "relatif au Code de la voie publique".
- In force on **1 June 2027** (Art. 86).
- Art. 84 repeals the 1975 decree. Three regional codes (Brussels, Flanders, Wallonia) take effect with it.
- Art. 85 treats 1975 signs as equivalent until 1 January 2045.

**What the outline shows** (read on 2026-11-25):
- 11 chapters, sections, Art. 1–87, then §, points (1°) and letters (a)); 2 annexes. Art. 2 holds 60 definitions in three groups.
- **Traffic signals** are in chapter 8:
  - lights, Art. 57–62, with no codes;
  - signs, Art. 63–72;
  - road markings, Art. 73–77, with no codes.
- **Sign categories:**
  - A danger · B priority · C prohibition · D mandatory · E stopping and parking · F information;
  - R special rules, in begin/end pairs, for example R25/R27 for a built-up area;
  - Z zonal validity, for example Z1-C43 and Z3-C43;
  - M supplementary panels, coded with an Annex 1 symbol, for example M33-P.2.
  - Annex 1 lists panel symbols P.1–P.38, Annex 2 lists 25 information-sign symbols S.x, and chapter 9 has vehicle signs V1–V5.
- **Relations the text states:**
  - end signs, such as C45 ending C43;
  - signs with a variable value (speed, mass, gradient, distance);
  - panels placed under particular signs or categories;
  - articles citing other articles and sign codes.
- **Sizes:** about 330 coded signs and symbols.

**The current model can't hold this.** `law_reference` is a flat pointer (`act`, `article`, two URLs) to the 1975 decree, and signs have no table (open question 4).

**About the Vias site:**
- It says "All rights reserved", with no licence.
- It gives no NUMAC, no Official Gazette reference and no Justel link.
- Its sign images have no stated source or licence.
- Its "EN" page shows German text.
- At least one of its links is wrong: Art. 3 cites Art. 61 of the Field Code, but the link points to Art. 61 of this code.
- Its DE and NL texts disagree on a date in Art. 85 §2: 1 January 2027 against 1 June 2030.

## Decision

### Legal basis and sources (D8, D9)

- **Basis (D8):** content follows the Royal Decree of 3 June 2024. The 1975 decree is kept only as a reference for the transition, for example for sign equivalences until 2045.
- **Structure (D9):** the outline comes from trafficrules.be, wegcode.be and codedelaroute.be: chapters, sections, articles, their numbers and headings, and the sign codes.
- **Wording (D9):** the text comes from the **Moniteur belge / Belgisch Staatsblad**, which is also used to complete and correct the outline.
- **Verification:** a provision is `verified` only after it has been checked against the Moniteur belge.
- **What is never copied from Vias:** its text, its explanations, its images and its links. Sign images stay our own SVGs or Wikimedia Commons files (D7).
- **What is stored:** the whole outline with its headings, plus the official wording of the provisions that lessons and questions cite, added as they are needed.
- **Official text exists in FR and NL only.** English headings and explanations are our own.

### Data model

Two structures, joined by link tables:
- the law as published: act → provisions;
- our teaching: chapters → lessons → questions, unchanged.

Signs form one catalogue that both point to. Relations, validity dates and regions are data, never code.

**The law:**

| Table | Holds | Key rules |
|---|---|---|
| `legal_act` + `legal_act_translation` | one act: the 2024 code, the 1975 decree, later the regional codes | `key` unique (`code-2024`); `region` NULL = federal; `numac` 10 digits, unique; `in_force_from/until`; `replaced_by_id`; `verified`. Per language: title, `official_url` (Moniteur/Justel), `structure_url` (where the outline came from) |
| `legal_provision` | one node of an act's outline: chapter, section, article, group, paragraph, point, letter or annex | `parent_id`, kept in the same act by a composite foreign key; `kind`; `number` as printed ("10", "2", "a"); citation `key` unique per act (`art-10.p-1.pt-3`); `position` = document order, unique per act; `in_force_from/until`; `verified` |
| `legal_provision_text` | heading and official wording of one node, per language | `body` only in FR/NL and only with a `source_url`; heading or body required |
| `provision_reference` | a provision citing another provision or another act | exactly one target |
| `term` + `term_translation` | defined terms, such as Art. 2 | `key` unique; points to the defining provision |

**The sign catalogue:**

| Table | Holds | Key rules |
|---|---|---|
| `sign_category` + translation | A, B, C, D, E, F, R, Z, M, P, S, V, plus `traffic-light` and `road-marking` | `code`, `kind` and `position` all unique |
| `sign` + `sign_translation` | **one row per code, composed codes included** (Z1-C43, M33-P.2). Lights and markings get our own codes with `is_official_code = false` | unique (`act_id`, `code`) and (`act_id`, `slug`): the same code may mean different things in two acts; `family` (A1 for A1a–A1d); `shape`; `value_kind`; `regions` (D5); `valid_from/until`; `verified`. Per language: name, plus our own explanation |
| `sign_asset` | one image per variant (C43 "50", C43 "70") | `source` (`own` or `wikimedia_commons`; external needs `source_url`); `license`; `author`; `sha256` |
| `sign_relation` | typed edges | `ends` (C45 → C43); `composed_of` (Z1-C43 → Z1 and C43); `equivalent_to` (1975 → 2024, with `valid_until`); `similar_to` (easily confused, written by us; used for quiz distractors) |
| `panel_use` | which panel may go under which sign **or** category, and with what effect | exactly one target; `effect`: distance, time period, vehicle category, exception, scope, priority route, label, repetition |
| `sign_provision` | which provision defines or cites a sign | `role`: `defines`, `cited`, `transitional` |

**Links from our content:**

| Table or column | Replaces or adds |
|---|---|
| `lesson_provision`, `question.provision_id` | replaced `lesson_law_reference` and `question.law_reference_id` in Phase 8b. Still one provision per question (open question 2) |
| `lesson_sign` (role `teaches` / `mentions`, ordered), `lesson_term` | new |
| `question_sign` (ordered; optional `asset_id`, kept to the same sign by a composite foreign key) | new |
| `option.sign_asset_id` | new: an answer that is an image |

**Delete rules follow §3.** Translations, assets and relations cascade. Anything a lesson or question still uses is `RESTRICT`.

**Queries.** The site is pre-rendered (ADR-003), so the database is only queried at build time. The model favours integrity and plain joins over speed. Every link table is also indexed on its second column for reverse lookups, such as "which sign ends C43?".

### Content files (extends ADR-002)

```
content/law/code-2024/act.yaml          # identity, dates, NUMAC, official and outline URLs
content/law/code-2024/structure.yaml    # the outline: kind, number, key, headings {fr, nl, en}
content/law/code-2024/art-10.fr.md      # official wording from the Moniteur belge (only when cited)
content/signs/categories.yaml
content/signs/code-2024/C/C43.yaml      # code, family, shape, value kind, names, meaning, provisions, relations, panels
content/signs/code-2024/C/C43-70.svg    # images; source and licence recorded in the YAML
content/terms.yaml
```

**Updated 2026-11-25, when the importer was built (Phase 8c).**

The format is now:
- `content/law/<act>/act.yaml`: the act's identity.
- `content/law/<act>/structure.yaml`: the nested outline (`kind`, `number`, `heading`, `verified`, `children`).
- `content/signs/categories.yaml`: the sign categories.
- `content/signs/<act>/<category code>.yaml`: **one list per category**, instead of one file per sign. Each entry holds:
  - `code`, `family`, `shape`, `value_kind`, `regions`, `valid_from` and `valid_until`, `verified`;
  - `name`, `meaning`;
  - `defined_in`, `cited_in`, `transitional_in`;
  - `ends`, `composed_of`, `similar_to`, `panel_for`.

The importer derives what isn't written by hand:
- provision keys, such as `art-10.p-1.pt-3`;
- positions: document order for provisions; category order, then list order, for signs;
- sign slugs, such as `m33-p-2`;
- `is_official_code`, which is true for one-letter categories.

**Validation rules:**
- A verified sign needs names in all three languages and a `defined_in`.
- Images (`sign_asset`) and official wording files come with the first image or the first cited provision.
- Images (Phase 8e) are listed per sign as `images: [{variant, value, file, source, license, …}]`; the files sit in `content/signs/<act>/<CAT>/`. The importer refuses SVGs with scripts, event handlers, external links or a DOCTYPE, and image files no sign uses.

Lessons list their `provisions`, `signs` and `terms` in `_chapter.yaml`. Questions list `provision`, `signs` (optionally a specific asset), and `sign_asset` per option.

The importer also checks:
- a composed code's parts exist;
- `ends` and `composed_of` stay within one act;
- a `panel_use` panel is in category M;
- every sign has an FR, NL and EN name;
- every image has a source and a licence;
- nothing is ever deleted (ADR-002).

### Phases

Each phase is approved separately.
- **8a.** Add the new tables: law, signs, links. Purely additive; existing code is untouched.
- **8b.** Switch the importer and the API to `legal_provision`, and make `question.provision_id` required. Done on 2026-11-25:
  - The dev database held 8 law references (7 of them unused 1975 references) and 7 lesson links, imported from content added outside this phase. The owner approved remapping the 7 lessons to provisions of the 2024 code and dropping the old rows. There was no data migration.
  - `content/law-references.yaml` is gone. Lessons cite `provisions: [code-2024:art-10]` and questions cite `provision:`.
  - The API's `LawLink` now carries the provision's `heading`. The client was regenerated.
- **8c.** Importer for `content/law/` and `content/signs/`. Import the 2024 outline and the sign codes, checked against the Moniteur belge.
- **8d.** Sign catalogue pages. These are new URLs, so they need approval of the URL scheme. Done on 2026-11-25:
  - The owner chose `/{lang}/signs/{category}/{sign}` (category in the URL, a page per category) and pages for all signs at once, even those with only a code so far.
  - Three endpoints: `getSignCatalogue`, `getSignCategory`, `getSign`. `/pages` gains the kinds `signs`, `sign_category` and `sign`.
  - Not in 8d: sign images (done in 8e), lessons that teach a sign (`lesson_sign` has no content format yet), and 1975 equivalents (the 1975 decree isn't imported).
- **8e.** Sign images and names. Done on 2026-11-25:
  - The owner chose our own SVG drawings (CC0), stored in the database (`sign_asset.data`, migration `aeecc40bd79c`, D1) and copied into `build/client/sign-images/` by React Router's `buildEnd` hook; in dev, Vite proxies `/sign-images` to the API. Two endpoints: `listSignImages`, `getSignImage`.
  - Justel shows no sign pictures ("Image non reprise pour des raisons techniques"), so the 63 drawings of categories A–E are drafts from the text and must be checked against the Moniteur belge. Signs new in 2024 whose design we don't know, and codes whose arrow direction or pairing the text leaves unclear (A7a–c, C32a/b, D1a–g, D3, D8, D9–D16), have no drawing yet.
  - 106 of the 108 A–E signs have FR and NL names as printed in Justel, or our short wording of a long official sentence (marked in the YAML), and our EN names. A8 (unreadable code in Justel, possibly A10 "pont mobile") and D13 (pairing unclear) have none.

## Alternatives considered

- **Keep `law_reference` as a flat pointer.** It can't express paragraphs and points, definitions, cross-references, or which article defines a sign. Rejected.
- **Signs only as Markdown inside lessons.** Nothing could ask "which lessons teach C43" or "which panels go under C3", and quizzes couldn't pick distractors. Rejected.
- **Store every provision's full wording now.** It's a large manual check against the Moniteur belge, for text no lesson uses yet. Deferred: the outline now, the wording when cited.
- **Import the text from the Vias site.** It reserves all rights, gives no source, and contains at least one wrong link and one date that differs between languages. Rejected for the text; used for the outline only, then verified (D9).
- **Signs identified by code alone.** Codes can change meaning between the 1975 and 2024 texts; Art. 85 treats F17 and F18 separately. Rejected in favour of (act, code) plus `equivalent_to`.

## Consequences

- **Content now depends on the new code.** The Speed chapter blocker changes: it needs the Moniteur belge text of the 2024 code. Its Art. 10 is "adapted speed" and its Art. 11 is "priority". Numeric speed limits may sit in the regional codes, which is unverified (open question 12).
- **Lights and markings in the catalogue use our own codes,** marked `is_official_code = false`. Those codes must stay stable once published.
- **Composed codes** (Z1-C43, M33-P.2) are stored only when the act lists them or our content uses them. They are not generated for every possible combination.
- **The 1975 decree's outline and signs** are only needed for `equivalent_to` links during the transition.
