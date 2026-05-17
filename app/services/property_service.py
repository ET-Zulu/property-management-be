from sqlalchemy.orm import Session

from app.repositories.property_repository import PropertyRepository
from app.schema.property import PropertyCreate


class PropertyService:
    @staticmethod
    def create_property(db: Session, owner_id, property_data: PropertyCreate):
        return PropertyRepository.create(db, owner_id, property_data)
