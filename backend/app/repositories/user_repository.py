from app.repositories.base import BaseRepository, Document, decode_doc


class UserRepository(BaseRepository):
    collection_name = "users"

    async def ensure_indexes(self) -> None:
        await self._col.create_index("username", unique=True)

    async def get_by_username(self, username: str) -> Document | None:
        return decode_doc(await self._col.find_one({"username": username}))

    async def list_all(self) -> list[Document]:
        cursor = self._col.find().sort("created_at", 1)
        return [decode_doc(doc) async for doc in cursor]
