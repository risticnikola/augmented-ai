import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Any, Dict, Optional
from config.settings import settings
from utils.logger import get_logger

logger = get_logger(__name__)


def send_email_smtp(
    to_email: str,
    subject: str,
    body: str,
    from_name: Optional[str] = None,
) -> Dict[str, Any]:
    """Send a personalized email via SMTP."""
    from_name = from_name or settings.smtp_from_name
    from_address = f"{from_name} <{settings.smtp_from_email}>"

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = from_address
    msg["To"] = to_email
    msg.attach(MIMEText(body, "plain"))

    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as smtp:
            smtp.ehlo()
            smtp.starttls()
            smtp.ehlo()  # re-issue after TLS upgrade per RFC 3207
            smtp.login(
                settings.smtp_username.get_secret_value(),
                settings.smtp_password.get_secret_value(),
            )
            smtp.sendmail(settings.smtp_from_email, to_email, msg.as_string())

        logger.info(f"Email sent to {to_email}: '{subject}'")
        return {"success": True, "to_email": to_email, "subject": subject}

    except Exception as e:
        logger.error(f"Failed to send email to {to_email}: {e}")
        return {"success": False, "to_email": to_email, "error": str(e)}
