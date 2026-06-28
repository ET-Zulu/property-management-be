from __future__ import annotations

import uuid
from typing import Optional
from datetime import datetime

from fastapi import APIRouter, Depends
from fastapi.encoders import jsonable_encoder
from app.core.redis_client import get_json, set_json, delete_key, delete_pattern
from sqlalchemy.orm import Session
from starlette import status

from app.core.dependencies import get_current_admin, get_db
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
    UserResponse,
    UserUpdateSchema,
)
from app.services.admin_service import AdminService
from app.models.user import User
from app.repositories.feedback_repository import FeedbackRepository
from app.services.feedback_service import FeedbackService
from app.schema.feedback import PaginatedFeedbackResponse

router = APIRouter(prefix="/admin", tags=["admin"])


def get_admin_service(db: Session = Depends(get_db)) -> AdminService:
    return AdminService(
        user_repo=UserRepository(db),
        property_repo=PropertyRepository(db),
        payment_repo=PaymentRepository(db),
    )


def get_feedback_admin_service(db: Session = Depends(get_db)) -> FeedbackService:
    return FeedbackService(FeedbackRepository(db), UserRepository(db))


@router.get(
    "/users",
    response_model=PaginatedUserResponse,
    summary="Get all users",
    description="Admin only endpoint to list users. Use is_active to filter active or inactive accounts.",
)
def get_all_users(
    is_active: Optional[bool] = None,
    skip: int = 0,
    limit: int = 20,
    current_user: User = Depends(get_current_admin),
    service: AdminService = Depends(get_admin_service),
):
    cache_key = f"admin:users:list:{is_active}:{skip}:{limit}"
    cached = get_json(cache_key)
    if cached is not None:
        return cached

    res = service.list_users(active=is_active, skip=skip, limit=limit)
    set_json(cache_key, jsonable_encoder(res), ttl_seconds=60)
    return res


@router.get(
    "/users/{user_id}",
    response_model=UserResponse,
    summary="Get user details",
    description="Admin only endpoint to fetch a single user by ID, including inactive accounts.",
)
def get_user(
    user_id: uuid.UUID,
    current_user: User = Depends(get_current_admin),
    service: AdminService = Depends(get_admin_service),
):
    cache_key = f"admin:user:{user_id}"
    cached = get_json(cache_key)
    if cached is not None:
        return cached

    res = service.get_user(user_id)
    set_json(cache_key, jsonable_encoder(res), ttl_seconds=120)
    return res


@router.patch(
    "/users/{user_id}",
    response_model=UserResponse,
    summary="Update user details",
    description="Admin only endpoint to update a user's name, phone, or role.",
)
def update_user(
    user_id: uuid.UUID,
    data: UserUpdateSchema,
    current_user: User = Depends(get_current_admin),
    service: AdminService = Depends(get_admin_service),
):
    res = service.update_user(user_id=user_id, data=data)
    delete_key(f"admin:user:{user_id}")
    delete_pattern("admin:users:list:*")
    return res


@router.delete(
    "/users/{user_id}",
    status_code=status.HTTP_200_OK,
    summary="Soft delete a user",
    description="Admin only endpoint to deactivate a user without removing their record from the database.",
)
def delete_user(
    user_id: uuid.UUID,
    current_user: User = Depends(get_current_admin),
    service: AdminService = Depends(get_admin_service),
):
    res = service.delete_user(user_id=user_id)
    delete_key(f"admin:user:{user_id}")
    delete_pattern("admin:users:list:*")
    return res


@router.get(
    "/properties",
    response_model=PaginatedPropertyResponse,
    summary="Get all property listings",
    description="Admin only endpoint to list properties with optional active/inactive filtering and pagination.",
)
def get_all_properties(
    is_active: Optional[bool] = None,
    skip: int = 0,
    limit: int = 20,
    current_user: User = Depends(get_current_admin),
    service: AdminService = Depends(get_admin_service),
):
    cache_key = f"admin:properties:list:{is_active}:{skip}:{limit}"
    cached = get_json(cache_key)
    if cached is not None:
        return cached

    res = service.list_properties(active=is_active, skip=skip, limit=limit)
    set_json(cache_key, jsonable_encoder(res), ttl_seconds=60)
    return res


@router.get(
    "/properties/{property_id}",
    response_model=PropertyDetailResponse,
    summary="Get property details",
    description="Admin only endpoint to fetch a property by ID, including inactive listings.",
)
def get_property(
    property_id: uuid.UUID,
    current_user: User = Depends(get_current_admin),
    service: AdminService = Depends(get_admin_service),
):
    cache_key = f"admin:property:{property_id}"
    cached = get_json(cache_key)
    if cached is not None:
        return cached

    res = service.get_property(property_id)
    set_json(cache_key, jsonable_encoder(res), ttl_seconds=120)
    return res


@router.patch(
    "/properties/{property_id}",
    response_model=PropertyResponse,
    summary="Update a property listing",
    description="Admin only endpoint to update metadata for a single property listing.",
)
def update_property(
    property_id: uuid.UUID,
    data: PropertyUpdateSchema,
    current_user: User = Depends(get_current_admin),
    service: AdminService = Depends(get_admin_service),
):
    res = service.update_property(property_id=property_id, data=data)
    delete_key(f"admin:property:{property_id}")
    delete_key(f"property:{property_id}")
    delete_pattern("admin:properties:list:*")
    delete_pattern("properties:list:*")
    return res


@router.delete(
    "/properties/{property_id}",
    status_code=status.HTTP_200_OK,
    summary="Soft delete a property listing",
    description="Admin only endpoint to deactivate a property without removing it from the database.",
)
def delete_property(
    property_id: uuid.UUID,
    current_user: User = Depends(get_current_admin),
    service: AdminService = Depends(get_admin_service),
):
    res = service.delete_property(property_id=property_id)
    delete_key(f"admin:property:{property_id}")
    delete_key(f"property:{property_id}")
    delete_pattern("admin:properties:list:*")
    delete_pattern("properties:list:*")
    return res


@router.get(
    "/feedbacks",
    response_model=PaginatedFeedbackResponse,
    summary="List feedbacks",
    description="Admin only endpoint to list feedbacks with optional date filtering and name search",
)
def list_feedbacks(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    search: Optional[str] = None,
    skip: int = 0,
    limit: int = 20,
    current_user: User = Depends(get_current_admin),
    service: FeedbackService = Depends(get_feedback_admin_service),
):
    return service.list_feedbacks(
        skip=skip, limit=limit, start_date=start_date, end_date=end_date, search_name=search
    )


@router.get(
    "/listings-summary",
    response_model=ListingsSummaryResponse,
    summary="Get successful payment listings summary",
    description=(
        "Admin only endpoint that returns total users with successful payments "
        "and total amount collected assuming 250 birr per successful payment."
    ),
)
def get_listings_summary(
    current_user: User = Depends(get_current_admin),
    service: AdminService = Depends(get_admin_service),
):
    return service.get_listings_summary()


@router.get(
    "/user-listings",
    response_model=PaginatedUserListingStatsResponse,
    summary="List users with successful payment stats",
    description=(
        "Admin only endpoint that returns users with their successful listing counts "
        "and amounts collected, filtered by name, listing count, or amount ranges."
    ),
)
def list_user_listing_stats(
    name: Optional[str] = None,
    min_listings: Optional[int] = None,
    max_listings: Optional[int] = None,
    min_amount: Optional[int] = None,
    max_amount: Optional[int] = None,
    skip: int = 0,
    limit: int = 20,
    current_user: User = Depends(get_current_admin),
    service: AdminService = Depends(get_admin_service),
):
    return service.list_users_listing_stats(
        skip=skip,
        limit=limit,
        name=name,
        min_listings=min_listings,
        max_listings=max_listings,
        min_amount=min_amount,
        max_amount=max_amount,
    )

