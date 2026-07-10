from __future__ import annotations

import uuid
from decimal import Decimal
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.encoders import jsonable_encoder
from fastapi_limiter.depends import RateLimiter
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.redis_client import get_json, set_json, delete_key, delete_pattern
from app.core.dependencies import get_current_user, get_db
from app.models.property import ListingType, PropertyCategory
from app.models.user import User
from app.repositories.property_repository import PropertyRepository
from app.schema.property import (
    PaginatedPropertyResponse,
    PropertyCreateSchema,
    PropertyDetailResponse,
    PropertyReplaceSchema,
    PropertyResponse,
    PropertyUpdateSchema,
)
from app.services.property_service import PropertyService


router = APIRouter(prefix="/properties", tags=["properties"])


def get_property_service(db: Session = Depends(get_db)) -> PropertyService:
    return PropertyService(PropertyRepository(db))


@router.get(
    "",
    response_model=PaginatedPropertyResponse,
)
def get_all_properties(
    listing_type: Optional[ListingType] = None,
    category: Optional[PropertyCategory] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    address: Optional[str] = None,
    search: Optional[str] = None,
    skip: int = 0,
    limit: int = 20,
    service: PropertyService = Depends(get_property_service),
):
    cache_key = f"properties:list:{listing_type}:{category}:{min_price}:{max_price}:{address}:{search}:{skip}:{limit}"

    cached = get_json(cache_key)

    if cached is not None:
        return cached

    res = service.get_all_properties(
        listing_type=listing_type,
        category=category,
        min_price=min_price,
        max_price=max_price,
        address=address,
        search=search,
        skip=skip,
        limit=limit,
    )

    set_json(cache_key, jsonable_encoder(res), ttl_seconds=60)

    return res



@router.get(
    "/me/listings",
    response_model=PaginatedPropertyResponse,
)
def get_my_properties(
    skip: int = 0,
    limit: int = 20,
    current_user: User = Depends(get_current_user),
    service: PropertyService = Depends(get_property_service),
):
    return service.get_my_properties(
        current_user=current_user,
        skip=skip,
        limit=limit,
    )



@router.get(
    "/{property_id}",
    response_model=PropertyDetailResponse,
)
def get_property(
    property_id: uuid.UUID,
    service: PropertyService = Depends(get_property_service),
):
    cache_key = f"property:{property_id}"

    cached = get_json(cache_key)

    if cached is not None:
        return cached

    res = service.get_property(property_id)

    set_json(
        cache_key,
        jsonable_encoder(res),
        ttl_seconds=120,
    )

    return res



@router.post(
    "",
    response_model=PropertyResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(RateLimiter(times=5, seconds=60))]
)
async def create_property(
    title: str = Form(...),
    category: PropertyCategory = Form(...),
    listing_type: ListingType = Form(...),
    price: Decimal = Form(...),
    address: str = Form(...),
    description: Optional[str] = Form(None),
    latitude: Optional[Decimal] = Form(None),
    longitude: Optional[Decimal] = Form(None),
    images: list[UploadFile] = File(default=[]),
    current_user: User = Depends(get_current_user),
    service: PropertyService = Depends(get_property_service),
):

    try:
        data = PropertyCreateSchema(
            title=title,
            description=description,
            category=category,
            listing_type=listing_type,
            price=price,
            address=address,
            latitude=latitude,
            longitude=longitude,
        )

    except ValidationError as exc:
        raise HTTPException(
            status_code=422,
            detail=jsonable_encoder(exc.errors()),
        )

    res = await service.create_property(
        data=data,
        images=images,
        current_user=current_user,
    )

    delete_pattern("properties:list:*")

    return res




@router.patch(
    "/{property_id}",
    response_model=PropertyResponse,
    dependencies=[Depends(RateLimiter(times=10, seconds=60))]
)
async def update_property(
    property_id: uuid.UUID,
    title: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    category: Optional[PropertyCategory] = Form(None),
    listing_type: Optional[ListingType] = Form(None),
    price: Optional[Decimal] = Form(None),
    address: Optional[str] = Form(None),
    latitude: Optional[Decimal] = Form(None),
    longitude: Optional[Decimal] = Form(None),
    current_user: User = Depends(get_current_user),
    service: PropertyService = Depends(get_property_service),
):

    if not any(
        [
            title,
            description,
            category,
            listing_type,
            price,
            address,
            latitude,
            longitude,
        ]
    ):
        raise HTTPException(
            status_code=400,
            detail="Provide at least one field to update",
        )


    try:
        patch_schema = PropertyUpdateSchema(
            **{
                k: v
                for k, v in {
                    "title": title,
                    "description": description,
                    "category": category,
                    "listing_type": listing_type,
                    "price": price,
                    "address": address,
                    "latitude": latitude,
                    "longitude": longitude,
                }.items()
                if v is not None
            }
        )

    except ValidationError as exc:
        raise HTTPException(
            status_code=422,
            detail=jsonable_encoder(exc.errors()),
        )


    res = await service.update_property(
        property_id=property_id,
        data=patch_schema,
        current_user=current_user,
    )

    delete_key(f"property:{property_id}")
    delete_pattern("properties:list:*")

    return res



@router.put(
    "/{property_id}",
    response_model=PropertyResponse,
)
async def replace_property(
    property_id: uuid.UUID,
    title: str = Form(...),
    category: PropertyCategory = Form(...),
    listing_type: ListingType = Form(...),
    price: Decimal = Form(...),
    address: str = Form(...),
    description: Optional[str] = Form(None),
    latitude: Optional[Decimal] = Form(None),
    longitude: Optional[Decimal] = Form(None),
    images: List[UploadFile] = File(default=[]),
    current_user: User = Depends(get_current_user),
    service: PropertyService = Depends(get_property_service),
):

    try:
        data = PropertyReplaceSchema(
            title=title,
            description=description,
            category=category,
            listing_type=listing_type,
            price=price,
            address=address,
            latitude=latitude,
            longitude=longitude,
        )

    except ValidationError as exc:
        raise HTTPException(
            status_code=422,
            detail=jsonable_encoder(exc.errors()),
        )


    valid_images = [
        img for img in images
        if img.filename
    ]


    res = await service.replace_property(
        property_id=property_id,
        data=data,
        images=valid_images or None,
        current_user=current_user,
    )

    delete_key(f"property:{property_id}")
    delete_pattern("properties:list:*")

    return res