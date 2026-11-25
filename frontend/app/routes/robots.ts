import { buildRobots } from "~/lib/sitemap";
import { SITE_URL } from "~/lib/site-url";

// Resource route, pre-rendered to build/client/robots.txt (T7.2).
export function loader() {
  return new Response(buildRobots(SITE_URL), {
    headers: { "Content-Type": "text/plain; charset=utf-8" },
  });
}
