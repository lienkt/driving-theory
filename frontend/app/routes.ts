import { index, route, type RouteConfig } from "@react-router/dev/routes";

// URL scheme (ADR-001, permanent once published): every page lives under /{lang}/.
// URLs are built in app/lib/paths.ts. "quiz" is a reserved lesson slug.
export default [
  index("routes/root-redirect.tsx"),
  route("sitemap.xml", "routes/sitemap.ts"),
  route("robots.txt", "routes/robots.ts"),
  route(":lang", "routes/lang-layout.tsx", [
    index("routes/lang-home.tsx"),
    route(":chapter", "routes/chapter.tsx"),
    // Phase 5 adds ":chapter/:lesson" and Phase 6 ":chapter/quiz". With ssr:false a
    // route with a loader must have at least one pre-rendered page, so they arrive
    // together with real lessons and questions.
  ]),
] satisfies RouteConfig;
