
import os
import smtplib
from pathlib import Path
from email.message import EmailMessage
from email.utils import formataddr

from dotenv import load_dotenv


# Load backend/.env
BACKEND_ENV = Path(__file__).resolve().parent / ".env"
load_dotenv(BACKEND_ENV, override=True)


def send_sos_email(
    recipient: str,
    subject: str,
    body: str
) -> str:

    # Read SMTP configuration
    sender = os.getenv("SMTP_EMAIL", "").strip()
    app_password = os.getenv("SMTP_APP_PASSWORD", "").strip()
    recipient = recipient.strip() if recipient else ""

    # Remove spaces from Gmail App Password
    app_password = app_password.replace(" ", "")

    # Check configuration
    if not sender or not app_password or not recipient:
        print("SOS email error: SMTP configuration is incomplete.")
        return "not_configured"

    # Prepare email
    email = EmailMessage()
    email["From"] = sender
    email["To"] = recipient
    email["Subject"] = subject
    email.set_content(body)

    try:
        print(f"Connecting to Gmail SMTP for SOS alert...")

        # Gmail SMTP over SSL
        with smtplib.SMTP_SSL(
            "smtp.gmail.com",
            465,
            timeout=30
        ) as server:

            server.login(sender, app_password)
            server.send_message(email)

        print(f"SOS email successfully sent to {recipient}")
        return "sent"

    except smtplib.SMTPAuthenticationError as exc:
        print(f"SOS email authentication failed: {exc}")
        return "failed"

    except smtplib.SMTPException as exc:
        print(f"SOS SMTP error: {exc}")
        return "failed"

    except Exception as exc:
        print(f"SOS email sending failed: {exc}")
        return "failed"
