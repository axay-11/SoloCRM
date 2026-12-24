from enum import StrEnum


class ContactStatus(StrEnum):
    NEW = "new"
    CONTACTED = "contacted"
    REPLIED = "replied"
    IN_TALKS = "in_talks"
    PROPOSAL_SENT = "proposal_sent"
    WON = "won"
    LOST = "lost"
    ON_HOLD = "on_hold"


class Channel(StrEnum):
    EMAIL = "email"
    LINKEDIN = "linkedin"
    CALL = "call"
    WHATSAPP = "whatsapp"
    MEETING = "meeting"
    UPWORK = "upwork"
    OTHER = "other"


class ResponseType(StrEnum):
    AWAITING = "awaiting"
    POSITIVE = "positive"
    NEUTRAL = "neutral"
    NEGATIVE = "negative"


class FollowUpFilter(StrEnum):
    OVERDUE = "overdue"
    TODAY = "today"
    UPCOMING = "upcoming"
    SCHEDULED = "scheduled"
    NONE = "none"


class ContactSort(StrEnum):
    FOLLOW_UP = "follow_up"
    RECENT = "recent"
    NAME = "name"


class Role(StrEnum):
    ADMIN = "admin"
    USER = "user"


class AuditAction(StrEnum):
    """What happened. The part before the dot is the category used for filtering."""

    LOGIN = "auth.login"
    LOGIN_FAILED = "auth.login_failed"
    LOGOUT = "auth.logout"
    PASSWORD_CHANGED = "auth.password_changed"
    USER_CREATED = "user.created"
    USER_UPDATED = "user.updated"
    CONTACT_CREATED = "contact.created"
    CONTACT_UPDATED = "contact.updated"
    CONTACT_DELETED = "contact.deleted"
    INTERACTION_CREATED = "interaction.created"
    INTERACTION_UPDATED = "interaction.updated"
    INTERACTION_DELETED = "interaction.deleted"


class AuditCategory(StrEnum):
    AUTH = "auth"
    USER = "user"
    CONTACT = "contact"
    INTERACTION = "interaction"
