import { type RouteConfig, route } from "@react-router/dev/routes";

// URL scheme (ADR-001): every page lives under /{lang}/. Phase 0 has one placeholder page.
export default [route(":lang", "routes/lang-home.tsx")] satisfies RouteConfig;
