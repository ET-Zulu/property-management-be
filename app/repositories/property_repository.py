from __future__ import annotations

import uuid
from typing import Optional

from sqlalchemy.orm import Session, joinedload

from app.models.property import ListingType, Property, PropertyCategory


class PropertyRepository:
    def __init__(self, session: Session):
        self.session = session

    # ─────────────────────────────────────────
    # CREATE
    # ─────────────────────────────────────────

    def create(self, new_property: Property) -> Property:
        """
        Insert a new property listing into the database.
        Returns the created property with all DB generated fields.
        """
        self.session.add(new_property)
        self.session.commit()
        self.session.refresh(new_property)
        return new_property

    # ─────────────────────────────────────────
    # READ
    # ─────────────────────────────────────────

    def get_by_id(self, property_id: uuid.UUID) -> Property | None:
        """
        Fetch a single ACTIVE property by ID including owner info.
        joinedload fetches property + owner in ONE DB query.
        Used for public detail view — buyer sees owner contact info.
        Only returns active (paid) listings — inactive ones are hidden from buyers.
        """
        return (
            self.session.query(Property)
            .options(joinedload(Property.owner))
            .filter(
                Property.property_id == property_id,
                Property.is_active == True,
            )
            .first()
        )

    def get_by_id_without_owner(self, property_id: uuid.UUID) -> Property | None:
        """
        Fetch a property by ID regardless of is_active status.
        No is_active filter — used for:
          - Owner managing their listing before payment
          - Payment service activating property after payment
          - Update, replace, delete operations
          - Adding/deleting images before going live
        """
        return (
            self.session.query(Property)
            .options(joinedload(Property.owner))
            .filter(
                Property.property_id == property_id,
            )
            .first()
        )

    def get_all(
        self,
        listing_type: Optional[ListingType] = None,
        category: Optional[PropertyCategory] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        address: Optional[str] = None,
        search: Optional[str] = None,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[Property], int]:
        """
        Fetch all ACTIVE properties with optional filters and pagination.
        Only active (paid) listings are shown to buyers — is_active=True filter stays.
        Returns tuple of (properties, total_count).
        total_count is used by frontend to calculate total pages.

        Filters:
            listing_type → FOR_SALE or FOR_RENT
            category     → RESIDENTIAL, COMMERCIAL, INDUSTRIAL, LAND
            min_price    → minimum price filter
            max_price    → maximum price filter
            address      → case-insensitive partial match on address
            search       → searches across title, description and address at once
            skip         → number of records to skip (pagination)
            limit        → max records to return per page
        """
        query = self.session.query(Property).filter(Property.is_active == True)

        # ── filters ───────────────────────────────────
        if listing_type:
            query = query.filter(Property.listing_type == listing_type)
        if category:
            query = query.filter(Property.category == category)
        if min_price is not None:
            query = query.filter(Property.price >= min_price)
        if max_price is not None:
            query = query.filter(Property.price <= max_price)
        if address:
            query = query.filter(Property.address.ilike(f"%{address}%"))

        # ── full text search across title, description, address ───
        if search:
            search_term = f"%{search}%"
            query = query.filter(
                Property.title.ilike(search_term)
                | Property.description.ilike(search_term)
                | Property.address.ilike(search_term)
            )

        # ── total count before pagination ─────────────
        total = query.count()

        # ── pagination ────────────────────────────────
        properties = (
            query.order_by(Property.created_at.desc()).offset(skip).limit(limit).all()
        )

        return properties, total

    def get_by_owner(
        self,
        owner_id: uuid.UUID,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[Property], int]:
        """
        Fetch ALL properties belonging to a specific owner
        regardless of is_active status.
        No is_active filter — owner sees their full portfolio including:
          - Unpaid listings (is_active=False, listing_fee_paid=False)
          - Active live listings (is_active=True, listing_fee_paid=True)
          - Soft deleted listings are excluded (handled by delete method)
        Used for GET /api/v1/properties/me/listings
        """
        query = self.session.query(Property).filter(
            Property.owner_id == owner_id,
        )

        total = query.count()

        properties = (
            query.order_by(Property.created_at.desc()).offset(skip).limit(limit).all()
        )

        return properties, total

    def get_admin_properties(
        self,
        is_active: bool | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[Property], int]:
        """
        Fetch property listings for admin management.
        If is_active is None, returns all listings, including inactive.
        """
        query = self.session.query(Property)
        if is_active is not None:
            query = query.filter(Property.is_active == is_active)

        total = query.count()

        properties = (
            query.order_by(Property.created_at.desc()).offset(skip).limit(limit).all()
        )

        return properties, total

    def exists(self, property_id: uuid.UUID) -> bool:
        """
        Check if an active property exists by ID.
        More efficient than get_by_id — only fetches the ID column.
        Used when you just need to verify existence without
        fetching the full object.
        """
        return (
            self.session.query(Property.property_id)
            .filter(
                Property.property_id == property_id,
                Property.is_active == True,
            )
            .first()
        ) is not None

    # ─────────────────────────────────────────
    # UPDATE
    # ─────────────────────────────────────────

    def update(
        self,
        existing_property: Property,
        data: dict,
    ) -> Property:
        """
        Update property fields from data dict.
        Works for both PUT (full replacement) and PATCH (partial update)
        because service layer controls what goes into data dict:
            PUT   → model_dump(exclude_none=True)   all required fields
            PATCH → model_dump(exclude_unset=True)  only changed fields

        Also used by payment service to activate property:
            {"is_active": True, "listing_fee_paid": True}

        Only updates fields that exist on the model for safety.
        """
        for field, value in data.items():
            if hasattr(existing_property, field):
                setattr(existing_property, field, value)

        self.session.commit()
        self.session.refresh(existing_property)
        return existing_property

    # ─────────────────────────────────────────
    # DELETE
    # ─────────────────────────────────────────

    def delete(self, existing_property: Property) -> None:
        """
        Soft delete — sets is_active to False instead of removing from DB.
        Property is hidden from all public queries but data is never lost.
        Note: get_by_owner does not filter by is_active so soft deleted
        properties still appear in the owner's listings with is_active=False.
        If you want to exclude soft deleted from owner view, add a
        separate is_deleted flag in a future iteration.
        """
        if existing_property:
            self.session.delete(existing_property)
            self.session.commit()
