"""Write the OpenAPI schema to a file without starting a server (used by `make gen-api`).

Usage (from backend/): uv run python -m scripts.export_openapi <output.json>
"""

import json
import sys
from pathlib import Path

from app.main import create_app


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: export_openapi.py <output.json>", file=sys.stderr)
        return 2
    target = Path(argv[1])
    target.parent.mkdir(parents=True, exist_ok=True)
    schema = create_app().openapi()
    target.write_text(json.dumps(schema, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
