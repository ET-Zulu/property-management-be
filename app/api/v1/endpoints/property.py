from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db

from app.schema.property import (
    PropertyCreate,
    PropertyResponse,
)

from app.services.property_service import PropertyService

router = APIRouter(prefix="/properties", tags=["Properties"])


@router.post("/", response_model=PropertyResponse)
def create_property(
    property_data: PropertyCreate,
    db: Session = Depends(get_db),
):
    owner_id = "11111111-1111-1111-1111-111111111111"

    return PropertyService.create_property(db, owner_id, property_data)
