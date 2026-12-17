import { index, route, type RouteConfig } from "@react-router/dev/routes";

// URL scheme (ADR-001, permanent once published): every page lives under /{lang}/.
// URLs are built in app/lib/paths.ts. "quiz" is a reserved lesson slug.
export default [
  index("routes/root-redirect.tsx"),
  route("sitemap.xml", "routes/sitemap.ts"),
  route("robots.txt", "routes/robots.ts"),
  route(":lang", "routes/lang-layout.tsx", [
    index("routes/lang-home.tsx"),
    // Road signs (Phase 8d). "signs" is never a chapter slug (content/signs/ is the catalogue).
    route("signs", "routes/signs.tsx"),
    // The sign quiz: picture → name, built from the catalogue. Ranks above :category.
    route("signs/quiz", "routes/sign-quiz.tsx"),
    // A sign opens as a popup over its category page: same URL, nested route.
    route("signs/:category", "routes/sign-category.tsx", [route(":sign", "routes/sign.tsx")]),
    // The full official text of the 1975 code. Ranks above :chapter.
    route("official-text", "routes/official-text.tsx"),
    route(":chapter", "routes/chapter.tsx"),
    // The quiz page (routes/quiz.tsx) comes back with the first questions: with ssr:false,
    // a route with a loader needs at least one pre-rendered page.
    // route(":chapter/quiz", "routes/quiz.tsx"),
    route(":chapter/:lesson", "routes/lesson.tsx"),
  ]),
] satisfies RouteConfig;
