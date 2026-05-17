from sqlalchemy.orm import Session

from app.models.property import Property
from app.schema.property import PropertyCreate


class PropertyRepository:
    @staticmethod
    def create(db: Session, owner_id, property_data: PropertyCreate):
        new_property = Property(owner_id=owner_id, **property_data.model_dump())

        db.add(new_property)
        db.commit()
        db.refresh(new_property)

        return new_property
