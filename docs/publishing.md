# Publishing the site on Cloudflare Pages

This guide takes the site from your laptop to a public address on Cloudflare Pages.

The site is a set of static files. `make build` writes them to `frontend/build/client/`:
about 3,300 files and 124 MB, with 356 pages in each of en, fr, nl and vi. No file is larger
than 25 MiB, which is Cloudflare's per-file limit.

## Before you publish: two checks

1. **Sign image licence.** The sign SVGs are traced from trafficrules.be pictures, but the
   sign files still say `source: own, license: CC0`. Find out the real licence, or replace
   those images, before the site goes public.
2. **Content.** Law references are still marked "TODO: verify", and the English and Vietnamese
   texts are unofficial translations. Each lesson says so; decide whether that is enough.

Already handled in the code:

- **Chat tutor.** The tutor needs the FastAPI service running live, and Cloudflare Pages only
  serves files. A production build therefore leaves the tutor out unless `VITE_API_URL` is
  set (see "Later: the tutor"). In `make dev` it still shows.
- **Trailing slashes.** Pages serves `vi/signs/v/v3/index.html` at `/vi/signs/v/v3/` and
  redirects `/vi/signs/v/v3` there. Canonical links, hreflang links and `sitemap.xml`
  therefore end in `/`, so search engines never meet a redirect.

## Step 1: Choose the address

The free address is `https://<project-name>.pages.dev`. The project is called `vroomie`, so
the address is `https://vroomie.pages.dev`. If a name is already taken, Cloudflare adds a few
letters (for example `vroomie-abc.pages.dev`), and the address no longer matches the build:
check the address Wrangler prints and use exactly that as `SITE_URL`. You can add your own domain later
(Step 7); a domain such as `drivingtheory.be` costs about €10 a year at a registrar.

Choose before the first public build: search engines index the address, so changing it later
loses ranking.

## Step 2: Create a Cloudflare account and log in from the terminal

1. Create a free account at <https://dash.cloudflare.com>.
2. Log in with Wrangler, Cloudflare's command-line tool. `pnpm dlx` runs it without adding it
   to the project:

   ```sh
   pnpm dlx wrangler login
   ```

   A browser window opens; allow access.

## Step 3: Create the Pages project (once)

```sh
pnpm dlx wrangler pages project create vroomie --production-branch main
```

`--production-branch main` is only a label: every upload below passes `--branch main`, so it
always goes to the live site, whatever your git branch is called.

## Step 4: Build with the real address

Start Docker Desktop, then:

```sh
SITE_URL=https://vroomie.pages.dev make build
```

`SITE_URL` goes into every canonical link, every hreflang link and `sitemap.xml`. Check that
it took:

```sh
grep -o '<loc>[^<]*</loc>' frontend/build/client/sitemap.xml | head -3
```

The addresses must start with your address, not `http://localhost:5173`.

If the build stops with "The operation was aborted due to timeout", run it again: one page
took too long to render. Never upload the output of a build that did not finish.

## Step 5: Upload

```sh
pnpm dlx wrangler pages deploy frontend/build/client --project-name vroomie --branch main
```

Wrangler uploads only the files that changed and prints the address when it is done.

Uploading the folder by drag and drop in the Cloudflare dashboard does not work for this site:
drag and drop takes at most 1,000 files, and the site has about 3,300. Wrangler takes up to
20,000 on the free plan.

### Automatic uploads (optional)

GitHub Actions can build and upload on every push. This needs:

- a new deploy job in `.github/workflows/`, which needs the owner's approval;
- two repository secrets: a Cloudflare API token with the "Cloudflare Pages: Edit" permission,
  and your Cloudflare account ID.

Ask Claude to propose the job.

## Step 6: Check the live site

- `/` sends you to a language, and every language works, including `/vi/`.
- A lesson, a sign group and a sign popup open, and the sign images load.
- `/sitemap.xml` and `/robots.txt` open.
- In a page's source, `<link rel="canonical">` uses your address.

## Step 7 (optional): Your own domain

1. Dashboard → Workers & Pages → `vroomie` → Custom domains → Set up a domain.
2. Follow the DNS steps shown. If the domain is not on Cloudflare, you add a CNAME record at
   your registrar.
3. Build again with `SITE_URL=https://<your-domain> make build` and upload again (Step 5).

## Step 8: Tell search engines

Add the site to Google Search Console and Bing Webmaster Tools, then submit
`https://<your-address>/sitemap.xml` in each.

## Updating the site

1. Edit `content/`.
2. Run `make import-content`.
3. Run `SITE_URL=https://<your-address> make build`.
4. Upload (Step 5).

Always build with `SITE_URL` set. A build without it puts `localhost` links on the live site.

## Later: the tutor

To turn the chat on:

1. Host the FastAPI API and PostgreSQL somewhere that runs containers.
2. Set `VITE_API_URL` to the API's public address when you build. This also turns the chat
   back on in the built site.
3. Allow the site's address in the backend CORS settings.

This has running costs: the server and the AI model.

## References

- Cloudflare Pages Direct Upload: <https://developers.cloudflare.com/pages/get-started/direct-upload/>
- Cloudflare Pages limits: <https://developers.cloudflare.com/pages/platform/limits/>
- How Pages serves files and trailing slashes: <https://developers.cloudflare.com/pages/configuration/serving-pages/>
