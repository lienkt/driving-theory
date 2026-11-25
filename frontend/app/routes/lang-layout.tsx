import { Outlet, useRouteLoaderData } from "react-router";

import { AppShell } from "~/features/navigation/AppShell";
import { createApiClient } from "~/lib/api";
import { requireLanguage, unwrap } from "~/lib/loaders";

import type { Route } from "./+types/lang-layout";

export const LAYOUT_ROUTE_ID = "routes/lang-layout";

// Runs at build time while pre-rendering (ADR-003): the sidebar for one language.
export async function loader({ params }: Route.LoaderArgs) {
  const lang = requireLanguage(params.lang);
  const body = unwrap(
    await createApiClient().GET("/api/v1/chapters", { params: { query: { lang } } }),
    "GET /api/v1/chapters",
  );
  return { lang, chapters: body.chapters };
}

/** The layout's data, for pages that need the chapter list (home). */
export function useLayoutData() {
  const layoutData = useRouteLoaderData<typeof loader>(LAYOUT_ROUTE_ID);
  if (layoutData === undefined) throw new Error("useLayoutData outside /{lang}/");
  return layoutData;
}

export default function LangLayout({ loaderData }: Route.ComponentProps) {
  return (
    <AppShell lang={loaderData.lang} chapters={loaderData.chapters}>
      <Outlet />
    </AppShell>
  );
}
