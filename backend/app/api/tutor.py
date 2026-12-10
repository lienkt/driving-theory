"""Live, read-only tutoring endpoint. Azure credentials stay on the server."""

import logging
import time
from collections import defaultdict, deque
from threading import Lock
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import get_session
from app.repositories.tutor import TutorRepository
from app.schemas.error import ErrorResponse
from app.schemas.tutor import TutorAnswer, TutorQuestion
from app.services.tutor import TutorService
from app.services.tutor_models import get_foundry_tutor_model

router = APIRouter(prefix="/tutor", tags=["tutor"])
logger = logging.getLogger(__name__)
_WINDOW_SECONDS = 60.0
_MAX_REQUESTS_PER_WINDOW = 15
_request_times: dict[str, deque[float]] = defaultdict(deque)
_rate_lock = Lock()


def get_tutor_service(
    session: Annotated[Session, Depends(get_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> TutorService:
    model = None
    if settings.foundry_project_endpoint and settings.foundry_agent_name:
        model = get_foundry_tutor_model(
            settings.foundry_project_endpoint,
            settings.foundry_agent_name,
            settings.azure_openai_endpoint,
            settings.azure_openai_embedding_deployment,
            settings.tutor_embedding_dimensions,
        )
    return TutorService(TutorRepository(session), settings, model)


@router.post(
    "/ask",
    operation_id="askTutor",
    response_model=TutorAnswer,
    responses={
        429: {"model": ErrorResponse, "description": "Request limit exceeded"},
        503: {
            "model": ErrorResponse,
            "description": "Azure model is not configured or unavailable",
        },
    },
)
def ask_tutor(
    payload: TutorQuestion,
    request: Request,
    service: Annotated[TutorService, Depends(get_tutor_service)],
) -> TutorAnswer:
    client_key = request.client.host if request.client else "unknown"
    now = time.monotonic()
    with _rate_lock:
        requests = _request_times[client_key]
        while requests and now - requests[0] > _WINDOW_SECONDS:
            requests.popleft()
        if len(requests) >= _MAX_REQUESTS_PER_WINDOW:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Try again later"
            )
        requests.append(now)
        if len(_request_times) > 2_000:
            expired = [
                key
                for key, values in _request_times.items()
                if not values or now - values[-1] > _WINDOW_SECONDS
            ]
            for key in expired:
                _request_times.pop(key, None)

    try:
        return service.ask(payload)
    except (ValueError, RuntimeError, OSError) as error:
        # Do not log the prompt, response, credential, or provider error body.
        logger.warning("Tutor request unavailable (exception_type=%s)", type(error).__name__)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Tutor service is not configured or is temporarily unavailable",
        ) from error
