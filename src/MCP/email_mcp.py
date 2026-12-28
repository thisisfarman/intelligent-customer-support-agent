
import os
import ssl
import smtplib
import uuid
import hashlib

from pathlib import Path
from datetime import datetime, timezone
from email.message import EmailMessage
from email.utils import parseaddr, make_msgid

from dotenv import load_dotenv
from mcp.server import MCPServer
from src.database.config import supabase


BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")

SMTP_HOST = os.getenv("SMTP_HOST")
SMTP_PORT = int(os.getenv("SMTP_PORT", "465"))
SMTP_EMAIL = os.getenv("SMTP_EMAIL")
SMTP_APP_PASSWORD = os.getenv("SMTP_APP_PASSWORD")

mcp = MCPServer("Company Email MCP Server")


def validate_email(email: str):
    if not email or len(email) > 254:
        raise ValueError("Invalid email address")

    _, parsed_email = parseaddr(email)

    if parsed_email != email or "@" not in parsed_email:
        raise ValueError("Invalid email address")


def calculate_content_hash(recipient, subject, body):
    content = f"{recipient}\n{subject}\n{body}"
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


@mcp.tool()
def create_email_draft(
    recipient: str,
    subject: str,
    body: str
) -> dict:

    try:
        validate_email(recipient)

        if not subject or not subject.strip():
            return {"error": "Empty subject"}

        if not body or not body.strip():
            return {"error": "Empty body"}

        draft_id = str(uuid.uuid4())

        content_hash = calculate_content_hash(
            recipient,
            subject,
            body
        )

        supabase.table("email_logs").insert({
            "id": draft_id,
            "recipient": recipient,
            "subject": subject,
            "body": body,
            "status": "draft",
            "approval_status": "pending",
            "content_hash": content_hash
        }).execute()

        return {
            "draft_id": draft_id,
            "recipient": recipient,
            "subject": subject,
            "body": body,
            "content_hash": content_hash,
            "status": "draft",
            "approval_status": "pending",
            "message": "Draft created successfully"
        }

    except Exception as error:
        print("EMAIL DRAFT ERROR:", repr(error), flush=True)
        return {"error": str(error)}


@mcp.tool()
def get_email_draft(draft_id: str) -> dict:

    response = (
        supabase.table("email_logs")
        .select(
            "id, recipient, subject, body, status, "
            "approval_status, content_hash"
        )
        .eq("id", draft_id)
        .limit(1)
        .execute()
    )

    if not response.data:
        return {"error": "Email draft not found"}

    return response.data[0]


@mcp.tool()
def send_email(draft_id: str) -> dict:

    response = (
        supabase.table("email_logs")
        .select("*")
        .eq("id", draft_id)
        .limit(1)
        .execute()
    )

    if not response.data:
        return {"error": "Email draft not found"}

    draft = response.data[0]

    if draft["approval_status"] != "approved":
        return {"error": "Human approval is required"}

    if not draft.get("approved_by") or not draft.get("approved_at"):
        return {"error": "Invalid approval record"}

    if draft["status"] != "draft":
        return {
            "error": f"Cannot send email with status: {draft['status']}"
        }

    current_hash = calculate_content_hash(
        draft["recipient"],
        draft["subject"],
        draft["body"]
    )

    if current_hash != draft["content_hash"]:
        return {"error": "Email content changed after approval"}

    if not all([
        SMTP_HOST,
        SMTP_EMAIL,
        SMTP_APP_PASSWORD
    ]):
        return {"error": "SMTP configuration is incomplete"}

    validate_email(draft["recipient"])

    claimed = (
        supabase.table("email_logs")
        .update({"status": "sending"})
        .eq("id", draft_id)
        .eq("status", "draft")
        .eq("approval_status", "approved")
        .eq("content_hash", current_hash)
        .select("id")
        .execute()
    )

    if not claimed.data:
        return {"error": "Draft already claimed or approval changed"}

    message_id = make_msgid()
    email_message = EmailMessage()

    email_message["From"] = SMTP_EMAIL
    email_message["To"] = draft["recipient"]
    email_message["Subject"] = draft["subject"]
    email_message["Message-ID"] = message_id

    email_message.set_content(draft["body"])

    try:
        context = ssl.create_default_context()

        with smtplib.SMTP_SSL(
            SMTP_HOST,
            SMTP_PORT,
            context=context,
            timeout=20
        ) as server:

            server.login(
                SMTP_EMAIL,
                SMTP_APP_PASSWORD
            )

            server.send_message(email_message)

        supabase.table("email_logs").update({
            "status": "sent",
            "provider_message_id": message_id,
            "sent_at": datetime.now(timezone.utc).isoformat()
        }).eq("id", draft_id).eq("status", "sending").execute()

        return {
            "draft_id": draft_id,
            "status": "sent",
            "message_id": message_id
        }

    except Exception as error:

        supabase.table("email_logs").update({
            "status": "failed",
            "error_message": str(error)[:500]
        }).eq("id", draft_id).eq("status", "sending").execute()

        return {
            "draft_id": draft_id,
            "status": "failed",
            "error": str(error)
        }


@mcp.tool()
def get_email_status(draft_id: str) -> dict:

    response = (
        supabase.table("email_logs")
        .select(
            "id, recipient, subject, status, approval_status, "
            "approved_by, approved_at, reviewed_by, reviewed_at, "
            "provider_message_id, created_at, sent_at"
        )
        .eq("id", draft_id)
        .limit(1)
        .execute()
    )

    if not response.data:
        return {"error": "Email record not found"}

    return response.data[0]


if __name__ == "__main__":
    mcp.run()
