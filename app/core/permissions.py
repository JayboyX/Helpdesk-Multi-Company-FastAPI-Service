# app/core/permissions.py

import os
from app.app_config import get_env_config

def get_allowed_agent_emails(company: str):
    config = get_env_config(company)
    raw = config.get("ALLOWED_AGENT_EMAILS", "")
    return [email.strip().lower() for email in raw.split(",") if email.strip()]
