# CONTEXT.md

What this app is and how it is built. This is the source of truth for scope, architecture and data model. Coding rules and what needs approval: [SPEC_BOUNDARIES.md](SPEC_BOUNDARIES.md).

Last updated: 2026-11-25.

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
- **Languages.** The site is in en, fr and nl, with the language in the URL.
  - The switcher in the top-right corner changes language through client-side navigation and keeps the same page.
  - A missing translation falls back to English with a notice.
- **SEO.** Every lesson and quiz page is pre-rendered at build time in all three languages, with:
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

### Stack

Versions were checked on npm and PyPI on 2026-11-25. Everything is pinned at scaffold time.

| Area | Package | Version |
|---|---|---|
| Backend | Python | 3.14.x (TODO: verify patch) |
| | FastAPI (`fastapi[standard]`, includes uvicorn) | 0.165.0 |
| | Pydantic v2 / pydantic-settings | 2.14.4 / TODO: pin at scaffold |
| | SQLAlchemy 2 / Alembic | 2.1.9 / 1.20.1 |
| | psycopg (v3) | TODO: pin at scaffold |
| | PyYAML, python-frontmatter | TODO: pin at scaffold |
| | pytest / httpx (test client) | 9.2.0 / TODO: pin at scaffold |
| | ruff / mypy | 0.17.6 / 2.4.1 |
| | uv | 0.13.10 |
| Database | PostgreSQL (docker-compose) | TODO: verify major and image tag |
| Frontend | Node.js | TODO: verify LTS |
| | pnpm | 12.23.0 |
| | React / React DOM | 19.3.1 |
| | React Router + @react-router/dev (framework mode) | 8.5.3 |
| | Vite | 8.3.8 |
| | TypeScript | 6.0.x (TODO: verify patch). Not 7.0.2: typescript-eslint 8.74.0 needs TypeScript below 6.1 (open question 1) |
| | react-i18next / i18next | 18.0.3 / 27.2.7 |
| | react-markdown | TODO: pin at scaffold |
| | openapi-typescript + openapi-fetch | TODO: pin at scaffold |
| | Tailwind CSS v4 (CSS-first config, no `tailwind.config` file) | 4.3.5 |
| | shadcn CLI (Radix primitives) | 4.23.0 |
| | Vitest + Testing Library + jsdom | 5.1.1 / TODO / TODO |
| | ESLint / typescript-eslint / Prettier | 10.15.0 / 8.74.0 / 3.10.1 |
| Infra | monorepo, docker-compose, Makefile, GitHub Actions | — |

### Parts

- **Content (`content/`).** These files are where content is written and edited. `make import-content` validates them with Pydantic, then upserts them into Postgres (inserts or updates rows by slug or key) in one transaction. Re-running changes nothing, and ids stay stable.
- **Database (PostgreSQL).** The single source of truth for the site. It changes only through Alembic migrations.
- **Backend (FastAPI).** A read-only JSON API under `/api/v1`. It owns the business rules: English fallback, and which law URL and note to show for each language. Its OpenAPI schema generates the frontend's types and client (openapi-typescript + openapi-fetch).
- **Frontend (React Router, framework mode).**
  - Built with `ssr: false` and pre-rendering, so production is static files only, with no Node server.
  - Route loaders call the API at build time. The results are saved as HTML plus `.data` files.
  - After load, the page hydrates (React attaches to the HTML that is already there). Later navigation, including language switching, fetches the `.data` files without a full reload.
  - UI strings come from react-i18next, with all three languages bundled. Lesson Markdown is rendered by react-markdown, and links between lessons become client-side links.

### Pages and URLs

The URL scheme is permanent once published.

| URL | Page | Pre-rendered | In sitemap |
|---|---|---|---|
| `/` | Redirects to the browser language (fallback `en`) | yes (small page, client-side redirect) | no |
| `/{lang}` | Home with the chapter list | yes | yes |
| `/{lang}/{chapter}` | Chapter overview | yes | yes |
| `/{lang}/{chapter}/{lesson}` | Lesson | yes | yes, unless it is an English fallback |
| `/{lang}/{chapter}/quiz` | Chapter quiz | yes | yes, unless it is an English fallback |
| `/sitemap.xml` | Sitemap (resource route) | yes | — |

`lang` is one of `en`, `fr`, `nl`. Slugs are the same in every language. `quiz` is reserved and cannot be a lesson slug.

### SEO rules

- Every page has `<html lang>`, a `<title>`, a meta description, a canonical URL and hreflang alternates (`en`, `fr`, `nl`, `x-default` → `en`).
- All URLs are absolute and built from `SITE_URL`.
- **English-fallback page** (for example `/fr/...` showing English text):
  - it shows a notice;
  - its canonical URL points to the English page;
  - it is left out of the sitemap.
- **Static host:** `/` cannot redirect on the server. It redirects in the browser, with plain links to the three languages as a fallback when JavaScript is off.

### Data flow

```
content/ ──make import-content──► PostgreSQL ──► FastAPI /api/v1 (read-only)
                                                     │ build time only
                                                     ▼
                      React Router build: loaders call the generated client
                                                     ▼
                      build/client/: HTML + .data + JS/CSS + sitemap.xml
                                                     ▼
                      static file host (production: no API, no DB)
```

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

### API (current contract, read-only `GET`)

| Endpoint | Returns |
|---|---|
| `/api/v1/chapters?lang=` | Sidebar tree: chapters → lessons (titles, regions, available languages) |
| `/api/v1/chapters/{chapter}?lang=` | Chapter overview |
| `/api/v1/chapters/{chapter}/lessons/{lesson}?lang=` | Lesson: body, regions, law references, `contentLang`, `availableLangs` |
| `/api/v1/chapters/{chapter}/quiz?lang=` | Questions with options, correct option, explanation, related lesson, law reference, `isSeriousFault`, regions |
| `/api/v1/pages` | Every page with its languages and `updatedAt`, for the pre-render list and the sitemap |
| `/api/v1/health` | ok |

### Module layout

```
backend/
  app/
    main.py          app factory, mounts routers
    core/            settings (pydantic-settings)
    db/              engine, session, declarative base
    models/          SQLAlchemy models               (protected)
    schemas/         Pydantic request/response models
    repositories/    queries; only layer that uses SQLAlchemy sessions
    services/        business rules (fallback, law links)
    api/             routers under /api/v1          (protected: public contract)
    importer/        parse, validate, upsert, CLI
  alembic/versions/  migrations (never edit existing ones)
  tests/
frontend/
  app/
    root.tsx, routes.ts
    routes/          thin route modules (loaders, meta)
    features/        navigation, lesson, quiz (pure state machine), i18n, seo
    components/ui/   shadcn components
    api/             generated client, never edited by hand
    locales/         en.json, fr.json, nl.json
  react-router.config.ts   ssr: false + prerender list from /api/v1/pages
content/
  chapters.yaml
  law-references.yaml
  signs/             SVG files + signs.yaml (source, author, license, license URL)
  <chapter>/
    lessons/<lesson>/  lesson.yaml (slug, order, region, law_refs) + en.md, fr.md, nl.md
    questions.yaml
```

The folder layout under `content/` and the frontmatter field names are proposed and get fixed at scaffold time.

Later features get their own modules beside these: exam mode (`exams`), accounts (`users`), admin.

## 3. Database schema

**Enums:**
- `language`: `en`, `fr`, `nl`
- `region`: `brussels`, `flanders`, `wallonia`

**Region convention (D5):**
- `regions` is a `region[]` column, `NOT NULL DEFAULT '{}'`.
- An empty list means **applies everywhere** and shows no badge.
- A non-empty list holds only the regions the rule is specific to, stored sorted and without duplicates.
- Listing all three regions is not allowed: use the empty list. The importer enforces this.

Every table has `created_at` and `updated_at`.

| Table | Key columns | Constraints |
|---|---|---|
| `chapter` | `id`, `slug`, `position` | `slug` unique, lowercase kebab-case; `position` unique |
| `chapter_translation` | `chapter_id`, `lang`, `title`, `description` | PK (`chapter_id`, `lang`); FK → `chapter` on delete cascade |
| `lesson` | `id`, `chapter_id`, `slug`, `position`, `regions` | unique (`chapter_id`, `slug`); unique (`chapter_id`, `position`); `slug <> 'quiz'` |
| `lesson_translation` | `lesson_id`, `lang`, `title`, `meta_description`, `body_md` | PK (`lesson_id`, `lang`); FK cascade |
| `law_reference` | `id`, `key`, `act`, `article`, `url_fr`, `url_nl`, `verified` | `key` unique; `url_fr` and `url_nl` not null; `verified` defaults to false (article stays "TODO: verify" until confirmed) |
| `lesson_law_reference` | `lesson_id`, `law_reference_id`, `position` | PK (`lesson_id`, `law_reference_id`) |
| `question` | `id`, `key`, `chapter_id`, `lesson_id`, `law_reference_id`, `position`, `regions`, `is_serious_fault` | `key` unique and stable; unique (`chapter_id`, `position`); `lesson_id` and `law_reference_id` not null (open question 2); `is_serious_fault` defaults to false |
| `question_translation` | `question_id`, `lang`, `prompt`, `explanation` | PK (`question_id`, `lang`) |
| `option` | `id`, `question_id`, `key`, `position`, `is_correct` | unique (`question_id`, `key`); unique (`question_id`, `position`); partial unique index allowing at most one correct option per question |
| `option_translation` | `option_id`, `lang`, `text` | PK (`option_id`, `lang`) |

**Rules the importer enforces** (the database can't):
- every lesson, question and option has an `en` translation;
- every question has exactly one correct option and a law reference;
- a question's lesson belongs to the same chapter as the question;
- the region convention above;
- every road sign has a source and a license.

**Future-proofing.** Stable slugs and keys keep ids across re-imports. That means future `exam_attempt`, `user` and progress tables can safely point at `question.id`.

## 4. Open questions

1. **TypeScript:** pin 6.0.x instead of 7.0.2 because typescript-eslint 8.74.0 needs TypeScript below 6.1? (Re-check at scaffold time.)
2. **Question law references:** one required `question.law_reference_id` (current draft), or a `question_law_reference` join table so a question can cite several articles?
3. **JSON field case:** camelCase on the wire through Pydantic aliases (proposed), so the generated TypeScript types are camelCase?
4. **Road signs in the data model:**
   - how lessons and questions reference a sign (Markdown in lessons? a `question.sign_key`?);
   - whether sign metadata needs its own table, given that the database is the single source of truth.
5. **hreflang on fallback pages:** proposed to list only languages that have a real translation, which follows from D4. Please confirm.
6. **`/` redirect:** use a remembered language (`localStorage`) before the browser language?
7. **Generated API client:** commit it with a CI drift check (proposed), or generate it in CI only?
8. **Analytics:** none for now. Revisit later (a privacy-friendly tool without cookies?).
9. **Exact versions** still to pin: Python 3.14 patch, Node LTS, PostgreSQL image, TypeScript 6.0.x patch, and the approved packages marked TODO above.
10. **Site domain:** needed when hosting is chosen; `SITE_URL` stays a placeholder until then.
11. **README.md** overlaps with §1. Shorten it to an intro plus a link to this file?
