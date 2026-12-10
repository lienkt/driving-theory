"""Index current app learning content for the RAG tutor (Azure embedding calls are billed).

Run from backend/ after applying migrations and importing content:
    uv run python -m scripts.index_tutor
"""

import sys

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_engine
from app.repositories.tutor import TutorRepository
from app.services.tutor_index import index_content
from app.services.tutor_models import FoundryTutorModelClient


def main() -> int:
    settings = get_settings()
    if not settings.azure_openai_endpoint or not settings.azure_openai_embedding_deployment:
        print(
            "AZURE_OPENAI_ENDPOINT and AZURE_OPENAI_EMBEDDING_DEPLOYMENT are required",
            file=sys.stderr,
        )
        return 2
    try:
        client = FoundryTutorModelClient(settings)
        with Session(get_engine()) as session, session.begin():
            indexed, embedded, removed = index_content(
                TutorRepository(session), client, settings.tutor_embedding_dimensions
            )
    except Exception as error:
        # Deliberately avoid printing provider exception payloads or environment values.
        print(
            f"Tutor indexing failed ({type(error).__name__}); no secrets were logged.",
            file=sys.stderr,
        )
        return 1
    print(
        f"Tutor index: {indexed} chunks, {embedded} new embeddings, {removed} stale chunks removed."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
