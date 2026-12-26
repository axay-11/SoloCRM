import smtplib
import ssl
from email.message import EmailMessage

from app.core.config import Settings


def send_email(settings: Settings, subject: str, body: str) -> None:
    """Send a plain-text email to the reminder recipients. Blocking: call it in a thread."""
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = settings.reminder_from
    message["To"] = ", ".join(settings.reminder_recipients)
    message.set_content(body)

    context = ssl.create_default_context()
    host, port = settings.smtp_host, settings.smtp_port
    if port == 465:
        smtp = smtplib.SMTP_SSL(host, port, timeout=20, context=context)
    else:
        smtp = smtplib.SMTP(host, port, timeout=20)
    with smtp:
        if port != 465:
            smtp.starttls(context=context)
        if settings.smtp_username:
            smtp.login(settings.smtp_username, settings.smtp_password or "")
        smtp.send_message(message)
