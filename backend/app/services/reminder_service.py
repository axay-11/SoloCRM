import asyncio
import logging
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from app.core.config import Settings
from app.core.email import send_email
from app.repositories.contact_repository import ContactRepository
from app.repositories.reminder_repository import ReminderRepository

logger = logging.getLogger("uvicorn.error")

_CHECK_EVERY_SECONDS = 10 * 60
_MAX_PER_EMAIL = 1000


def compose(contacts: list[dict], due_on: date, app_url: str | None) -> tuple[str, str]:
    """The subject and text of one email covering every contact due that day."""
    day = f"{due_on:%a} {due_on.day} {due_on:%b}"
    count = len(contacts)
    subject = f"{count} follow-up{'' if count == 1 else 's'} due tomorrow ({day})"
    blocks = []
    for contact in contacts:
        title = " - ".join(filter(None, [contact["name"], contact.get("company")]))
        lines = [title]
        for label, field in (
            ("Phone", "phone"), ("Email", "email"),
            ("Last contacted", "last_contacted_on"), ("They said", "last_response"),
            ("Notes", "notes"),
        ):
            if contact.get(field):
                lines.append(f"  {label}: {contact[field]}")
        if app_url:
            lines.append(f"  {app_url.rstrip('/')}/#/contacts/{contact['id']}")
        blocks.append("\n".join(lines))
    return subject, f"Follow up on {day}:\n\n" + "\n\n".join(blocks) + "\n"


class ReminderService:
    def __init__(
        self, contacts: ContactRepository, reminders: ReminderRepository, settings: Settings
    ) -> None:
        self._contacts = contacts
        self._reminders = reminders
        self._settings = settings

    async def send_due(self, now: datetime | None = None) -> int:
        """Email tomorrow's follow-ups that were not emailed yet. Returns how many."""
        zone = ZoneInfo(self._settings.reminder_timezone)
        local = (now or datetime.now(timezone.utc)).astimezone(zone)
        if local.hour < self._settings.reminder_hour:
            return 0
        due_on = local.date() + timedelta(days=1)
        contacts, _ = await self._contacts.find(
            follow_up_from=due_on, follow_up_to=due_on, limit=_MAX_PER_EMAIL
        )
        claimed = [(await self._reminders.claim(c["id"], due_on), c) for c in contacts]
        claimed = [(claim, contact) for claim, contact in claimed if claim]
        if not claimed:
            return 0
        subject, body = compose([c for _, c in claimed], due_on, self._settings.app_url)
        try:
            await asyncio.to_thread(send_email, self._settings, subject, body)
        except Exception:
            for claim, _ in claimed:  # try again on the next check
                await self._reminders.delete(claim)
            raise
        return len(claimed)

    async def run_forever(self) -> None:
        while True:
            try:
                sent = await self.send_due()
                if sent:
                    logger.info("Reminder email sent for %d follow-up(s)", sent)
            except Exception:
                logger.exception("Reminder email failed; will retry")
            await asyncio.sleep(_CHECK_EVERY_SECONDS)
