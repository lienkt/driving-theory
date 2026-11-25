import { createApiClient } from "~/lib/api";
import { unwrap } from "~/lib/loaders";
import { buildSitemap } from "~/lib/sitemap";
import { SITE_URL } from "~/lib/site-url";

// Resource route, pre-rendered to build/client/sitemap.xml (T7.1).
export async function loader() {
  const { pages } = unwrap(await createApiClient().GET("/api/v1/pages"), "GET /api/v1/pages");
  return new Response(buildSitemap(SITE_URL, pages), {
    headers: { "Content-Type": "application/xml; charset=utf-8" },
  });
}
