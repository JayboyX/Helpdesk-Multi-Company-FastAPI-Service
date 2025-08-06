# app/core/odoo_utils.py

import logging
import xmlrpc.client
from app.app_config import get_env_config

_clients = {}

def get_odoo_client(company: str):
    if company in _clients:
        return _clients[company]

    config = get_env_config(company)
    url = config["ODOO_URL"]
    db = config["ODOO_DB"]
    user = config["ODOO_USER"]
    password = config["ODOO_PASS"]

    common = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common")
    uid = common.authenticate(db, user, password, {})
    models = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object")

    _clients[company] = (uid, models, db, password)
    return uid, models, db, password

def get_company_id(company: str):
    uid, models, db, password = get_odoo_client(company)
    result = models.execute_kw(
        db, uid, password,
        'res.company', 'search_read',
        [[['name', '=', company]]],
        {'fields': ['id'], 'limit': 1}
    )
    return result[0]['id'] if result else None

def get_stage_id(stage_name: str, company: str):
    try:
        uid, models, db, password = get_odoo_client(company)
        result = models.execute_kw(
            db, uid, password,
            'helpdesk.ticket.stage', 'search_read',
            [[['name', '=', stage_name]]],
            {'fields': ['id'], 'limit': 1}
        )
        return result[0]['id'] if result else None
    except Exception as e:
        logging.error(f"[{company}] Error getting stage ID '{stage_name}': {str(e)}")
        return None

def get_user_id_by_name(name: str, company: str):
    try:
        uid, models, db, password = get_odoo_client(company)
        result = models.execute_kw(
            db, uid, password,
            'res.users', 'search_read',
            [[['name', '=', name]]],
            {'fields': ['id'], 'limit': 1}
        )
        return result[0]['id'] if result else None
    except Exception as e:
        logging.error(f"[{company}] Error getting user ID for '{name}': {str(e)}")
        return None
