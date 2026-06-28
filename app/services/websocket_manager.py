import json
import logging
from typing import Dict, List
import uuid

from fastapi import WebSocket
from redis.asyncio import Redis
import os

logger = logging.getLogger(__name__)

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

class WebSocketManager:
    def __init__(self):
        self.active_connections: Dict[str, List[WebSocket]] = {}
        self.redis = Redis.from_url(REDIS_URL, decode_responses=True)
        self.pubsub = self.redis.pubsub()
        self.channel_name = "chat_messages"
        self._listener_task = None

    async def connect(self, websocket: WebSocket, user_id: str):
        await websocket.accept()
        if user_id not in self.active_connections:
            self.active_connections[user_id] = []
        self.active_connections[user_id].append(websocket)
        logger.info(f"User {user_id} connected. Active devices: {len(self.active_connections[user_id])}")
        
        # Mark as online in redis
        await self.redis.setex(f"user:online:{user_id}", 60, "true")
        
        # Start the listener task if not already started
        if self._listener_task is None:
            import asyncio
            self._listener_task = asyncio.create_task(self._listen_to_redis())

    async def ping(self, user_id: str):
        """Keep the user online status active"""
        await self.redis.setex(f"user:online:{user_id}", 60, "true")

    async def disconnect(self, websocket: WebSocket, user_id: str):
        if user_id in self.active_connections:
            if websocket in self.active_connections[user_id]:
                self.active_connections[user_id].remove(websocket)
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]
                await self.redis.delete(f"user:online:{user_id}")
        logger.info(f"User {user_id} disconnected.")

    async def is_user_online(self, user_id: str) -> bool:
        return bool(await self.redis.exists(f"user:online:{user_id}"))

    async def send_personal_message(self, message: dict, user_id: str):
        # We publish everything to Redis, then the listener broadcasts it to the local websockets
        await self.redis.publish(
            self.channel_name,
            json.dumps({"target_user_id": str(user_id), "message": message})
        )

    async def broadcast_typing(self, conversation_id: str, sender_id: str, target_user_id: str):
        await self.send_personal_message(
            {"type": "user_typing", "conversation_id": str(conversation_id), "user_id": str(sender_id)},
            str(target_user_id)
        )

    async def broadcast_seen(self, conversation_id: str, target_user_id: str):
        await self.send_personal_message(
            {"type": "message_seen", "conversation_id": str(conversation_id)},
            str(target_user_id)
        )

    async def broadcast_new_message(self, message_data: dict, target_user_id: str):
        await self.send_personal_message(
            {"type": "new_message", "message": message_data},
            str(target_user_id)
        )

    async def _listen_to_redis(self):
        try:
            await self.pubsub.subscribe(self.channel_name)
            async for message in self.pubsub.listen():
                if message["type"] == "message":
                    data = json.loads(message["data"])
                    target_user_id = data.get("target_user_id")
                    payload = data.get("message")
                    
                    if target_user_id and target_user_id in self.active_connections:
                        # Send to all connected devices of this user
                        # We iterate over a copy of the list to avoid issues if a websocket disconnects concurrently
                        for ws in list(self.active_connections[target_user_id]):
                            try:
                                await ws.send_json(payload)
                            except Exception as e:
                                logger.error(f"Error sending to ws: {e}")
        except Exception as e:
            logger.error(f"Redis listener failed: {e}")
        finally:
            self._listener_task = None

manager = WebSocketManager()
