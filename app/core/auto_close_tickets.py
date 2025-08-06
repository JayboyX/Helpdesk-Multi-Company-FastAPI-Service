import os
import time
import logging
from datetime import datetime, timedelta

from app.clients.odoo_client import get_odoo_client
from app.clients.supabase_client import (
    check_ticket_status,
    store_message,
    get_last_order_index,
)
from app.clients.whatsapp_client import send_whatsapp_message
from app.core.track_activity import get_last_activity

# Defaults: 180s (3m) for both
AUTO_CLOSE_DELAY    = int(os.getenv("AUTO_CLOSE_DELAY_SECONDS",    180))
INACTIVITY_WINDOW   = int(os.getenv("INACTIVITY_WINDOW_SECONDS",   180))
MAX_OPEN_HOURS      = 23


def auto_close_tickets(ticket_id: int, ticket_number: str, company: str):
    """
    Wait AUTO_CLOSE_DELAY, then:
      - If ticket > MAX_OPEN_HOURS old, close.
      - Else if no activity > INACTIVITY_WINDOW, close.
      - Else if recent activity, re-check once after another delay.
    """
    try:
        logging.info(f"[{company}] [auto_close] Sleeping {AUTO_CLOSE_DELAY}s for #{ticket_number}")
        time.sleep(AUTO_CLOSE_DELAY)

        # 1) Skip if already closed in Supabase
        status = check_ticket_status(ticket_number, company)
        if status in ("Closed", "Resolved"):
            logging.info(f"[{company}] Ticket #{ticket_number} already {status}")
            return

        # 2) Fetch ticket info from Odoo (create_date + partner_id)
        uid, models, db, pwd = get_odoo_client(company)
        data = models.execute_kw(
            db, uid, pwd,
            "helpdesk.ticket", "read",
            [[ticket_id]],
            {"fields": ["create_date", "partner_id"]}
        )
        if not data:
            logging.warning(f"[{company}] Ticket ID {ticket_id} not found in Odoo")
            return

        created_dt = datetime.fromisoformat(data[0]["create_date"])
        partner_info = data[0].get("partner_id") or []
        now = datetime.utcnow()

        # 3a) Force-close if older than MAX_OPEN_HOURS
        if now - created_dt > timedelta(hours=MAX_OPEN_HOURS):
            _perform_close(ticket_id, ticket_number, company, models, db, uid, pwd,
                           partner_info, reason="Exceeded 23-hour limit")
            return

        # 3b) Check last customer activity
        last_iso = get_last_activity(ticket_id, company)
        if last_iso:
            last_dt = datetime.fromisoformat(last_iso)
            if now - last_dt < timedelta(seconds=INACTIVITY_WINDOW):
                logging.info(f"[{company}] Recent activity on #{ticket_number}; re-check after delay")
                time.sleep(AUTO_CLOSE_DELAY)
                # One more pass
                if check_ticket_status(ticket_number, company) in ("Closed", "Resolved"):
                    return
                last_iso2 = get_last_activity(ticket_id, company)
                if last_iso2 and datetime.fromisoformat(last_iso2) > last_dt:
                    logging.info(f"[{company}] New activity detected; abort auto-close for #{ticket_number}")
                    return
                _perform_close(ticket_id, ticket_number, company, models, db, uid, pwd,
                               partner_info, reason="No response within inactivity window")
                return

        # 3c) No recent activity → close
        _perform_close(ticket_id, ticket_number, company, models, db, uid, pwd,
                       partner_info, reason="No response within inactivity window")

    except Exception as e:
        logging.error(f"[{company}] Error in auto_close_tickets for #{ticket_number}: {e}")


def _perform_close(
    ticket_id: int,
    ticket_number: str,
    company: str,
    models,
    db: str,
    uid: int,
    pwd: str,
    partner_info: list,
    reason: str
):
    """
    Helper: close in Odoo, send WhatsApp notification, store it.
    """
    try:
        logging.info(f"[{company}] Auto-closing ticket #{ticket_number} ({reason})")

        # 1) Find Closed stage
        closed_stage = models.execute_kw(
            db, uid, pwd,
            "helpdesk.ticket.stage", "search",
            [[["name", "=", "Closed"]]],
            {"limit": 1}
        )[0]

        # 2) Write stage_id in Odoo
        models.execute_kw(
            db, uid, pwd,
            "helpdesk.ticket", "write",
            [[ticket_id], {"stage_id": closed_stage}]
        )

        # 3) Build WhatsApp close message
        close_msg = (
            f"✅ *{company} Helpdesk*\n\n"
            f"Your ticket *#{ticket_number}* has been closed due to inactivity.\n\n"
            f"_Reason_: {reason}.\n\n"
            "Thank you for reaching out.\n"
            "To open a new ticket, just send us a message anytime."
        )

        # 4) Get phone from partner_info
        if not partner_info:
            logging.warning(f"[{company}] No partner linked to ticket #{ticket_number}")
            return

        partner_id = partner_info[0]
        partner = models.execute_kw(
            db, uid, pwd,
            "res.partner", "read",
            [[partner_id]],
            {"fields": ["phone"]}
        )
        phone = partner[0].get("phone")
        if not phone:
            logging.warning(f"[{company}] Partner has no phone for ticket #{ticket_number}")
            return

        # 5) Send WhatsApp & store in Supabase
        if send_whatsapp_message(phone, close_msg, company):
            idx = get_last_order_index(ticket_id, company) + 1
            store_message(ticket_id, ticket_number, close_msg, "agent", idx, company)
            logging.info(f"[{company}] Sent auto-close notification to {phone}")

    except Exception as e:
        logging.error(f"[{company}] Error during perform_close for #{ticket_number}: {e}")
