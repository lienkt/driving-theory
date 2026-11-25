"""Checks for sign images (D7, Phase 8e). The site serves them as static files, so an SVG
must be a plain drawing: no scripts, no event handlers, nothing loaded from elsewhere."""

import re
import xml.etree.ElementTree as ElementTree

SVG_NS = "http://www.w3.org/2000/svg"
XLINK_HREF = "{http://www.w3.org/1999/xlink}href"
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
MAX_BYTES = 200_000

MEDIA_TYPES = {".svg": "image/svg+xml", ".png": "image/png"}

# Elements that run code, embed other documents or load files.
_FORBIDDEN_ELEMENTS = frozenset(
    {"script", "foreignObject", "iframe", "object", "embed", "image", "feImage", "a", "style"}
)
_EXTERNAL_URL = re.compile(r"url\(\s*['\"]?\s*(?!#)", re.IGNORECASE)


def image_problem(name: str, data: bytes) -> str | None:
    """Why the image can't be used, or None if it is fine."""
    if len(data) > MAX_BYTES:
        return f"is larger than {MAX_BYTES // 1000} kB"
    if name.endswith(".png"):
        return None if data.startswith(PNG_MAGIC) else "is not a PNG file"
    return _svg_problem(data)


def _svg_problem(data: bytes) -> str | None:
    if b"<!DOCTYPE" in data or b"<!ENTITY" in data:
        return "must not declare a DOCTYPE or entities"
    try:
        root = ElementTree.fromstring(data)
    except ElementTree.ParseError as error:
        return f"is not valid SVG ({error})"
    if root.tag != f"{{{SVG_NS}}}svg":
        return 'must start with <svg xmlns="http://www.w3.org/2000/svg">'
    if "viewBox" not in root.attrib:
        return "needs a viewBox, so that it scales"
    for element in root.iter():
        tag = element.tag.rpartition("}")[2]
        if tag in _FORBIDDEN_ELEMENTS:
            return f"must not contain <{tag}>"
        for attribute, value in element.attrib.items():
            name = attribute.rpartition("}")[2]
            if name.lower().startswith("on"):
                return f"must not have event handlers ({name} on <{tag}>)"
            if (attribute in ("href", XLINK_HREF)) and not value.startswith("#"):
                return f"must only link inside the file (<{tag}> links to {value!r})"
            if _EXTERNAL_URL.search(value):
                return f"must only use url(#...) references (<{tag}> {name})"
    return None
