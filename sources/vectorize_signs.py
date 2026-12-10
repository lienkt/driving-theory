"""Vectorize the sign PNGs in sources/sign_images into SVGs (Task 2 in sources/doc.md).

Pipeline for each image:
  1. inspect     size, transparency, palette of flat colours
  2. preprocess  enlarge small images, snap every pixel to the palette
                 (anti-aliased edge pixels go to one of the two colours they
                 blend), remove isolated speckles
  3. vectorize   Potrace, one binary bitmap per colour layer, stacked so the
                 layers have no seams and no colour fringes
  4. optimize    exact source colours, 0.1 px coordinates, viewBox in source
                 pixels, no width/height, no metadata
  5. validate    render the SVG back, compare per colour with the source,
                 check for embedded rasters, silhouette and symmetry
  6. output      SVG, preview PNG, side-by-side comparison PNG, JSON report

Batch mode reads sources/match_name_sign.json, writes the SVGs to
content/signs/code-2024/{group}/, review images to REVIEW_DIR, and records
every sign in sources/matching_and_correct_result.json as it goes.

Needs Pillow, NumPy, SciPy, potracer (pure-Python Potrace port) and
resvg-py. They are not project dependencies; run it with, for example:

  uv run --no-project --with pillow --with numpy --with scipy --with potracer \
      --with resvg-py python sources/vectorize_signs.py batch REVIEW_DIR
  ... python sources/vectorize_signs.py one REVIEW_DIR IMAGE.png [...]

Run from the repository root.
"""

from __future__ import annotations

import io
import json
import math
import re
import sys
from dataclasses import dataclass, field
from datetime import date
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import potrace
import resvg_py
from PIL import Image, ImageDraw
from scipy import ndimage

ALPHA_CUTOFF = 128          # alpha below this counts as transparent
SOLID_ALPHA = 250           # alpha from here counts as fully opaque (some sources use 253)
MIN_COLOR_SHARE = 0.003     # a colour must cover >= 0.3 % of opaque pixels
MERGE_DISTANCE = 60.0       # RGB distance under which dominant colours merge
UNEXPLAINED_ERR = 45.0**2   # squared RGB error above which no palette blend explains a pixel
SPECKLE_FRACTION = 2e-5     # components smaller than this share of the image are noise
MIN_WORK_SIZE = 1000        # smaller images are enlarged to about this size before tracing
TRANSPARENT = -1

MATCH_FILE = Path("sources/match_name_sign.json")
RESULT_FILE = Path("sources/matching_and_correct_result.json")
SVG_ROOT = Path("content/signs/code-2024")
IMG = "sources/sign_images/"
MISMATCH_DIR = Path("sources/mismatch_svgs")

# Source choices for entries marked ambiguous_source_match, made by looking at
# every candidate image. verdict "match": the chosen image shows what the
# file name says. verdict "mismatch": no candidate shows it, so the sign is
# skipped (the note says what differs). The owner removed these images from the
# catalogue on 2026-12-10; earlier tracings are kept in MISMATCH_DIR.
AMBIGUOUS_CHOICES: dict[str, tuple[str, str, str]] = {
    "A3-10.svg": ("A3.png", "match", "Source shows 10 %."),
    "A5-10.svg": ("A5.png", "match", "Source shows 10 %."),
    "C21-5t.svg": ("C21.png", "match", "C21.png shows 5t; C21_2.png shows 5,5t."),
    "C21-5-5t.svg": ("C21_2.png", "match", "C21_2.png shows 5,5t; C21.png shows 5t."),
    "C22-2t.svg": ("C22.png", "match", "C22.png shows 2t; C22_2.png shows 2,5t."),
    "C22-2-5t.svg": ("C22_2.png", "match", "C22_2.png shows 2,5t; C22.png shows 2t."),
    "C24-10t.svg": ("C24_2.png", "match", "C24_2.png shows 10t; C24.png has no weight."),
    "C26-10m.svg": ("C26.png", "match", "Source shows 10m."),
    "C27-2m.svg": ("C27.png", "match", "C27.png shows 2m; C27_2.png shows 2,5m."),
    "C27-2-5m.svg": ("C27_2.png", "match", "C27_2.png shows 2,5m; C27.png shows 2m."),
    "C29-2m.svg": ("C29.png", "match", "C29.png shows 2m; C29_2.png shows 2,5m."),
    "C29-2-5m.svg": ("C29_2.png", "match", "C29_2.png shows 2,5m; C29.png shows 2m."),
    "C43-50.svg": ("C43.png", "match", "Source shows 50."),
    "C45-50.svg": ("C45.png", "match", "Source shows 50."),
    "C47-ZOLL.svg": ("C47.png", "match", "Source shows ZOLL."),
    "C47-TOL.svg": ("C47.png", "mismatch", "Source shows ZOLL, not TOL."),
    "C47-PEAGE.svg": ("C47.png", "mismatch", "Source shows ZOLL, not PÉAGE."),
    "D3.svg": ("D3a.png", "ambiguous",
               "Three variants exist: D3a (left + straight), D3b (straight + right), "
               "D3c (left + right). D3a used; D3b and D3c not converted."),
    "F13-arrows.svg": ("F13.png", "match", "F13.png: arrows without lane lines."),
    "F13-lanes.svg": ("F13_2.png", "match", "F13_2.png: arrows with dashed lane lines."),
    "F17-lanes.svg": ("F17_2.png", "match", "F17_2.png: with lane lines; F17.png has none."),
    "F36-pedestrian.svg": ("F36.png", "match", "F36.png shows a pedestrian."),
    "F36-cyclist.svg": ("F36_2.png", "match", "F36_2.png shows a bicycle."),
    "F42-nl.svg": ("F42.png", "mismatch", "Source text is German (Umleitung), not Dutch."),
    "F42-fr.svg": ("F42.png", "mismatch", "Source text is German (Umleitung), not French."),
    "F100-nl.svg": ("F100.png", "mismatch", "Source text is German (Belgien), not Dutch."),
    "F100-nl-fr.svg": ("F100.png", "mismatch", "Source text is German (Belgien) only, not Dutch + French."),
    "F100-de-fr.svg": ("F100.png", "mismatch", "Source text is German (Belgien) only; French missing."),
    "F100-fr.svg": ("F100.png", "mismatch", "Source text is German (Belgien), not French."),
    "M15-left.svg": ("M15.png", "match", "M15.png: arrow to the left."),
    "M15-right.svg": ("M15_2.png", "match", "M15_2.png: arrow to the right."),
    "M15-outward.svg": ("M15_3.png", "match", "M15_3.png: two arrows down-left and down-right."),
    "M15-three-way.svg": ("M15_4.png", "match", "M15_4.png: three arrows."),
    "M21-nl.svg": ("M21.png", "mismatch", "Source text is French (Bande de stationnement comprise), not Dutch."),
    "M53-bike-down-up.svg": ("M53Beispiele_.png", "mismatch",
                             "Source shows the down/up arrows only, no bicycle symbol."),
    "M53-bike-moped-down-up.svg": ("M53Beispiele_.png", "mismatch",
                                   "Source shows the down/up arrows only, no bicycle or moped symbol."),
    "M53-bike-left-right.svg": ("M53Beispiele_.png", "mismatch",
                                "Source shows down/up arrows, not left/right, and no bicycle symbol."),
    "M53-bike-moped-left-right.svg": ("M53Beispiele_.png", "mismatch",
                                      "Source shows down/up arrows, not left/right, and no bicycle or moped symbol."),
    "M57-left.svg": ("M57.png", "mismatch", "Source arrow points down-right, not left."),
    "P.19.svg": ("P.19a.png", "ambiguous",
                 "Two variants exist: P.19a (rider), P.19b (horse-drawn cart). P.19a used."),
    "P.35.svg": ("P.35Beispiele_.png", "mismatch",
                 "Sources are only examples (wheelchair symbol, car-sharing symbol, "
                 "'Carte de riverain' text); none is the P.35 sign itself. Wheelchair example used."),
}


@dataclass
class Inspection:
    width: int
    height: int
    has_alpha: bool
    transparent_share: float
    background: str  # "transparent" | "solid"
    kind: str        # "monochrome" | "multicolor"
    palette: list[tuple[int, int, int]]
    unique_colors: int
    work_scale: int


def hexcolor(c: tuple[int, int, int]) -> str:
    return "#{:02x}{:02x}{:02x}".format(*c)


# ------------------------------------------------------------- preprocess
def label_image(rgba: np.ndarray, palette: list[tuple[int, int, int]]
                ) -> tuple[np.ndarray, np.ndarray]:
    """Map every pixel to a palette index (or TRANSPARENT) and return the fit error.

    Anti-aliased edge pixels are blends of two palette colours. Plain
    nearest-colour matching can send them to a third colour (a grey
    black/white edge pixel is closer to red than to black or white), so each
    pixel is matched to the blend segment between two palette colours that
    explains it best, then to the closer end of that segment.
    """
    rgb = rgba[..., :3].astype(np.float32)
    pal = np.array(palette, dtype=np.float32)
    dist = ((rgb[:, :, None, :] - pal[None, None, :, :]) ** 2).sum(-1)
    best_err = dist.min(-1)
    labels = dist.argmin(-1).astype(np.int16)
    for i in range(len(pal)):
        for j in range(i + 1, len(pal)):
            seg = pal[j] - pal[i]
            t = np.clip(((rgb - pal[i]) @ seg) / float(seg @ seg), 0.0, 1.0)
            err = ((rgb - (pal[i] + t[..., None] * seg)) ** 2).sum(-1)
            better = err < best_err - 1.0
            best_err = np.where(better, err, best_err)
            labels = np.where(better, np.where(t < 0.5, i, j), labels).astype(np.int16)
    transparent = rgba[..., 3] < ALPHA_CUTOFF
    labels[transparent] = TRANSPARENT
    best_err[transparent] = 0
    return labels, best_err


def build_palette(rgba: np.ndarray) -> list[tuple[int, int, int]]:
    """Dominant flat colours, plus any small detail colour no blend explains."""
    alpha = rgba[..., 3]
    opaque = alpha >= ALPHA_CUTOFF
    full = rgba[alpha >= SOLID_ALPHA][:, :3]
    if len(full) == 0:
        full = rgba[opaque][:, :3]
    cols, counts = np.unique(full.reshape(-1, 3), axis=0, return_counts=True)
    palette: list[np.ndarray] = []
    for i in np.argsort(-counts):
        if counts[i] / len(full) < MIN_COLOR_SHARE:
            break
        c = cols[i].astype(float)
        if all(np.linalg.norm(p - c) >= MERGE_DISTANCE for p in palette):
            palette.append(c)
    pal = [tuple(int(v) for v in p) for p in palette] or [(0, 0, 0)]
    min_unexplained = max(50, int(0.0005 * opaque.sum()))
    for _ in range(6):
        _, err = label_image(rgba, pal)
        bad = (err > UNEXPLAINED_ERR) & (alpha >= SOLID_ALPHA)
        if bad.sum() < min_unexplained:
            break
        px = rgba[bad][:, :3].astype(np.int32)
        bins, inv, cnt = np.unique(px // 16, axis=0, return_inverse=True, return_counts=True)
        top = px[inv.ravel() == cnt.argmax()]
        pal.append(tuple(int(v) for v in np.median(top, axis=0)))
    return pal


def inspect(rgba: np.ndarray, scale: int) -> Inspection:
    h, w = rgba.shape[:2]
    alpha = rgba[..., 3]
    transparent_share = float((alpha < ALPHA_CUTOFF).mean())
    pal = build_palette(rgba)
    ink = [p for p in pal if not all(v > 235 for v in p)]
    kind = "monochrome" if len(ink) <= 1 and len(pal) <= 2 else "multicolor"
    unique = len(np.unique(rgba.reshape(-1, 4), axis=0))
    return Inspection(w, h, bool((alpha < 255).any()), round(transparent_share, 4),
                      "transparent" if transparent_share > 0.01 else "solid",
                      kind, pal, int(unique), scale)


def despeckle(labels: np.ndarray, min_px: int) -> tuple[np.ndarray, int]:
    """Reassign connected components smaller than min_px to the dominant neighbour label."""
    out = labels.copy()
    removed = 0
    for lab in np.unique(labels):
        comps, n = ndimage.label(labels == lab)
        if n == 0:
            continue
        sizes = ndimage.sum(np.ones_like(comps), comps, index=np.arange(1, n + 1))
        small = np.nonzero(sizes < min_px)[0] + 1
        if not len(small):
            continue
        slices = ndimage.find_objects(comps)
        for idx in small:
            sl = tuple(slice(max(s.start - 1, 0), s.stop + 1) for s in slices[idx - 1])
            mask = comps[sl] == idx
            ring = ndimage.binary_dilation(mask) & ~mask
            neigh = out[sl][ring]
            neigh = neigh[neigh != lab]
            if len(neigh) == 0:
                continue
            vals, cnt = np.unique(neigh, return_counts=True)
            out[sl][mask] = vals[cnt.argmax()]
            removed += 1
    return out, removed


# -------------------------------------------------------------- vectorize
def paint_order(labels: np.ndarray, n: int) -> list[int]:
    """Bottom-to-top order: layers with the largest bounding box are painted first."""
    def key(i: int) -> tuple[int, int]:
        ys, xs = np.nonzero(labels == i)
        if not len(xs):
            return (0, 0)
        return (-int((xs.max() - xs.min() + 1) * (ys.max() - ys.min() + 1)), -len(xs))
    return sorted(range(n), key=key)


def _curves_to_d(plist, scale: float) -> str:
    def f(v: float) -> str:
        return f"{v * scale:.1f}".rstrip("0").rstrip(".")
    d = []
    for c in plist:
        s = c.start_point
        d.append(f"M{f(s.x)} {f(s.y)}")
        for seg in c.segments:
            e = seg.end_point
            if seg.is_corner:
                d.append(f"L{f(seg.c.x)} {f(seg.c.y)}L{f(e.x)} {f(e.y)}")
            else:
                d.append(f"C{f(seg.c1.x)} {f(seg.c1.y)} {f(seg.c2.x)} {f(seg.c2.y)} {f(e.x)} {f(e.y)}")
        d.append("Z")
    return "".join(d)


def vectorize_layered(labels: np.ndarray, palette, scale: float) -> list[tuple[str, str]]:
    """Potrace each colour layer as a binary bitmap; return (colour, path data) bottom to top.

    Layer k is traced on a map where pixels of the layers above it are filled
    with the nearest colour from layers 0..k (what really surrounds them).
    Each layer then runs under the shapes above it, so no seams show between
    layers, and no wrong colour peeks out at their edges.
    """
    order = paint_order(labels, len(palette))
    layers = []
    for k, i in enumerate(order):
        lower = np.isin(labels, order[: k + 1])
        upper = np.isin(labels, order[k + 1:])
        under = labels.copy()
        if upper.any() and lower.any():
            _, (iy, ix) = ndimage.distance_transform_edt(~lower, return_indices=True)
            under[upper] = labels[iy[upper], ix[upper]]
        mask = under == i
        if not mask.any():
            continue
        # potracer treats dark (False) pixels as foreground, hence ~mask.
        bmp = potrace.Bitmap(~mask)
        try:
            plist = bmp.trace(turdsize=4, alphamax=1.0, opticurve=True, opttolerance=0.2)
        except ValueError:
            # potracer's curve-joining step can hit sqrt of a negative number on rare
            # shapes; tracing without it keeps the same curves, with more nodes.
            plist = bmp.trace(turdsize=4, alphamax=1.0, opticurve=False)
        if len(plist):
            layers.append((hexcolor(palette[i]), _curves_to_d(plist, scale)))
    return layers


def build_svg(layers: list[tuple[str, str]], w: int, h: int) -> str:
    paths = "".join(f'<path fill="{c}" d="{d}"/>' for c, d in layers)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}">{paths}</svg>\n'


# --------------------------------------------------------------- validate
def render(svg: str, w: int, h: int) -> np.ndarray:
    png = resvg_py.svg_to_bytes(svg_string=svg, width=w, height=h)
    return np.array(Image.open(io.BytesIO(bytes(png))).convert("RGBA"))


def on_white(rgba: np.ndarray) -> np.ndarray:
    a = rgba[..., 3:4].astype(np.float32) / 255
    return rgba[..., :3].astype(np.float32) * a + 255 * (1 - a)


def validate(svg: str, src_labels: np.ndarray, palette,
             src_rgba: np.ndarray) -> tuple[dict, np.ndarray, np.ndarray]:
    h, w = src_labels.shape
    rendered = render(svg, w, h)
    out_labels, _ = label_image(rendered, palette)
    m: dict = {"embedded_raster": bool(re.search(r"<image\b|data:image", svg))}
    m["pixel_agreement"] = round(float((out_labels == src_labels).mean()), 5)
    # Independent of the palette: compare real colours with the original PNG, so a
    # colour the palette missed can't pass (both composited on white).
    diff = np.abs(on_white(src_rgba) - on_white(rendered)).max(-1)
    m["mean_color_error"] = round(float(diff.mean()), 2)
    ious, shares = {}, {}
    for key, idx in [(hexcolor(c), i) for i, c in enumerate(palette)] + [("transparent", TRANSPARENT)]:
        a, b = src_labels == idx, out_labels == idx
        union = (a | b).sum()
        if union:
            ious[key] = round(float((a & b).sum() / union), 5)
            shares[key] = round(float(union / src_labels.size), 5)
    m["iou_per_color"] = ious
    m["layer_share"] = shares
    # Disagreement more than 2 px (at work size) away from any source edge.
    edges = np.zeros_like(src_labels, bool)
    edges[:, 1:] |= src_labels[:, 1:] != src_labels[:, :-1]
    edges[1:, :] |= src_labels[1:, :] != src_labels[:-1, :]
    edges[[0, -1], :] = True
    edges[:, [0, -1]] = True
    wrong = out_labels != src_labels
    interior = ~ndimage.binary_dilation(edges, iterations=2)
    m["errors_away_from_edges_px"] = int((wrong & interior).sum())
    # Off-colour pixels inside shapes, where soft (blurry) edges can't explain them.
    m["share_pixels_off_by_64"] = round(float((diff > 64)[interior].mean()), 5)
    m["mirror_asymmetry_src"] = round(float((src_labels != src_labels[:, ::-1]).mean()), 5)
    m["mirror_asymmetry_svg"] = round(float((out_labels != out_labels[:, ::-1]).mean()), 5)

    def bbox(lab: np.ndarray):
        ys, xs = np.nonzero(lab != TRANSPARENT)
        return [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None
    m["bbox_src"], m["bbox_svg"] = bbox(src_labels), bbox(out_labels)
    return m, rendered, wrong


def quality_warnings(m: dict, scale: int) -> list[str]:
    w = []
    if m["mean_color_error"] > 8 or m["share_pixels_off_by_64"] > 0.005:
        w.append(f"colours differ from the original PNG (mean error {m['mean_color_error']}, "
                 f"{m['share_pixels_off_by_64']:.1%} of pixels away from edges off by more than 64)")
    if m["embedded_raster"]:
        w.append("SVG contains an embedded raster image")
    if m["pixel_agreement"] < 0.995:
        w.append(f"pixel agreement {m['pixel_agreement']:.2%} is below 99.5 %")
    # IoU is only meaningful for layers of some size: a 1 px shift on tiny
    # rounded corners already drops it far below 0.97.
    low = {k: v for k, v in m["iou_per_color"].items()
           if v < 0.97 and m["layer_share"][k] >= 0.01}
    if low:
        w.append(f"colour layers below 0.97 IoU: {low}")
    if m["errors_away_from_edges_px"] > 25 * scale * scale:
        w.append(f"{m['errors_away_from_edges_px']} wrong pixels away from edges")
    if m["bbox_src"] and m["bbox_svg"] and max(
            abs(a - b) for a, b in zip(m["bbox_src"], m["bbox_svg"])) > 2 * scale:
        w.append("silhouette bounding box changed")
    if abs(m["mirror_asymmetry_svg"] - m["mirror_asymmetry_src"]) > 0.01:
        w.append("left/right symmetry changed by more than 1 %")
    return w


# ----------------------------------------------------------------- output
def checker(w: int, h: int, s: int = 16) -> Image.Image:
    yy, xx = np.mgrid[:h, :w]
    g = np.where(((yy // s) + (xx // s)) % 2, 235, 250).astype(np.uint8)
    return Image.fromarray(np.dstack([g, g, g, np.full_like(g, 255)]))


def comparison(src: np.ndarray, rendered: np.ndarray, wrong: np.ndarray, out: Path) -> None:
    h, w = src.shape[:2]
    pad, label_h = 20, 50
    canvas = Image.new("RGB", (3 * w + 4 * pad, h + 2 * pad + label_h), "white")
    for k, arr in enumerate([src, rendered]):
        bg = checker(w, h)
        bg.alpha_composite(Image.fromarray(arr))
        canvas.paste(bg.convert("RGB"), (pad + k * (w + pad), pad + label_h))
    base = np.array(Image.fromarray(src).convert("L").convert("RGB")) // 3 + 170
    base[wrong] = (220, 0, 160)
    canvas.paste(Image.fromarray(base.astype(np.uint8)), (pad + 2 * (w + pad), pad + label_h))
    d = ImageDraw.Draw(canvas)
    for k, t in enumerate(["Original PNG", "SVG rendered back", "Differences (magenta)"]):
        d.text((pad + k * (w + pad), pad), t, fill="black", font_size=max(14, w // 35))
    canvas.save(out)


def convert(src: Path, svg_out: Path, review_dir: Path) -> dict:
    """Run the whole pipeline for one image; return its report."""
    img = Image.open(src).convert("RGBA")
    w, h = img.size
    scale = max(1, math.ceil(MIN_WORK_SIZE / max(w, h)))
    work = img.resize((w * scale, h * scale), Image.LANCZOS) if scale > 1 else img
    rgba = np.array(work)
    ins = inspect(rgba, scale)
    labels, _ = label_image(rgba, ins.palette)
    labels, removed = despeckle(labels, max(4, int(SPECKLE_FRACTION * labels.size)))
    layers = vectorize_layered(labels, ins.palette, 1.0 / scale)
    svg = build_svg(layers, w, h)
    m, rendered, wrong = validate(svg, labels, ins.palette, rgba)
    report = {
        "source": str(src),
        "svg": str(svg_out),
        "inspection": ins.__dict__ | {"width": w, "height": h,
                                      "palette": [hexcolor(c) for c in ins.palette]},
        "metrics": {"speckles_removed": removed, "paths": len(layers),
                    "path_commands": sum(len(re.findall(r"[MLCZ]", d)) for _, d in layers),
                    "bytes": len(svg.encode())} | m,
        "warnings": quality_warnings(m, scale),
    }
    svg_out.parent.mkdir(parents=True, exist_ok=True)
    svg_out.write_text(svg)
    review_dir.mkdir(parents=True, exist_ok=True)
    stem = svg_out.stem
    Image.fromarray(rendered).save(review_dir / f"{stem}.preview.png")
    comparison(rgba, rendered, wrong, review_dir / f"{stem}.compare.png")
    (review_dir / f"{stem}.report.json").write_text(json.dumps(report, indent=2))
    return report


# ------------------------------------------------------------------ batch
def plan() -> list[dict]:
    """One job per SVG named in match_name_sign.json."""
    jobs = []
    for group, entries in json.loads(MATCH_FILE.read_text()).items():
        for name, e in entries.items():
            job = {"group": group, "svg": name, "code": e["code"], "matchStatus": e["status"],
                   "candidates": e["sourceImages"]}
            if e["status"] == "cannot_find_source" or not e["sourceImages"]:
                job["result"] = "cannot_find_source"
            elif e["status"] == "ambiguous_source_match":
                if name not in AMBIGUOUS_CHOICES:
                    job["result"] = "not_created_no_choice"
                else:
                    src, verdict, note = AMBIGUOUS_CHOICES[name]
                    job |= {"source": IMG + src, "verdict": verdict, "note": note}
                    if verdict == "mismatch":
                        # Never written to content/: the importer rejects SVGs no sign uses.
                        job["result"] = "skipped_source_mismatch"
                        kept = MISMATCH_DIR / name
                        if kept.exists():
                            job["keptSvg"] = str(kept)
            else:
                job["source"] = e["sourceImages"][0]
            jobs.append(job)
    return jobs


def run_job(args: tuple[dict, str]) -> dict:
    job, review_dir = args
    if "source" not in job or "result" in job:
        return job
    svg_out = SVG_ROOT / job["group"] / job["svg"]
    try:
        rep = convert(Path(job["source"]), svg_out, Path(review_dir) / job["group"])
    except Exception as exc:  # recorded in the result file, batch continues
        return job | {"result": "failed", "error": f"{type(exc).__name__}: {exc}"}
    m = rep["metrics"]
    job |= {"pixelAgreement": m["pixel_agreement"], "colors": rep["inspection"]["palette"],
            "bytes": m["bytes"], "qualityWarnings": rep["warnings"]}
    verdict = job.get("verdict")
    if verdict in ("ambiguous", "match"):
        job["result"] = "created_flagged_ambiguous_source"
    elif rep["warnings"]:
        job["result"] = "created_flagged_quality"
    else:
        job["result"] = "created"
    return job


RESULT_KEYS = ["created", "created_flagged_quality", "created_flagged_ambiguous_source",
               "skipped_source_mismatch", "cannot_find_source",
               "not_created_no_choice", "failed"]


def write_results(done: list[dict], total: int) -> None:
    groups: dict[str, dict[str, list]] = {}
    for j in sorted(done, key=lambda j: (j["group"], j["svg"])):
        entry = {k: v for k, v in j.items()
                 if k not in ("group", "result", "verdict") and v not in (None, [], "")}
        bucket = groups.setdefault(j["group"], {k: [] for k in RESULT_KEYS})
        bucket.setdefault(j["result"], []).append(entry)
    for g in groups.values():
        for k in [k for k, v in g.items() if not v]:
            del g[k]
    counts = {k: sum(1 for j in done if j["result"] == k)
              for k in RESULT_KEYS + sorted({j["result"] for j in done} - set(RESULT_KEYS))}
    out = {
        "task": "Task 2 in sources/doc.md: vectorize sources/sign_images into content/signs/code-2024",
        "updated": date.today().isoformat(),
        "pipeline": "sources/vectorize_signs.py (Potrace per colour layer)",
        "progress": f"{len(done)}/{total}",
        "statusMeaning": {
            "created": "SVG written; validation passed (>= 99.5 % pixel agreement, no raster).",
            "created_flagged_quality": "SVG written; validation found something to check by eye (see qualityWarnings).",
            "created_flagged_ambiguous_source": "SVG written from a source chosen among several candidates; check the note.",
            "skipped_source_mismatch": "Not written: no source image shows what the file name says (see note). Removed from the catalogue on 2026-12-10; an earlier tracing is kept at keptSvg.",
            "cannot_find_source": "No source image; nothing written.",
            "not_created_no_choice": "Ambiguous entry with no source choice recorded; nothing written.",
            "failed": "Pipeline error; nothing written (see error).",
        },
        "summary": {k: v for k, v in counts.items() if v},
        "groups": groups,
    }
    RESULT_FILE.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n")


def load_results() -> list[dict]:
    """Entries of the existing result file, flattened back into job records."""
    if not RESULT_FILE.exists() or not RESULT_FILE.read_text().strip():
        return []
    data = json.loads(RESULT_FILE.read_text())
    return [e | {"group": g, "result": k, "svg": Path(e["svg"]).name}
            for g, buckets in data.get("groups", {}).items()
            for k, entries in buckets.items() for e in entries]


def batch(review_dir: str, only: set[str] | None = None) -> None:
    jobs = plan()
    total = len(jobs)
    done: list[dict] = []
    if only:
        # Rerun only some signs: keep the other entries already in the result file.
        jobs = [j for j in jobs if j["svg"] in only or j["code"] in only]
        rerun = {(j["group"], j["svg"]) for j in jobs}
        done = [e for e in load_results() if (e["group"], e["svg"]) not in rerun]
    with Pool() as pool:
        for n, res in enumerate(pool.imap_unordered(run_job, [(j, review_dir) for j in jobs]), 1):
            done.append(res)
            write_results(done, total)
            print(f"[{n}/{len(jobs)}] {res['group']}/{res['svg']}: {res['result']}"
                  + (f" ({res.get('pixelAgreement')})" if "pixelAgreement" in res else ""),
                  flush=True)


def main() -> None:
    mode, review_dir, *rest = sys.argv[1:]
    if mode == "batch":
        batch(review_dir, set(rest) or None)
    elif mode == "one":
        for p in rest:
            src = Path(p)
            rep = convert(src, Path(review_dir) / f"{src.stem}.svg", Path(review_dir))
            print(json.dumps(rep, indent=2))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
