import os
import logging
from supabase import create_client, Client

from app.app_config import get_env_config
from app.core.odoo_utils import get_company_id

clients: dict[str, Client] = {}


def get_supabase_client(company: str) -> Client:
    """
    Return or initialize a Supabase client for the given company.
    """
    if company in clients:
        return clients[company]

    cfg = get_env_config(company)
    client = create_client(cfg["SUPABASE_URL"], cfg["SUPABASE_ROLE_KEY"])
    clients[company] = client
    logging.info(f"[{company}] Supabase client initialized")
    return client


def store_message(
    ticket_id: int,
    ticket_number: str,
    message: str,
    sender_type: str,
    order_index: int,
    company: str,
):
    """
    Insert a row into thread_messages with minimal text.
    """
    try:
        supabase = get_supabase_client(company)
        company_id = get_company_id(company)
        supabase.table("thread_messages").insert({
            "ticket_id": ticket_id,
            "ticket_number": ticket_number,
            "company_id": company_id,
            "sender_type": sender_type,
            "message": message,
            "order_index": order_index,
        }).execute()
        logging.info(f"[{company}] Stored [{sender_type}] idx={order_index}: {message!r}")
    except Exception as e:
        logging.error(f"[{company}] Failed to store message: {e}")


def get_last_order_index(ticket_id: int, company: str) -> int:
    """
    Return the highest order_index for this ticket, or -1 if none yet.
    """
    try:
        supabase = get_supabase_client(company)
        res = supabase.table("thread_messages") \
            .select("order_index") \
            .eq("ticket_id", ticket_id) \
            .order("order_index", desc=True) \
            .limit(1) \
            .execute()
        if res.data:
            return int(res.data[0]["order_index"])
        return -1
    except Exception as e:
        logging.error(f"[{company}] Error fetching last order_index: {e}")
        return -1


def has_received_acknowledgment(ticket_id: int, company: str) -> bool:
    """
    Return True if we've already sent our "thank you" acknowledgment
    (by looking for that full ack text).
    """
    try:
        supabase = get_supabase_client(company)
        res = supabase.table("thread_messages") \
            .select("message") \
            .eq("ticket_id", ticket_id) \
            .eq("sender_type", "agent") \
            .ilike("message", "%Thank you for your message on ticket%") \
            .limit(1) \
            .execute()
        return bool(res.data)
    except Exception as e:
        logging.error(f"[{company}] Error checking ack: {e}")
        return False


def check_ticket_status(ticket_number: str, company: str) -> str | None:
    """
    Return the current status of a ticket.
    """
    try:
        supabase = get_supabase_client(company)
        res = supabase.table("WiTaxi_Tickets") \
            .select("status") \
            .eq("ticket_number", ticket_number) \
            .limit(1) \
            .execute()
        return res.data[0]["status"] if res.data else None
    except Exception as e:
        logging.error(f"[{company}] Error checking ticket status: {e}")
        return None


def get_ticket_messages(ticket_id: int, company: str) -> list[dict]:
    """
    Fetch all stored thread_messages for a ticket.
    """
    try:
        supabase = get_supabase_client(company)
        res = supabase.table("thread_messages") \
            .select("*") \
            .eq("ticket_id", ticket_id) \
            .order("order_index", asc=True) \
            .execute()
        return res.data
    except Exception as e:
        logging.error(f"[{company}] Error fetching ticket messages: {e}")
        return []
