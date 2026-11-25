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
    route("signs/:category", "routes/sign-category.tsx"),
    route("signs/:category/:sign", "routes/sign.tsx"),
    route(":chapter", "routes/chapter.tsx"),
    route(":chapter/:lesson", "routes/lesson.tsx"),
  ]),
] satisfies RouteConfig;
