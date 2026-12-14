# CONTEXT.md

What this app is and how it is built. This is the source of truth for scope, architecture and data model. Coding rules and what needs approval: [SPEC_BOUNDARIES.md](SPEC_BOUNDARIES.md). Decisions with their reasons: [docs/adr/](docs/adr/).

Last updated: 2026-11-27 (D8: lessons follow the 1975 decree, organised by its Titles; the sidebar follows the lesson being read).

## 1. Problem statement

### Problem

Free study material for the Belgian category B theory exam is mostly in French or Dutch only, and English material is scattered and usually paid. Few free sites combine theory with practice questions, few link to the official law text, and many ignore region-specific rules (for example the 30 km/h default in Brussels).

### Users

- Mainly self-learners in Belgium, especially expats and English speakers in Brussels.
- Also French- and Dutch-speaking learners.
- They study on a phone or a laptop, and most arrive from a Google search about one specific rule.

### Scope (v1)

- **Sidebar.** A left sidebar lists the chapters in this fixed order: Public roads; Road users; Speed; Crossing, passing and overtaking; Priority – right of way; Positioning and parking; Miscellanea.
  - Each chapter is collapsible and lists its lessons.
  - On mobile the sidebar is a drawer, opened with ☰.
- **Lesson page** (right-hand panel):
  - a Markdown explanation;
  - links to the relevant law articles;
  - a region badge (Brussels / Flanders / Wallonia) on region-specific rules;
  - road signs, as our own SVGs or Wikimedia Commons files with their license and source recorded.
- **Chapter quiz.** The last sidebar item of each chapter is "Questions", a quiz on that chapter only.
  - One question at a time, with immediate feedback and an explanation.
  - Links to the related lesson and to the law text.
  - A score at the end.
  - Serious-fault questions show a badge (badge only for now).
- **Languages.** The site is in en, fr, nl and vi (Vietnamese, added 2026-12-11, D10), with the language in the URL.
  - The switcher in the top-right corner changes language through client-side navigation and keeps the same page.
  - A missing translation falls back to English with a notice.
- **SEO.** Every lesson and quiz page is pre-rendered at build time in every site language, with:
  - `<html lang>`, a title, a meta description and a canonical URL;
  - hreflang alternates (en / fr / nl / x-default);
  - `sitemap.xml`.
- **Law links.** The official law text exists only in FR and NL. English pages link to the FR text with a note.
- **Content.** Content is written by us from the official law text.
  - It is stored as Markdown and YAML in `content/` and imported into Postgres by an idempotent script, so running it twice changes nothing the second time.
  - Every question references its law article.
  - Article numbers stay "TODO: verify" until the owner confirms them.
- **Access.** All content is public and read-only. There are no user accounts, quiz answers are not stored on the server, and there are no analytics.

### Out of scope (for now)

- Exam simulation (50 questions, 15 s each, pass at 41/50, serious fault −5)
- Accounts and saved progress
- Admin panel or CMS
- Payments
- Native apps
- Risk perception test
- Practical exam
- Licence categories other than B
- Images of traffic situations
- Analytics
- Production deployment and hosting

The future exam mode, accounts and admin must not be blocked by today's design.

## 2. System architecture

### Decisions

| # | Decision | Date |
|---|---|---|
| D1 | Pre-rendering gets its data **through the FastAPI API** at build time. The database is the single source of truth for the site. CI starts Postgres and the API before the frontend build. | 2026-11-25 |
| D2 | Extra dependencies approved, listed under Stack below. Each is pinned to the latest stable version at scaffold time, and the pinned list is shown to the owner before installing. | 2026-11-25 |
| D3 | Extra pages: `/` redirects to the browser language (fallback `en`). `/{lang}` is a home page with the chapters. `/{lang}/{chapter}` is a chapter overview. | 2026-11-25 |
| D4 | English-fallback pages have their canonical URL pointing to the English page and are left out of the sitemap. | 2026-11-25 |
| D5 | `region` is a **list**. An empty list means "applies everywhere" (see §3). | 2026-11-25 |
| D6 | `SITE_URL=http://localhost:5173` is the placeholder in `.env.example` until hosting is chosen. | 2026-11-25 |
| D7 | Road signs are our own SVGs or Wikimedia Commons files, with license and source recorded, and are never copied from other driving sites. Traffic-situation images are out of scope for v1. No analytics for now. | 2026-11-25 |
| D8 | **Legal basis (changed 2026-11-27).** The lessons follow the Royal Decree of 1 December 1975, which is in force until 31 May 2027, and the site is organised by its Titles: chapters `title-1`, `title-2`, `title-3`, `titles-4-5`, with lessons in article order. The new federal code (Royal Decree of 3 June 2024, in force from 1 June 2027) comes later. The earlier topic chapters and the 2024 Speed chapter are kept in `drafts/code-2024/` for that update. The road-sign catalogue still uses the 2024 codes (ADR-004). | 2026-11-27 (first set 2026-11-25) |
| D9 | **Law sources.** The outline (chapters, articles, headings, sign codes) is taken from trafficrules.be, wegcode.be and codedelaroute.be (Vias institute). The wording comes from the Moniteur belge, which also completes and corrects the outline. A provision is `verified` only after that check. Text, explanations, images and links are never copied from the Vias site. See ADR-004. | 2026-11-25 |
| D10 | **Vietnamese (vi).** A fourth site language at `/vi/`, shown as VI after EN FR NL. Like English it is a study translation, made from the official French text, never an official one; Vietnamese pages link to the French official text. Untranslated content falls back to English with the notice (D4). The tutor answers in Vietnamese and searches English documents until Vietnamese ones are indexed. Migration `563759ea3fe2` adds `vi` to the `language` enum. | 2026-12-11 |

### Stack

Installed and pinned on 2026-11-25. Lockfiles: `backend/uv.lock`, `frontend/pnpm-lock.yaml`.

| Area | Package | Version |
|---|---|---|
| Backend | Python (`backend/.python-version`) | 3.14.10 |
| | FastAPI `[standard]` (includes uvicorn 0.54.0, fastapi-cli) | 0.165.0 |
| | Pydantic / pydantic-settings | 2.14.4 / 2.16.3 |
| | SQLAlchemy / Alembic | 2.1.9 / 1.20.1 |
| | psycopg `[binary]` (v3) | 3.3.9 |
| | PyYAML / python-frontmatter | 6.0.4 / 1.3.0 |
| | pytest / httpx | 9.2.0 / 0.28.1 |
| | ruff / mypy / types-PyYAML | 0.17.6 / 2.4.1 / 6.0.12.20261122 |
| | uv (CI and Docker; local 0.13.7 also works) | 0.13.10 |
| | FastAPI agent skill (`uvx library-skills@0.0.21`) | linked to the installed FastAPI, in `backend/.claude/skills/` and `backend/.agents/skills/` |
| | Azure AI Projects / Azure Identity / OpenAI | 2.11.0 / 1.27.0 / 3.60.0 (Foundry agent and embeddings SDKs, Phase 9) |
| Database | PostgreSQL (docker-compose and CI image `postgres:19.0`) | 19.0 |
| Frontend | Node.js (`.node-version`, Docker, CI) | 26.13.1 LTS |
| | pnpm (`packageManager`) | 12.23.0 |
| | React / React DOM | 19.3.1 |
| | react-router / @react-router/dev | 8.5.3 |
| | Vite | 8.3.8 |
| | TypeScript | 6.0.3 (not 7.x: typescript-eslint 8.74.0 needs TypeScript below 6.1) |
| | i18next / react-i18next | 27.2.7 / 18.0.3 |
| | openapi-typescript / openapi-fetch | 7.13.0 / 0.17.0 |
| | Tailwind CSS + @tailwindcss/vite (CSS-first, no `tailwind.config`) | 4.3.5 |
| | Vitest / @testing-library/react / jest-dom / jsdom | 5.1.1 / 16.3.3 / 8.0.0 / 31.0.1 |
| | ESLint / @eslint/js / typescript-eslint / eslint-plugin-react-hooks / globals | 10.15.0 / 10.0.1 / 8.74.0 / 7.1.1 / 17.14.0 |
| | Prettier | 3.10.1 |
| | @types/react / @types/react-dom / @types/node | 19.3.1 / 19.3.0 / 26.6.7 |
| | @testing-library/user-event | 14.6.13 (installed in Phase 4) |
| Later phases | react-markdown 10.1.0 (Phase 5) | approved, not installed yet |
| Not used yet | shadcn CLI 4.23.0 | approved, but `shadcn init` would add packages that aren't approved (clsx, tailwind-merge, class-variance-authority, lucide-react, Radix UI). Phase 4 uses native `<details>` and `<dialog>` instead. |
| Infra | docker-compose, Makefile, GitHub Actions (actions pinned to commit SHAs) | — |

### Parts

- **Content (`content/`).** These files are where content is written and edited. `make import-content` validates them with Pydantic, then upserts them into Postgres (inserts or updates rows by slug or key) in one transaction. Re-running changes nothing, and ids stay stable. Content that disappeared from the files is refused, never deleted (ADR-002). `make validate-content` checks the files without a database.
- **Database (PostgreSQL).** The single source of truth for the site. It changes only through Alembic migrations.
- **Backend (FastAPI).** A read-only content API under `/api/v1`, plus `POST /api/v1/tutor/ask`, which reads the tutor index and calls the configured Microsoft Foundry agent without persisting conversations. It owns the business rules: English fallback, source retrieval and validation, and law links. Its OpenAPI schema generates the frontend's types and client (openapi-typescript + openapi-fetch).
- **Tutor index.** `tutor_document` stores hashed chunks from lessons, quiz explanations, stored official provision text, and authored sign explanations. Embeddings use JSONB with exact cosine ranking plus PostgreSQL full-text retrieval; see [docs/tutor-rag.md](docs/tutor-rag.md) for configuration and scaling limits.
- **Frontend (React Router, framework mode).**
  - Built with `ssr: false` and pre-rendering, so production is static files only, with no Node server.
  - Route loaders call the API at build time. The results are saved as HTML plus `.data` files.
  - After load, the page hydrates (React attaches to the HTML that is already there). Later navigation, including language switching, fetches the `.data` files without a full reload.
  - UI strings come from react-i18next, with every site language bundled. Lesson Markdown is rendered by react-markdown, and links between lessons become client-side links.

### Pages and URLs

The URL scheme is permanent once published.

| URL | Page | Pre-rendered | In sitemap |
|---|---|---|---|
| `/` | Redirects to the browser language (fallback `en`) | yes (small page, client-side redirect) | no |
| `/{lang}` | Home with the chapter list | yes | yes |
| `/{lang}/{chapter}` | Chapter overview | yes | yes |
| `/{lang}/{chapter}/{lesson}` | Lesson | yes | yes, unless it is an English fallback |
| `/{lang}/{chapter}/quiz` | Chapter quiz | yes | yes, unless it is an English fallback |
| `/{lang}/signs` | Sign catalogue: the categories that have signs (Phase 8d) | yes | yes, unless it is an English fallback |
| `/{lang}/signs/{category}` | One sign category, such as `/fr/signs/c` | yes | yes, unless it is an English fallback |
| `/{lang}/signs/{category}/{sign}` | One sign, such as `/fr/signs/c/c43` or `/nl/signs/m/m33-p-2` | yes | yes, unless it is an English fallback |
| `/sitemap.xml` | Sitemap (resource route) | yes | — |

`lang` is one of `en`, `fr`, `nl`. Slugs are the same in every language. `quiz` is reserved and cannot be a lesson slug; `signs` cannot be a chapter slug, because `content/signs/` is the sign catalogue.

**Sign URLs (approved 2026-11-25, Phase 8d):**
- A category's slug is its code in lower case (`c`, `m`, later `traffic-light`). A sign's slug comes from its code (`c43`, `m33-p-2`).
- Only the signs of the federal act in force (no region, not replaced) have pages. Every sign of that act gets a page, even before its name is written; such a page shows the code, its category and its law links.
- A sign without a name holds nothing to translate but its category name, so its page counts as translated wherever the category is.

### Visual design ("design B", owner-approved 2026-11-25)

- **Look:** taken from Belgian road signs. Sign blue `#0a4fa3` is the brand colour (links, buttons, number tiles). Sign red `#c41e3a` is kept for wrong answers. An asphalt stripe with a white dashed centre line runs under the header. Ground `#f4f5f2` with white cards.
- **Type:** Overpass for headings (an open-source take on highway-sign lettering), Inter for text. Both are self-hosted, never loaded from Google Fonts, so visitors' browsers don't contact Google. They are variable WOFF2 files with the Latin subset, in `frontend/public/fonts/`. That folder's `FONTS.md` records their source and OFL licence.
- **Where it lives:** the tokens and the `lane-stripe`/`sign-tile` utilities are in `frontend/app/app.css` (Tailwind `@theme`). Use the token classes (`bg-sign-blue`, `text-muted`, `font-display` …), not raw colours.
- **Mockup:** home, lesson, quiz and quiz-on-a-phone screens are in the owner's design canvas. Phases 5 and 6 follow it for the lesson and quiz pages.
- **Home:** the `<h1>` is `home.heading`, and the page has no sidebar on wide screens because it lists the chapters itself.

### SEO rules

- Every page has `<html lang>`, a `<title>`, a meta description, a canonical URL and hreflang alternates (`en`, `fr`, `nl`, `x-default` → `en`).
- All URLs are absolute, built from `SITE_URL`, and end in `/`: pages are pre-rendered as `{path}/index.html`, which static hosts serve at `{path}/`. Links inside the site keep the form without the slash.
- **English-fallback page** (for example `/fr/...` showing English text):
  - it shows a notice;
  - its canonical URL points to the English page;
  - it is left out of the sitemap.
- **Static host:** `/` cannot redirect on the server. It redirects in the browser, with plain links to every site language as a fallback when JavaScript is off.
- **hreflang** lists only the languages a page is really translated into, plus `x-default` → `en`. Every language version of a page carries the same set. This is open question 5, implemented as proposed.
- **`/`** has `robots: noindex, follow`: it only redirects, and it isn't in the sitemap.
- **`sitemap.xml`** lists every page in each of its real translations, with `lastmod` (`updatedAt` from the API) and hreflang alternates. **`robots.txt`** allows everything and points to the sitemap.
- **Where it lives:** `app/lib/seo.ts`, `app/lib/sitemap.ts` and `app/lib/site-url.ts`. `SITE_URL` is read at build time through `vite.config.ts`. `make check-build` verifies the output.

### Data flow

```
content/ ──make import-content──► PostgreSQL ──► FastAPI content API (build time)
                                           │           │
                                           │           └──► React Router pre-render ──► static site
                                           │
                                           └──index-tutor──► tutor_document
                                                               ▲
static site chat ──POST /api/v1/tutor/ask──► FastAPI tutor ───┤
                                                 │             └── Foundry agent + model embeddings
                                                 └── validates source links against PostgreSQL
```

The lesson and quiz pages remain pre-rendered. The tutor requires the live FastAPI service at
runtime; a static host by itself cannot answer chat requests. Configure `VITE_API_URL` and
backend CORS for the chosen hosting origins. A production build without `VITE_API_URL` leaves
the tutor out (`app/root.tsx`); `make dev` always shows it.

- **Build order** (`make build` and CI):
  1. Start Postgres.
  2. Run migrations.
  3. Import content.
  4. Start the API.
  5. Build the frontend.
- **What to rebuild:**
  - content change: import, then build;
  - UI strings: build;
  - API shape: gen-api, then build;
  - schema: new migration, migrate, import, build.

  The whole site is rebuilt each time.
- **Quiz.** Answers are checked in the browser, because the correct options and explanations ship with the page data. Quiz state lives in memory only.

### API (current contract)

Implemented in Phase 3. The exact shapes are in the OpenAPI schema (`/api/v1/docs`, `frontend/app/api/openapi.json`).

| Endpoint | operationId | Returns |
|---|---|---|
| `/api/v1/chapters?lang=` | `listChapters` | Sidebar tree: chapters (title, `questionCount`) → lessons (title, regions, `contentLang`, `availableLangs`) |
| `/api/v1/chapters/{chapter}?lang=` | `getChapter` | Chapter overview: title, optional description, lessons, `questionCount` |
| `/api/v1/chapters/{chapter}/lessons/{lesson}?lang=` | `getLesson` | Lesson: `bodyMd`, `metaDescription`, regions, chapter, law links, `contentLang`, `availableLangs` |
| `/api/v1/chapters/{chapter}/quiz?lang=` | `getQuiz` | Questions with options, `correctOptionKey`, explanation, related lesson, law link, `isSeriousFault`, regions |
| `/api/v1/signs?lang=` | `getSignCatalogue` | Sign categories that have signs: code, name, `signCount` |
| `/api/v1/signs/{category}?lang=` | `getSignCategory` | One category: name, description, its signs (code, slug, name or null), the panels allowed under all of them |
| `/api/v1/signs/{category}/{sign}?lang=` | `getSign` | One sign: name and meaning (null until written), category, images with source and licence, law links by role, related signs (ends, ended by, made of, part of, similar to), panel rules, and `lesson`: the lesson section that explains its category (chapter, lesson, title, `Art. NN — …` heading; null if none) |
| `/api/v1/sign-images` | `listSignImages` | Every sign image file (`path`, `mediaType`, `sha256`), for the build to copy |
| `/api/v1/sign-images/{path}` | `getSignImage` | One image file, such as `code-2024/C/C43-50.svg` (raw SVG or PNG) |
| `/api/v1/pages` | `listPages` | Every page (`kind`: home, chapter, lesson, quiz, signs, sign_category, sign; slugs; `availableLangs`; `updatedAt`), for the pre-render list and the sitemap |
| `/api/v1/health` | `getHealth` | ok |
| `POST /api/v1/tutor/ask` | `askTutor` | grounded answer, database-resolved citations/navigation, confidence, and context sufficiency |

**Rules:**
- `lang` is required: a missing or unknown value is a 422.
- **Fallback:** an untranslated lesson or chapter is served in English, and `contentLang` says so. A quiz is in `lang` only if every question has that translation; otherwise the whole quiz is in English.
- **Law links:** `url` is the French text on `fr` and `en` pages and the Dutch text on `nl` pages. This uses the page language, even when the lesson itself falls back to English. `urlLang` lets the frontend show its own note when the link's language differs from the page language.
- **404s:** an unknown chapter or lesson. A chapter without questions has no quiz, so `/quiz` returns 404 and `/pages` doesn't list it. A sign category without signs has no page either, and a sign asked for under another category than its own is a 404.

### Module layout

```
backend/
  app/
    main.py          app factory, mounts /api/v1, standard error handlers
    core/            settings (pydantic-settings)
    db/              engine, session, declarative base (constraint naming convention)
    models/          SQLAlchemy models               (protected)
    schemas/         Pydantic models (ApiModel: camelCase JSON)
    repositories/    queries; only layer that uses SQLAlchemy sessions
    services/        business rules (fallback, law links)
    api/             routers under /api/v1          (protected: public contract)
    importer/        content reading and validation (no database); the upsert is repositories/content_import.py
  scripts/           thin CLIs: export_openapi.py, import_content.py
  alembic/versions/  migrations (never edit existing ones)
  tests/
frontend/
  app/
    root.tsx, routes.ts, app.css
    routes/          thin route modules (loaders, meta)
    components/      shared UI (FallbackNotice)
    features/        navigation, lesson, quiz (pure state machine)
    i18n/            languages.ts, index.ts, locales/en.json, fr.json, nl.json
    lib/             api.ts (client on the generated types)
    api/             generated: openapi.json + schema.d.ts (never edited by hand)
  tests/             Vitest + Testing Library
  react-router.config.ts   ssr: false + prerender list
content/             see ADR-002
docs/adr/            architecture decisions
```

Later features get their own modules beside these: exam mode (`exams`), accounts (`users`), admin.

## 3. Database schema

Models live in `backend/app/models/`, with these migrations:
- Phase 1: `3485a01b453b` (`initial_content_schema`);
- Phase 8a: `10ad45fe0a4d` (`law_structure_and_sign_catalogue`, ADR-004).

Constraint names follow the naming convention in `app/db/base.py` (for example `uq_lesson_chapter_id_slug`). Tests: `backend/tests/db/`.

**Enums:**
- `language`: `en`, `fr`, `nl`
- `region`: `brussels`, `flanders`, `wallonia`
- Phase 8a (values in `app/models/enums.py`): `provision_kind`, `sign_kind`, `sign_shape`, `sign_value_kind`, `sign_relation_kind`, `panel_effect`, `sign_provision_role`, `lesson_sign_role`, `asset_source`

**Region convention (D5):**
- `regions` is a `region[]` column, `NOT NULL DEFAULT '{}'`.
- An empty list means **applies everywhere** and shows no badge.
- A non-empty list holds only the regions the rule is specific to, stored sorted and without duplicates.
- Listing all three regions is not allowed: use the empty list. The importer enforces this.

Every table has `created_at` and `updated_at`.

| Table | Key columns | Constraints |
|---|---|---|
| `chapter` | `id`, `slug`, `position` | `slug` unique, lowercase kebab-case; `position` unique |
| `chapter_translation` | `chapter_id`, `lang`, `title`, `description` (optional) | PK (`chapter_id`, `lang`); FK → `chapter` on delete cascade |
| `lesson` | `id`, `chapter_id`, `slug`, `position`, `regions` | unique (`chapter_id`, `slug`); unique (`chapter_id`, `position`); `slug` lowercase kebab-case and `<> 'quiz'` |
| `lesson_translation` | `lesson_id`, `lang`, `title`, `meta_description`, `body_md` | PK (`lesson_id`, `lang`); FK cascade |
| `question` | `id`, `key`, `chapter_id`, `lesson_id`, `provision_id`, `position`, `regions`, `is_serious_fault` | `key` unique and stable; unique (`chapter_id`, `position`); `lesson_id` and `provision_id` not null (one provision per question, open question 2); `is_serious_fault` defaults to false |
| `question_translation` | `question_id`, `lang`, `prompt`, `explanation` | PK (`question_id`, `lang`) |
| `option` | `id`, `question_id`, `key`, `position`, `is_correct` | unique (`question_id`, `key`); unique (`question_id`, `position`); partial unique index allowing at most one correct option per question |
| `option_translation` | `option_id`, `lang`, `text` | PK (`option_id`, `lang`) |

**Delete rules:**
- Deleting a chapter, lesson, question or option also deletes its translations and children (`ON DELETE CASCADE`).
- A lesson or provision still used by a question, or a provision still cited by a lesson, can't be deleted (`ON DELETE RESTRICT`).
- `law_reference` and `lesson_law_reference` were removed in Phase 8b (migration `f67ace53f043`). Lessons and questions now cite `legal_provision`.

**Timestamps:** `created_at` and `updated_at` default to `now()`. The ORM refreshes `updated_at` on every update it makes.

**Rules the importer enforces** (the database can't):
- every lesson, question and option has an `en` translation;
- every question has exactly one correct option and cites a provision (`code-2024:art-10`) that is in `content/law/`;
- every provision a lesson cites is in `content/law/`;
- a question's lesson belongs to the same chapter as the question;
- the region convention above;
- every road sign has a source and a license.

**Future-proofing.** Stable slugs and keys keep ids across re-imports. That means future `exam_attempt`, `user` and progress tables can safely point at `question.id`.

### Law structure and road-sign catalogue (Phase 8a, ADR-004)

**Phase 8a added these tables, purely additively.** Since then:
- Phase 8c imports the outline of the 2024 code and the sign catalogue into them, from `content/law/` and `content/signs/`;
- Phase 8b made lessons and questions cite `legal_provision`, with migration `f67ace53f043`.
- Migration `2c86bd96a481` adds `tutor_document`; rebuild it incrementally with `backend/scripts/index_tutor.py` after content imports.

| Table | Key columns | Constraints |
|---|---|---|
| `legal_act` | `id`, `key`, `region`, `signed_on`, `numac`, `published_on`, `in_force_from`/`until`, `replaced_by_id`, `verified` | `key` unique, kebab-case; `numac` 10 digits, unique; `region` NULL = federal; the period ends after it starts; an act can't replace itself; an act that replaces another can't be deleted |
| `legal_act_translation` | `act_id`, `lang`, `title`, `official_url`, `structure_url` | PK (`act_id`, `lang`) |
| `legal_provision` | `id`, `act_id`, `parent_id`, `kind`, `number`, `key`, `position`, `in_force_from`/`until`, `verified` | parent in the same act: (`act_id`, `parent_id`) → (`act_id`, `id`), cascade; unique (`act_id`, `key`) and (`act_id`, `position`), where `position` is document order; `key` is dotted kebab-case (`art-10.p-1.pt-3`); `number` not empty |
| `legal_provision_text` | `provision_id`, `lang`, `heading`, `body`, `source_url`, `retrieved_on` | a heading or a body; no `body` in `en`; a `body` needs its `source_url` (D9) |
| `provision_reference` | `id`, `from_provision_id`, `to_provision_id`, `to_act_id` | exactly one target; never to itself; unique per target |
| `term`, `term_translation` | `key`, `provision_id`; `label`, `definition_md` | `key` unique, kebab-case; the defining provision can't be deleted |
| `sign_category`, `sign_category_translation` | `code`, `kind`, `position`; `name`, `description` | `code` is a capital letter or a kebab-case key (`traffic-light`); `code`, `kind` and `position` unique |
| `sign` | `id`, `act_id`, `category_id`, `code`, `slug`, `family`, `shape`, `value_kind`, `is_official_code`, `position`, `regions`, `valid_from`/`until`, `verified` | unique per act: `code`, `slug`, `position`; code pattern allows `C43`, `F34b.1`, `Z1-C43`, `M33-P.2`; a category that still has signs can't be deleted; `regions` follows D5 |
| `sign_translation` | `sign_id`, `lang`, `name`, `meaning_md` | PK (`sign_id`, `lang`) |
| `sign_asset` | `id`, `sign_id`, `variant`, `value`, `file_path`, `media_type`, `source`, `source_url`, `author`, `license`, `license_url`, `sha256`, `data` | unique (`sign_id`, `variant`) and `file_path`; SVG or PNG; an external source needs its URL; licence not empty; `sha256` is 64 hex characters and is the hash of `data`, the file itself (added in Phase 8e, migration `aeecc40bd79c`) |
| `sign_relation` | `sign_id`, `related_sign_id`, `kind`, `valid_until` | PK (`sign_id`, `related_sign_id`, `kind`); never to itself; `valid_until` only for `equivalent_to`; index (`related_sign_id`, `kind`) for reverse lookups |
| `panel_use` | `id`, `panel_sign_id`, `main_sign_id`, `main_category_id`, `effect` | exactly one of `main_sign_id`, `main_category_id`; a panel never under itself |
| `sign_provision` | `sign_id`, `provision_id`, `role` | PK (all three) |
| `lesson_provision` | `lesson_id`, `provision_id`, `position` | unique (`lesson_id`, `position`); a cited provision can't be deleted |
| `lesson_sign`, `lesson_term` | `lesson_id`, `sign_id`, `role` (defaults to `teaches`), `position`; `lesson_id`, `term_id` | a sign or term in use can't be deleted |
| `sign_category_lesson` | `category_id`, `lesson_id`, `provision_id` | PK `category_id` (one lesson section per category); (`lesson_id`, `provision_id`) → `lesson_provision`, so the lesson must cite that article; both keys `CASCADE`. From `content/signs/lesson-links.yaml`: the lesson section that explains the category, e.g. A → 1975 Art. 66 in `title-3/road-signs-and-markings` (added in Phase 8f, migration `548fabbaf7fb`) |
| `question_sign` | `question_id`, `sign_id`, `asset_id`, `position` | the image must be one of that sign's images: (`sign_id`, `asset_id`) → `sign_asset`; a sign in use can't be deleted |
| `question.provision_id`, `option.sign_asset_id` | new columns | nothing they point to can be deleted; `question.provision_id` has been required since Phase 8b |
| `tutor_document` | source key/chunk, title/content, language/country, legal article plus verification state, navigation metadata, content hash, embedding, generated full-text vector | unique (`source_key`, `chunk_index`); language restricted to `en/fr/nl/vi` (vi added in migration `563759ea3fe2`); country is `BE`; GIN index for full-text search |

**Delete rules follow the ones above.** Translations, texts, assets and relations are deleted with their parent (`CASCADE`). Anything a lesson, question, option or term still uses is `RESTRICT`. The importer rules for these tables arrive with Phase 8c (ADR-004).

## 4. Open questions

1. ~~TypeScript version~~ Resolved 2026-11-25: 6.0.3, because typescript-eslint 8.74.0 needs TypeScript below 6.1.
2. **Question law references:** one required `question.provision_id` (current), or a `question_provision` join table so a question can cite several provisions?
3. **JSON field case:** camelCase on the wire through Pydantic aliases (`ApiModel` in `app/schemas/base.py`). Phase 3 shipped with it; not yet explicitly confirmed. Changing it means changing `ApiModel` and regenerating the client.
4. ~~Road signs in the data model~~ Resolved 2026-11-25: a sign catalogue with typed relations, linked to lessons, questions and law provisions (ADR-004).
5. **hreflang on fallback pages:** implemented in Phase 7 as proposed. Only languages with a real translation are listed, which follows from D4. Not yet explicitly confirmed.
6. **`/` redirect:** use a remembered language (`localStorage`) before the browser language?
7. ~~Generated API client~~ Resolved 2026-11-25: committed in `frontend/app/api/`; CI job `api-client` fails if `make gen-api` changes it.
8. **Analytics:** none for now. Revisit later (a privacy-friendly tool without cookies?).
9. ~~Exact versions~~ Resolved 2026-11-25: see Stack.
10. **Site domain:** needed when hosting is chosen; `SITE_URL` stays a placeholder until then.
11. **README.md** overlaps with §1. Shorten it to an intro plus a link to this file?
12. **Regional codes in v1:** the 2024 federal code takes effect together with the Brussels, Flemish and Walloon road codes. Should v1 include them? Numeric speed limits may be there, which is unverified. The model already supports it: `legal_act.region`.
