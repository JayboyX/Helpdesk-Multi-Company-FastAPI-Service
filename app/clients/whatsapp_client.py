# app/clients/whatsapp_client.py

import os
import logging
import requests
from app.app_config import get_env_config

clients = {}

def get_whatsapp_client(company: str):
    if company in clients:
        return clients[company]

    config = get_env_config(company)
    clients[company] = {
        "access_token": config["WHATSAPP_ACCESS_TOKEN"],
        "phone_number_id": config["WHATSAPP_PHONE_NUMBER_ID"]
    }
    logging.info(f"[{company}] WhatsApp client initialized")
    return clients[company]

def send_whatsapp_message(to: str, message: str, company: str):
    client = get_whatsapp_client(company)
    url = f"https://graph.facebook.com/v18.0/{client['phone_number_id']}/messages"
    headers = {
        "Authorization": f"Bearer {client['access_token']}",
        "Content-Type": "application/json"
    }
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": to,
        "type": "text",
        "text": {"body": message}
    }

    try:
        response = requests.post(url, json=payload, headers=headers)
        response.raise_for_status()
        logging.info(f"[{company}] Sent WhatsApp message to {to}. Response: {response.json()}")
        return True
    except Exception as e:
        logging.error(f"[{company}] Error sending WhatsApp message: {str(e)}")
        return False

def format_whatsapp_message(ticket_number: str, message: str, company: str, is_close=False):
    header = f"✅ *{company} Helpdesk – Ticket #{ticket_number}*\n\n"
    
    if is_close:
        return (
            f"{header}{message}\n\n"
            f"✅ Thank you for contacting *{company} Helpdesk*.\n\n"
            f"To open a new ticket, simply send us a new message anytime."
        )

    return (
        f"{header}{message}\n\n"
        f"🔁 Reply to this message to continue your support conversation."
    )