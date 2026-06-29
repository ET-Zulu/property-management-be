from __future__ import annotations

import os
import uuid
from typing import Optional

import cloudinary
import cloudinary.uploader
from dotenv import load_dotenv
from fastapi import HTTPException, UploadFile, status

from app.models.property import ListingType, Property, PropertyCategory
from app.models.user import User, UserRole
from app.repositories.property_repository import PropertyRepository
from app.schema.property import (
    PaginatedPropertyResponse,
    PropertyCreateSchema,
    PropertyReplaceSchema,
    PropertyResponse,
    PropertyUpdateSchema,
)

# ─────────────────────────────────────────
# CLOUDINARY CONFIGURATION
# ─────────────────────────────────────────

load_dotenv()

cloudinary.config(
    cloud_name=os.getenv("CLOUDINARY_CLOUD_NAME"),
    api_key=os.getenv("CLOUDINARY_API_KEY"),
    api_secret=os.getenv("CLOUDINARY_API_SECRET"),
    secure=True,
)

# ─────────────────────────────────────────
# CONSTANTS
# ─────────────────────────────────────────

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}
MAX_IMAGE_SIZE_MB = 5
MAX_IMAGE_SIZE_BYTES = MAX_IMAGE_SIZE_MB * 1024 * 1024
MAX_IMAGES_PER_PROPERTY = 10
CHUNK_SIZE = 1024 * 1024  # 1MB chunks


class PropertyService:
    def __init__(self, property_repo: PropertyRepository):
        self.property_repo = property_repo

    # ─────────────────────────────────────────
    # IMAGE HELPERS
    # ─────────────────────────────────────────

    def _validate_images(self, images: list[UploadFile]) -> None:
        """
        Validate uploaded images:
        - Must not exceed MAX_IMAGES_PER_PROPERTY
        - Must be jpeg, png, or webp (checked by content_type AND extension)
        """
        if len(images) > MAX_IMAGES_PER_PROPERTY:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Maximum {MAX_IMAGES_PER_PROPERTY} images allowed",
            )

        for image in images:
            if image.content_type not in ALLOWED_IMAGE_TYPES:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid file type '{image.content_type}'. Allowed: jpeg, png, webp",
                )

            extension = image.filename.split(".")[-1].lower()
            if extension not in ALLOWED_EXTENSIONS:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid file extension '.{extension}'. Allowed: jpg, jpeg, png, webp",
                )

    async def _save_images(
        self,
        images: list[UploadFile],
        property_id: uuid.UUID,
    ) -> list[str]:
        import io

        saved_urls = []

        for image in images:
            contents = await image.read()

            if len(contents) > MAX_IMAGE_SIZE_BYTES:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Image '{image.filename}' exceeds {MAX_IMAGE_SIZE_MB}MB limit",
                )

            result = cloudinary.uploader.upload(
                io.BytesIO(contents),
                folder=f"properties/{property_id}",
                resource_type="image",
            )

            saved_urls.append(result["secure_url"])

        return saved_urls

    def _delete_images_from_cloudinary(self, media_urls: list[str] | None) -> None:
        """
        Delete images from Cloudinary by extracting public_id from each URL.
        Cloudinary public_id is the path after /upload/v{version}/ without extension.
        e.g. https://res.cloudinary.com/app/image/upload/v123/properties/abc/photo.jpg
             → public_id = properties/abc/photo
        """
        if not media_urls:
            return

        for url in media_urls:
            try:
                # take everything after /upload/
                after_upload = url.split("/upload/")[1]
                segments = after_upload.split("/")

                # skip version segment if present (v1234567890)
                if segments[0].startswith("v") and segments[0][1:].isdigit():
                    segments = segments[1:]

                # remove file extension to get public_id
                public_id = "/".join(segments).rsplit(".", 1)[0]
                cloudinary.uploader.destroy(public_id)
            except Exception:
                # silently skip — image may already be deleted or URL malformed
                pass

    def _check_ownership(
        self,
        existing_property: Property,
        current_user: User,
    ) -> None:
        """
        Check if the current user owns the property or is an admin.
        Raises 403 if not authorized.
        """
        is_owner = existing_property.owner_id == current_user.user_id
        is_admin = current_user.role == UserRole.ADMIN

        if not is_owner and not is_admin:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to modify this property",
            )

    # ─────────────────────────────────────────
    # CREATE
    # ─────────────────────────────────────────

    async def create_property(
        self,
        data: PropertyCreateSchema,
        images: Optional[list[UploadFile]],
        current_user: User,
    ) -> Property:
        """
        Create a new property listing.
        Saves to DB first to get property_id,
        then uploads images to Cloudinary using that ID as folder name.
        """
        new_property = Property(
            owner_id=current_user.user_id,
            title=data.title,
            description=data.description,
            category=data.category,
            listing_type=data.listing_type,
            price=data.price,
            address=data.address,
            latitude=data.latitude,
            longitude=data.longitude,
            is_active=True,  # Set to True so it immediately appears in the public listing and allows chats
            listing_fee_paid=False,
        )

        # save to DB first to get property_id
        created = self.property_repo.create(new_property)

        # upload images to Cloudinary if provided
        if images:
            self._validate_images(images)
            media_urls = await self._save_images(images, created.property_id)
            created = self.property_repo.update(created, {"media_urls": media_urls})

        return created

    # ─────────────────────────────────────────
    # READ
    # ─────────────────────────────────────────

    def get_all_properties(
        self,
        listing_type: Optional[ListingType] = None,
        category: Optional[PropertyCategory] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        address: Optional[str] = None,
        search: Optional[str] = None,
        skip: int = 0,
        limit: int = 20,
    ) -> PaginatedPropertyResponse:
        """
        Get all active properties with optional filters and pagination.
        Public — no authentication required.
        """
        if skip < 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="skip must be a positive number",
            )
        if limit < 1 or limit > 100:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="limit must be between 1 and 100",
            )

        properties, total = self.property_repo.get_all(
            listing_type=listing_type,
            category=category,
            min_price=min_price,
            max_price=max_price,
            address=address,
            search=search,
            skip=skip,
            limit=limit,
        )

        return PaginatedPropertyResponse(
            total=total,
            skip=skip,
            limit=limit,
            data=[PropertyResponse.model_validate(p) for p in properties],
        )

    def get_property(self, property_id: uuid.UUID) -> Property:
        """
        Get a single property by ID including owner contact info.
        Public — buyer sees owner phone and email to contact directly.
        Raises 404 if property not found.
        """
        existing_property = self.property_repo.get_by_id(property_id)

        if not existing_property:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Property not found",
            )

        return existing_property

    def get_my_properties(
        self,
        current_user: User,
        skip: int = 0,
        limit: int = 20,
    ) -> PaginatedPropertyResponse:
        """
        Get all properties belonging to the logged in lessor.
        Protected — requires authentication.
        """
        properties, total = self.property_repo.get_by_owner(
            owner_id=current_user.user_id,
            skip=skip,
            limit=limit,
        )

        return PaginatedPropertyResponse(
            total=total,
            skip=skip,
            limit=limit,
            data=[PropertyResponse.model_validate(p) for p in properties],
        )

    # ─────────────────────────────────────────
    # UPDATE
    # ─────────────────────────────────────────

    async def update_property(
        self,
        property_id: uuid.UUID,
        data: PropertyUpdateSchema,
        current_user: User,
    ) -> Property:
        """
        PATCH — partial update of text fields only.
        Images are managed separately via add_images / delete_image.
        Only updates fields that were actually sent.
        """
        existing_property = self.property_repo.get_by_id_without_owner(property_id)

        if not existing_property:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Property not found",
            )

        self._check_ownership(existing_property, current_user)

        update_data = data.model_dump(exclude_unset=True)

        return self.property_repo.update(existing_property, update_data)

    async def replace_property(
        self,
        property_id: uuid.UUID,
        data: PropertyReplaceSchema,
        images: Optional[list[UploadFile]],
        current_user: User,
    ) -> Property:
        """
        PUT — full replacement.
        All required fields must be sent.
        If new images provided, old ones deleted from Cloudinary and replaced.
        """
        existing_property = self.property_repo.get_by_id_without_owner(property_id)

        if not existing_property:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Property not found",
            )

        self._check_ownership(existing_property, current_user)

        replace_data = data.model_dump(exclude_none=True)

        if images:
            self._validate_images(images)
            self._delete_images_from_cloudinary(existing_property.media_urls)
            new_media_urls = await self._save_images(images, property_id)
            replace_data["media_urls"] = new_media_urls

        return self.property_repo.update(existing_property, replace_data)

    # ─────────────────────────────────────────
    # IMAGE MANAGEMENT
    # ─────────────────────────────────────────

    async def add_images(
        self,
        property_id: uuid.UUID,
        images: list[UploadFile],
        current_user: User,
    ) -> Property:
        """
        Append new images to a property without touching existing ones.
        Respects MAX_IMAGES_PER_PROPERTY across old + new combined.
        """
        existing_property = self.property_repo.get_by_id_without_owner(property_id)

        if not existing_property:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Property not found",
            )

        self._check_ownership(existing_property, current_user)

        current_count = len(existing_property.media_urls or [])
        if current_count + len(images) > MAX_IMAGES_PER_PROPERTY:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Cannot exceed {MAX_IMAGES_PER_PROPERTY} images. "
                    f"You have {current_count}, trying to add {len(images)}."
                ),
            )

        self._validate_images(images)
        new_urls = await self._save_images(images, property_id)

        # append to existing — do not touch current images
        merged = (existing_property.media_urls or []) + new_urls

        return self.property_repo.update(existing_property, {"media_urls": merged})

    def delete_image(
        self,
        property_id: uuid.UUID,
        filename: str,
        current_user: User,
    ) -> Property:
        """
        Delete a single image by its filename.
        Filename is the last segment of the Cloudinary URL without extension.
        e.g. https://res.cloudinary.com/app/image/upload/properties/abc/a1b2c3.jpg
             → filename = a1b2c3
        """
        existing_property = self.property_repo.get_by_id_without_owner(property_id)

        if not existing_property:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Property not found",
            )

        self._check_ownership(existing_property, current_user)

        media_urls = existing_property.media_urls or []

        if not media_urls:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This property has no images",
            )

        # match by filename with OR without extension
        target_url = next(
            (
                url
                for url in media_urls
                if url.split("/")[-1]
                == filename  # with extension: ol2ghgtjcwktvgsflfps.png
                or url.split("/")[-1].rsplit(".", 1)[0]
                == filename  # without extension: ol2ghgtjcwktvgsflfps
            ),
            None,
        )

        if not target_url:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Image '{filename}' not found on this property",
            )

        # delete from Cloudinary
        self._delete_images_from_cloudinary([target_url])

        # rebuild list without deleted image
        updated_urls = [url for url in media_urls if url != target_url]

        return self.property_repo.update(
            existing_property,
            {"media_urls": updated_urls or None},
        )

    # ─────────────────────────────────────────
    # DELETE
    # ─────────────────────────────────────────

    def delete_property(
        self,
        property_id: uuid.UUID,
        current_user: User,
    ) -> dict:
        """
        Soft delete a property.
        Only owner or admin can delete.
        Also deletes all images from Cloudinary.
        """
        existing_property = self.property_repo.get_by_id_without_owner(property_id)

        if not existing_property:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Property not found",
            )

        self._check_ownership(existing_property, current_user)

        # delete all images from Cloudinary
        self._delete_images_from_cloudinary(existing_property.media_urls)

        # soft delete in DB
        self.property_repo.delete(existing_property)

        return {"message": "Property deleted successfully"}
