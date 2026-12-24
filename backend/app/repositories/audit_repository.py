import asyncio
from datetime import datetime

from app.models.enums import AuditCategory
from app.repositories.base import BaseRepository, Document, decode_doc


class AuditRepository(BaseRepository):
    """Append-only: entries are inserted and read, never changed or removed by the app."""

    collection_name = "audit_logs"

    async def ensure_indexes(self) -> None:
        await self._col.create_index([("created_at", -1)])
        await self._col.create_index([("actor.id", 1), ("created_at", -1)])
        await self._col.create_index([("contact_id", 1), ("created_at", -1)])

    async def find(
        self,
        *,
        actor_id: str | None = None,
        category: AuditCategory | None = None,
        contact_id: str | None = None,
        since: datetime | None = None,
        until: datetime | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[list[Document], int]:
        query: Document = {}
        if actor_id:
            query["actor.id"] = actor_id
        if category:
            query["action"] = {"$regex": f"^{category.value}\\."}
        if contact_id:
            query["contact_id"] = contact_id
        when: Document = {}
        if since:
            when["$gte"] = since
        if until:
            when["$lt"] = until
        if when:
            query["created_at"] = when

        async def page() -> list[Document]:
            cursor = self._col.find(query).sort([("created_at", -1), ("_id", -1)])
            return [decode_doc(doc) async for doc in cursor.skip(skip).limit(limit)]

        items, total = await asyncio.gather(page(), self._col.count_documents(query))
        return items, total
