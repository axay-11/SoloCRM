from datetime import datetime

from app.repositories.base import BaseRepository, Document, decode_doc


class SessionRepository(BaseRepository):
    collection_name = "sessions"

    async def ensure_indexes(self) -> None:
        await self._col.create_index("token_hash", unique=True)
        await self._col.create_index("user_id")
        # MongoDB removes expired sessions by itself.
        await self._col.create_index("expires_at", expireAfterSeconds=0)

    async def create(self, token_hash: str, user_id: str, expires_at: datetime) -> Document:
        return await self.insert(
            {"token_hash": token_hash, "user_id": user_id, "expires_at": expires_at}
        )

    async def get_by_token_hash(self, token_hash: str) -> Document | None:
        return decode_doc(await self._col.find_one({"token_hash": token_hash}))

    async def delete_by_token_hash(self, token_hash: str) -> None:
        await self._col.delete_one({"token_hash": token_hash})

    async def delete_by_user(self, user_id: str, keep_token_hash: str | None = None) -> None:
        query: Document = {"user_id": user_id}
        if keep_token_hash:
            query["token_hash"] = {"$ne": keep_token_hash}
        await self._col.delete_many(query)
