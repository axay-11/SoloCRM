from app.repositories.base import BaseRepository, Document, decode_doc

_NEWEST_FIRST = [("contacted_on", -1), ("created_at", -1)]


class InteractionRepository(BaseRepository):
    collection_name = "interactions"

    async def ensure_indexes(self) -> None:
        await self._col.create_index([("contact_id", 1), *_NEWEST_FIRST])

    async def list_by_contact(self, contact_id: str) -> list[Document]:
        cursor = self._col.find({"contact_id": contact_id}).sort(_NEWEST_FIRST)
        return [decode_doc(doc) async for doc in cursor]

    async def latest_for_contact(self, contact_id: str) -> Document | None:
        return decode_doc(await self._col.find_one({"contact_id": contact_id}, sort=_NEWEST_FIRST))

    async def count_by_contact(self, contact_id: str) -> int:
        return await self._col.count_documents({"contact_id": contact_id})

    async def delete_by_contact(self, contact_id: str) -> int:
        result = await self._col.delete_many({"contact_id": contact_id})
        return result.deleted_count
