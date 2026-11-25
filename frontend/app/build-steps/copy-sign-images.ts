// Node only: react-router.config.ts runs this at the end of `pnpm build` (Phase 8e).
// Relative imports: the "~" alias only exists inside Vite.
import { createHash } from "node:crypto";
import { mkdir, writeFile } from "node:fs/promises";
import { dirname, join, resolve } from "node:path";

import { createApiClient } from "../lib/api";
import { SIGN_IMAGES_DIR } from "../lib/paths";

/**
 * Copy every sign image from the API (the database, D1) into the static site, at
 * build/client/sign-images/<path>, checking each file against its sha256.
 */
export async function copySignImages(apiUrl: string, clientDir: string): Promise<number> {
  const api = createApiClient(apiUrl);
  const { data, response } = await api.GET("/api/v1/sign-images");
  if (data === undefined) {
    throw new Error(
      `GET ${apiUrl}/api/v1/sign-images failed with status ${String(response.status)}`,
    );
  }
  const root = resolve(clientDir, SIGN_IMAGES_DIR);
  for (const image of data.images) {
    const target = resolve(root, image.path);
    if (!target.startsWith(root + "/")) throw new Error(`unsafe image path: ${image.path}`);
    const file = await fetch(`${apiUrl}/api/v1/sign-images/${image.path}`);
    if (!file.ok)
      throw new Error(`GET sign image ${image.path} failed with ${String(file.status)}`);
    const bytes = Buffer.from(await file.arrayBuffer());
    const sha256 = createHash("sha256").update(bytes).digest("hex");
    if (sha256 !== image.sha256) throw new Error(`sign image ${image.path}: sha256 mismatch`);
    await mkdir(dirname(target), { recursive: true });
    await writeFile(target, bytes);
  }
  return data.images.length;
}

export const clientDirectory = (buildDirectory: string) => join(buildDirectory, "client");
