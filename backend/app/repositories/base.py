from datetime import date, datetime, timezone
from enum import Enum
from typing import Any

from bson import ObjectId
from pymongo import ReturnDocument
from pymongo.asynchronous.database import AsyncDatabase

Document = dict[str, Any]


def encode(value: Any) -> Any:
    """Convert Python values BSON can't store natively.

    Calendar dates are stored as ISO strings ('YYYY-MM-DD'): they sort and
    range-compare correctly and carry no timezone ambiguity.
    """
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, date) and not isinstance(value, datetime):
        return value.isoformat()
    return value


def encode_doc(fields: Document) -> Document:
    return {key: encode(value) for key, value in fields.items()}


def decode_doc(doc: Document | None) -> Document | None:
    if doc is not None:
        doc["id"] = str(doc.pop("_id"))
    return doc


def to_object_id(value: str) -> ObjectId | None:
    return ObjectId(value) if ObjectId.is_valid(value) else None


class BaseRepository:
    """Generic CRUD over one MongoDB collection. Returns plain dicts with a string `id`."""

    collection_name: str

    def __init__(self, db: AsyncDatabase) -> None:
        self._col = db[self.collection_name]

    async def get(self, doc_id: str) -> Document | None:
        oid = to_object_id(doc_id)
        if oid is None:
            return None
        return decode_doc(await self._col.find_one({"_id": oid}))

    async def insert(self, fields: Document) -> Document:
        now = datetime.now(timezone.utc)
        doc = {**encode_doc(fields), "created_at": now, "updated_at": now}
        await self._col.insert_one(doc)
        return decode_doc(doc)

    async def update(self, doc_id: str, fields: Document) -> Document | None:
        oid = to_object_id(doc_id)
        if oid is None:
            return None
        changes = {**encode_doc(fields), "updated_at": datetime.now(timezone.utc)}
        doc = await self._col.find_one_and_update(
            {"_id": oid}, {"$set": changes}, return_document=ReturnDocument.AFTER
        )
        return decode_doc(doc)

    async def delete(self, doc_id: str) -> bool:
        oid = to_object_id(doc_id)
        if oid is None:
            return False
        result = await self._col.delete_one({"_id": oid})
        return result.deleted_count == 1
