"""Read-only road-sign endpoints under /api/v1 (ADR-004, Phase 8d)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.api.content import INVALID, NOT_FOUND, Lang
from app.db.session import get_session
from app.repositories.signs import SignRepository
from app.schemas.error import ErrorResponse
from app.schemas.signs import SignCatalogue, SignCategoryDetail, SignDetail, SignImageList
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


@router.get("/sign-images", operation_id="listSignImages")
def list_sign_images(service: Service) -> SignImageList:
    """Every sign image file, for the build to copy into the static site."""
    return service.list_images()


@router.get(
    "/sign-images/{path:path}",
    operation_id="getSignImage",
    response_class=Response,
    responses={
        200: {"content": {"image/svg+xml": {}, "image/png": {}}, "description": "The file"},
        404: {"model": ErrorResponse, "description": "Not found"},
    },
)
def get_sign_image(path: str, service: Service) -> Response:
    """One image file, such as code-2024/C/C43-50.svg."""
    data, media_type = service.get_image(path)
    return Response(content=data, media_type=media_type)
