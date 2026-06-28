import html
import os

import httpx

from app.models.property import Property


class TelegramService:
    """Telegram service for publishing active properties."""

    TELEGRAM_API_URL = "https://api.telegram.org"

    def __init__(self):
        self.bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
        self.channel = os.getenv("TELEGRAM_CHANNEL")  # Example: @YourChannel
        self.client = httpx.AsyncClient(timeout=20.0)

    async def send_property_to_channel(self, property_obj: Property) -> bool:
        """
        Publish a property to the Telegram channel.

        Returns:
            True if successful, False otherwise.
        """
        if not self.bot_token or not self.channel:
            print("Telegram configuration is missing.")
            return False

        message = self._format_message(property_obj)

        try:
            if property_obj.media_urls:
                await self._send_photo(
                    photo=property_obj.media_urls[0],
                    caption=message,
                )

                if len(property_obj.media_urls) > 1:
                    await self._send_media_group(property_obj.media_urls[1:10])

            else:
                await self._send_text(message)

            return True

        except httpx.HTTPError as e:
            print(f"Telegram HTTP Error: {e}")
            return False

        except Exception as e:
            print(f"Telegram Error: {e}")
            return False

    def _format_message(self, property_obj: Property) -> str:
        """Create a professional Telegram post."""

        title = html.escape(property_obj.title)

        description = (
            html.escape(property_obj.description.strip())
            if property_obj.description
            else "No description provided."
        )

        address = html.escape(property_obj.address)

        category = property_obj.category.value.replace("_", " ").title()
        listing_type = property_obj.listing_type.value.replace("_", " ").title()

        price = f"ETB {float(property_obj.price):,.2f}"

        owner_email = (
            html.escape(property_obj.owner.email)
            if property_obj.owner and property_obj.owner.email
            else "N/A"
        )

        owner_phone = (
            html.escape(property_obj.owner.phone_number)
            if property_obj.owner and property_obj.owner.phone_number
            else "N/A"
        )

        hashtags = (
            f"#{category.replace(' ', '')} "
            f"#{listing_type.replace(' ', '')} "
            "#RealEstate #Ethiopia"
        )

        message = (
            f"🏠 <b>{title}</b>\n\n"
            f"📍 <b>Location:</b> {address}\n"
            f"💰 <b>Price:</b> {price}\n"
            f"🏷 <b>Category:</b> {category}\n"
            f"🔑 <b>Listing:</b> {listing_type}\n\n"
            f"📝 <b>Description</b>\n"
            f"{description}\n\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"📞 <b>Contact</b>\n"
            f"📧 {owner_email}\n"
            f"☎️ {owner_phone}\n\n"
            f"{hashtags}"
        )

        # Telegram captions are limited to 1024 characters.
        return message[:1020] if len(message) > 1024 else message

    async def _send_text(self, message: str):
        response = await self.client.post(
            f"{self.TELEGRAM_API_URL}/bot{self.bot_token}/sendMessage",
            json={
                "chat_id": self.channel,
                "text": message,
                "parse_mode": "HTML",
                "disable_web_page_preview": True,
            },
        )

        response.raise_for_status()

    async def _send_photo(self, photo: str, caption: str):
        response = await self.client.post(
            f"{self.TELEGRAM_API_URL}/bot{self.bot_token}/sendPhoto",
            json={
                "chat_id": self.channel,
                "photo": photo,
                "caption": caption,
                "parse_mode": "HTML",
            },
        )

        response.raise_for_status()

    async def _send_media_group(self, photos: list[str]):
        media = [{"type": "photo", "media": photo} for photo in photos]

        response = await self.client.post(
            f"{self.TELEGRAM_API_URL}/bot{self.bot_token}/sendMediaGroup",
            json={
                "chat_id": self.channel,
                "media": media,
            },
        )

        response.raise_for_status()

    async def close(self):
        await self.client.aclose()