from datetime import date

from pymongo.errors import DuplicateKeyError

from app.repositories.base import BaseRepository

_KEEP_SECONDS = 90 * 86_400


class ReminderRepository(BaseRepository):
    """Remembers which reminders were emailed, so each one goes out only once."""

    collection_name = "reminders"

    async def ensure_indexes(self) -> None:
        await self._col.create_index([("contact_id", 1), ("due_on", 1)], unique=True)
        await self._col.create_index("created_at", expireAfterSeconds=_KEEP_SECONDS)

    async def claim(self, contact_id: str, due_on: date) -> str | None:
        """Reserve a reminder. Returns its id, or None if it was already handled."""
        try:
            doc = await self.insert({"contact_id": contact_id, "due_on": due_on})
        except DuplicateKeyError:
            return None
        return doc["id"]
