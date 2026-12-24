import asyncio
import re
from datetime import date

from app.models.enums import ContactSort, ContactStatus
from app.repositories.base import BaseRepository, Document, decode_doc

_SEARCH_FIELDS = ("name", "company", "email", "designation", "source")

_SORTS: dict[ContactSort, dict[str, int]] = {
    # Contacts without a follow-up date sort last.
    ContactSort.FOLLOW_UP: {"_no_follow_up": 1, "next_follow_up": 1, "updated_at": -1},
    ContactSort.RECENT: {"updated_at": -1},
    ContactSort.NAME: {"name": 1},
}
_CASE_INSENSITIVE = {"locale": "en", "strength": 2}


class ContactRepository(BaseRepository):
    collection_name = "contacts"

    async def ensure_indexes(self) -> None:
        await self._col.create_index("next_follow_up")
        await self._col.create_index("status")
        await self._col.create_index([("updated_at", -1)])

    async def find(
        self,
        *,
        search: str | None = None,
        status: ContactStatus | None = None,
        has_follow_up: bool | None = None,
        follow_up_from: date | None = None,
        follow_up_to: date | None = None,
        sort: ContactSort = ContactSort.FOLLOW_UP,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[list[Document], int]:
        """Return one page of matching contacts plus the total match count."""
        query: Document = {}
        if search:
            pattern = {"$regex": re.escape(search), "$options": "i"}
            query["$or"] = [{field: pattern} for field in _SEARCH_FIELDS]
        if status:
            query["status"] = status.value

        follow_up: Document = {}
        if follow_up_from:
            follow_up["$gte"] = follow_up_from.isoformat()
        if follow_up_to:
            follow_up["$lte"] = follow_up_to.isoformat()
        if has_follow_up is False:
            query["next_follow_up"] = None  # null or missing
        elif follow_up:
            query["next_follow_up"] = follow_up
        elif has_follow_up:
            query["next_follow_up"] = {"$ne": None}

        pipeline = [
            {"$match": query},
            {"$addFields": {"_no_follow_up": {"$lte": ["$next_follow_up", None]}}},
            {"$sort": _SORTS[sort]},
            {"$skip": skip},
            {"$limit": limit},
            {"$unset": "_no_follow_up"},
        ]

        async def page() -> list[Document]:
            cursor = await self._col.aggregate(pipeline, collation=_CASE_INSENSITIVE)
            return [decode_doc(doc) async for doc in cursor]

        items, total = await asyncio.gather(page(), self._col.count_documents(query))
        return items, total

    async def count_by_status(self) -> dict[str, int]:
        cursor = await self._col.aggregate([{"$group": {"_id": "$status", "count": {"$sum": 1}}}])
        return {row["_id"]: row["count"] async for row in cursor}
