import os
import time
import logging
from datetime import datetime, timedelta

from fastapi import APIRouter, Request, BackgroundTasks, HTTPException, Query
from fastapi.responses import PlainTextResponse, Response

from app.app_config import get_env_config
from app.clients.odoo_client import create_ticket, append_to_existing_ticket, find_open_ticket
from app.clients.whatsapp_client import send_whatsapp_message
from app.clients.supabase_client import (
    store_message,
    get_last_order_index,
)
from app.core.track_activity import track_activity
from app.core.auto_close_tickets import auto_close_tickets

router = APIRouter()
VERIFY_TOKEN = os.getenv("WHATSAPP_VERIFY_TOKEN", "myWhatsAppVerifyToken12345")


@router.get("/webhook", response_class=PlainTextResponse)
async def verify_webhook(
    hub_mode: str = Query(..., alias="hub.mode"),
    hub_challenge: str = Query(..., alias="hub.challenge"),
    hub_verify_token: str = Query(..., alias="hub.verify_token"),
):
    if hub_mode == "subscribe" and hub_verify_token == VERIFY_TOKEN:
        return Response(content=hub_challenge, media_type="text/plain")
    raise HTTPException(status_code=403, detail="Verification token mismatch")


@router.post("/webhook", response_class=PlainTextResponse)
async def receive_whatsapp(
    request: Request,
    background_tasks: BackgroundTasks,
    From: str = Query(None),
    Body: str = Query(None),
):
    try:
        company = request.query_params.get("company", "WiTaxi")
        logging.info(f"[{company}] Incoming webhook")

        content_type = request.headers.get("content-type", "")
        if "application/json" in content_type:
            payload = await request.json()
            for entry in payload.get("entry", []):
                for change in entry.get("changes", []):
                    for st in change.get("value", {}).get("statuses", []):
                        logging.info(f"[{company}] Status update: {st}")
                    for msg in change.get("value", {}).get("messages", []):
                        phone = msg.get("from")
                        text = msg.get("text", {}).get("body", "")
                        _process_message(phone, text, company, background_tasks)
        else:
            if From and Body:
                phone = From.replace("whatsapp:", "").strip()
                text = Body.strip()
                _process_message(phone, text, company, background_tasks)

        return PlainTextResponse("OK", status_code=200)

    except Exception as e:
        logging.error(f"[{company}] Webhook error: {e}")
        raise HTTPException(status_code=500, detail="Internal Server Error")


def _process_message(phone: str, message: str, company: str, background_tasks: BackgroundTasks):
    logging.info(f"[{company}] Message from {phone}: {message[:50]}...")
    config = get_env_config(company)

    def should_create_new_ticket():
        open_ticket = find_open_ticket(phone, company)
        if not open_ticket:
            return True
        created = open_ticket.get("create_date")
        if created:
            dt = datetime.strptime(created, "%Y-%m-%d %H:%M:%S")
            return datetime.now() - dt > timedelta(hours=24)
        return False

    def generate_welcome(ticket_number: str) -> str:
        return (
            "👋 Hello and welcome to WiTaxi Helpdesk!\n\n"
            f"Your ticket *#{ticket_number}* has been created.\n\n"
            "An agent will assist you shortly.\n\n"
            "Please provide us with a description of your issue.\n\n"
            "⏳ If there’s no response within 6 minutes, the ticket may close automatically."
        )

    def generate_ack(ticket_number: str) -> str:
        return (
            f"✅ *{company} Helpdesk*\n\n"
            f"Thank you for your message on ticket *#{ticket_number}*.\n"
            "An agent will review and get back to you shortly."
        )

    def send_with_retry(to: str, txt: str) -> bool:
        for _ in range(3):
            if send_whatsapp_message(to, txt, company):
                return True
            time.sleep(2)
        return False

    # New ticket
    if should_create_new_ticket():
        ticket_id, ticket_number, _ = create_ticket(phone, message, company)
        track_activity(ticket_id, company)

        # store only customer message
        store_message(ticket_id, ticket_number, message, "customer", 0, company)

        # send new welcome text
        send_with_retry(phone, generate_welcome(ticket_number))

        # schedule auto-close
        background_tasks.add_task(auto_close_tickets, ticket_id, ticket_number, company)
        logging.info(f"[{company}] Created ticket #{ticket_number}")

    # Follow-up
    else:
        ticket = find_open_ticket(phone, company)
        ticket_id = ticket["id"]
        ticket_number = ticket["number"]

        append_to_existing_ticket(ticket_id, message, company)
        track_activity(ticket_id, company)

        idx = get_last_order_index(ticket_id, company) + 1

        # store only customer follow-up
        store_message(ticket_id, ticket_number, message, "customer", idx, company)

        # send acknowledgment only on first follow-up
        if idx == 1:
            send_with_retry(phone, generate_ack(ticket_number))

        # schedule auto-close
        background_tasks.add_task(auto_close_tickets, ticket_id, ticket_number, company)
        logging.info(f"[{company}] Appended follow-up to ticket #{ticket_number}")
