from __future__ import annotations

import uuid
from typing import Optional

from fastapi import HTTPException, status

from app.models.property import Property
from app.models.user import User
from app.repositories.payment_repository import PaymentRepository
from app.repositories.property_repository import PropertyRepository
from app.repositories.user_repository import UserRepository
from app.schema.property import (
    PaginatedPropertyResponse,
    PropertyDetailResponse,
    PropertyResponse,
    PropertyUpdateSchema,
)
from app.schema.user import (
    ListingsSummaryResponse,
    PaginatedUserListingStatsResponse,
    PaginatedUserResponse,
    UserListingStatsResponse,
    UserResponse,
    UserUpdateSchema,
)


class AdminService:
    def __init__(
        self,
        user_repo: UserRepository,
        property_repo: PropertyRepository,
        payment_repo: PaymentRepository,
    ):
        self.user_repo = user_repo
        self.property_repo = property_repo
        self.payment_repo = payment_repo

    def _validate_pagination(self, skip: int, limit: int) -> None:
        if skip < 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="skip must be a non-negative integer",
            )
        if limit < 1 or limit > 100:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="limit must be between 1 and 100",
            )

    def list_users(
        self,
        active: Optional[bool],
        skip: int = 0,
        limit: int = 20,
    ) -> PaginatedUserResponse:
        self._validate_pagination(skip, limit)

        users, total = self.user_repo.list_users(active=active, skip=skip, limit=limit)

        return PaginatedUserResponse(
            total=total,
            skip=skip,
            limit=limit,
            data=[UserResponse.model_validate(user) for user in users],
        )

    def get_user(self, user_id: uuid.UUID) -> User:
        user = self.user_repo.get_by_id(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )
        return user

    def update_user(self, user_id: uuid.UUID, data: UserUpdateSchema) -> User:
        existing_user = self.user_repo.get_by_id(user_id)
        if not existing_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        update_data = data.model_dump(exclude_unset=True)
        if not update_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Provide at least one field to update",
            )

        return self.user_repo.update_user(existing_user, update_data)

    def delete_user(self, user_id: uuid.UUID) -> dict:
        existing_user = self.user_repo.get_by_id(user_id)
        if not existing_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        self.user_repo.soft_delete(existing_user)
        return {"message": "User deleted successfully"}

    def list_properties(
        self,
        active: Optional[bool],
        skip: int = 0,
        limit: int = 20,
    ) -> PaginatedPropertyResponse:
        self._validate_pagination(skip, limit)

        properties, total = self.property_repo.get_admin_properties(
            is_active=active,
            skip=skip,
            limit=limit,
        )

        return PaginatedPropertyResponse(
            total=total,
            skip=skip,
            limit=limit,
            data=[PropertyResponse.model_validate(property_) for property_ in properties],
        )

    def get_listings_summary(self) -> ListingsSummaryResponse:
        total_users = self.payment_repo.count_distinct_successful_users() or 0
        total_payments = self.payment_repo.count_successful_payments() or 0
        return ListingsSummaryResponse(
            total_users_with_listings=total_users,
            total_amount_collected=total_payments * 250,
        )

    def list_users_listing_stats(
        self,
        skip: int = 0,
        limit: int = 20,
        name: str | None = None,
        min_listings: int | None = None,
        max_listings: int | None = None,
        min_amount: int | None = None,
        max_amount: int | None = None,
    ) -> PaginatedUserListingStatsResponse:
        stats, total = self.payment_repo.list_users_with_successful_payments(
            name=name,
            min_listings=min_listings,
            max_listings=max_listings,
            min_amount=min_amount,
            max_amount=max_amount,
            skip=skip,
            limit=limit,
        )

        return PaginatedUserListingStatsResponse(
            total=total,
            skip=skip,
            limit=limit,
            data=[
                UserListingStatsResponse(
                    user_id=user.user_id,
                    full_name=user.full_name,
                    email=user.email,
                    listing_count=listing_count,
                    total_amount=listing_count * 250,
                )
                for user, listing_count in stats
            ],
        )

    def get_property(self, property_id: uuid.UUID) -> Property:
        property_ = self.property_repo.get_by_id_without_owner(property_id)
        if not property_:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Property not found",
            )
        return property_

    def update_property(
        self,
        property_id: uuid.UUID,
        data: PropertyUpdateSchema,
    ) -> Property:
        existing_property = self.property_repo.get_by_id_without_owner(property_id)
        if not existing_property:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Property not found",
            )

        update_data = data.model_dump(exclude_unset=True)
        if not update_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Provide at least one field to update",
            )

        return self.property_repo.update(existing_property, update_data)

    def delete_property(self, property_id: uuid.UUID) -> dict:
        existing_property = self.property_repo.get_by_id_without_owner(property_id)
        if not existing_property:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Property not found",
            )

        self.property_repo.delete(existing_property)
        return {"message": "Property deleted successfully"}
