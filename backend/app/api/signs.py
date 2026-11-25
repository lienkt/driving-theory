"""Read-only road-sign endpoints under /api/v1 (ADR-004, Phase 8d)."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.content import INVALID, NOT_FOUND, Lang
from app.db.session import get_session
from app.repositories.signs import SignRepository
from app.schemas.signs import SignCatalogue, SignCategoryDetail, SignDetail
from app.services.signs import SignService

router = APIRouter(tags=["signs"])


def get_sign_service(session: Annotated[Session, Depends(get_session)]) -> SignService:
    return SignService(SignRepository(session))


Service = Annotated[SignService, Depends(get_sign_service)]


@router.get("/signs", operation_id="getSignCatalogue", responses=INVALID)
def get_sign_catalogue(lang: Lang, service: Service) -> SignCatalogue:
    """Sign catalogue: the categories that have signs, in order."""
    return service.get_catalogue(lang)


@router.get("/signs/{category}", operation_id="getSignCategory", responses=NOT_FOUND)
def get_sign_category(category: str, lang: Lang, service: Service) -> SignCategoryDetail:
    """One category ("c", "traffic-light"): its signs and the panels allowed under all of them."""
    return service.get_category(category, lang)


@router.get("/signs/{category}/{sign}", operation_id="getSign", responses=NOT_FOUND)
def get_sign(category: str, sign: str, lang: Lang, service: Service) -> SignDetail:
    """One sign: name, meaning, law links, related signs and panel rules."""
    return service.get_sign(category, sign, lang)
