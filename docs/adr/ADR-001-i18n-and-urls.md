# ADR-001: Languages and URL scheme

- Status: Accepted (2026-11-25)
- Related: CONTEXT.md decisions D3 and D4, ADR-003

## Context

The site is in English, French and Dutch. Most visitors land on one lesson from a Google search, so every language version of a page needs its own indexable URL. Visitors must be able to switch language instantly without losing their place. Once URLs are published they must never change, because search rankings depend on them.

## Decision

**URLs**
- Every page lives under a language prefix:
  - `/{lang}`: home with the chapter list
  - `/{lang}/{chapter}`: chapter overview
  - `/{lang}/{chapter}/{lesson}`: lesson
  - `/{lang}/{chapter}/quiz`: chapter quiz
  - `/{lang}/signs`, `/{lang}/signs/{category}` and `/{lang}/signs/{category}/{sign}`: the road-sign catalogue, one category (`c`), one sign (`c43`). Added in Phase 8d (ADR-004), approved 2026-11-25. `signs` can't be a chapter slug.
- `lang` is exactly `en`, `fr` or `nl`.
- Chapter and lesson slugs are language-independent and stable. They are the same in every language.
- `quiz` is reserved and can't be a lesson slug.
- Switching language only swaps the `/{lang}/` prefix.

**The `/` page**
- It is pre-rendered as a small static page.
- In the browser, it redirects to the first supported language in `navigator.languages`, or `en` if none matches.
- Plain links to the three languages remain for visitors without JavaScript and for crawlers.
- It is not in the sitemap.

**UI strings**
- They come from react-i18next with `app/i18n/locales/{en,fr,nl}.json`, bundled into the app, so switching language never waits for a download.
- Each language has its own i18next instance, created synchronously. That keeps pre-rendering three languages in one build process safe, and switching is just a different instance.
- Keys are type-checked against `en.json`, and a test fails when the three files don't have identical keys.
- No UI text is hardcoded.

**Content language**
- The API returns content in the requested language.
- When a translation is missing, it returns the English text and says so (`contentLang`). The page then shows a "not yet translated" notice.
- `<html lang>` follows the URL, which is the UI language. A content block served in English as a fallback carries `lang="en"` itself.

**Language switcher**
- It is a `<Link>` to the same path with the other prefix.
- React Router fetches that page's pre-rendered `.data` file and swaps the content without a full reload.
- `prefetch="intent"` starts the download on hover or touch.

**SEO**
- Each page has a canonical URL and hreflang alternates for `en`, `fr`, `nl` and `x-default` (→ `en`). All are absolute URLs built from `SITE_URL`.
- A page whose content falls back to English:
  - has its canonical URL pointing to the English page;
  - is left out of the sitemap (D4);
  - is proposed to be left out of the other pages' hreflang lists too (CONTEXT.md open question 5).

**Official law text** exists only in French and Dutch. English pages link to the French text with an "Official text available in FR/NL" note.

## Alternatives considered

- **Translated slugs** (`/fr/vitesse/...`). Slightly better for French and Dutch search, but every page would need a slug map per language, and the switcher would depend on it. Rejected for simplicity. Because URLs are permanent, this can't be changed later without redirects.
- **Language in a cookie or `Accept-Language` only.** Not indexable per language, and impossible on a static host. Rejected.
- **Subdomains** (`fr.example.be`). Needs hosting decisions we don't have yet, and adds nothing over a path prefix. Rejected.
- **Loading translation files on demand.** Smaller bundles, but switching would wait for a download. Rejected while the UI string files are small.

## Consequences

- Adding a fourth language means a new enum value, a migration, a new locale file and a rebuild.
- Lesson slugs must be unique within their chapter and never renamed after publishing.
- All three locale files must be updated together, and the key-parity test enforces this.
