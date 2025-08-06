# app/clients/odoo_client.py

from datetime import datetime, timedelta
from app.core.odoo_utils import (
    get_odoo_client,
    get_company_id,
    get_stage_id,
    get_user_id_by_name
)
from app.clients.whatsapp_client import send_whatsapp_message, format_whatsapp_message
from app.clients.supabase_client import store_message, get_last_order_index

def get_or_create_partner(phone: str, company: str):
    uid, models, db, password = get_odoo_client(company)
    result = models.execute_kw(
        db, uid, password,
        'res.partner', 'search_read',
        [[['phone', '=', phone]]],
        {'fields': ['id'], 'limit': 1}
    )
    if result:
        return result[0]['id']
    
    partner_id = models.execute_kw(
        db, uid, password,
        'res.partner', 'create',
        [{
            'name': phone,
            'phone': phone,
            'company_id': get_company_id(company)
        }]
    )
    return partner_id

def create_ticket(phone, message, company):
    uid, models, db, password = get_odoo_client(company)
    partner_id = get_or_create_partner(phone, company)
    stage_id = get_stage_id('New', company) or 1
    agent_id = get_user_id_by_name("Justice Langene", company)

    data = {
        'name': f"WhatsApp: {phone}",
        'description': f"Customer message: {message}",
        'partner_id': partner_id,
        'company_id': get_company_id(company),
        'stage_id': stage_id,
    }
    if agent_id:
        data['user_id'] = agent_id

    ticket_id = models.execute_kw(
        db, uid, password,
        'helpdesk.ticket', 'create',
        [data]
    )

    read_result = models.execute_kw(
        db, uid, password,
        'helpdesk.ticket', 'read',
        [[ticket_id], ['number']]
    )
    ticket_number = read_result[0].get("number", f"HT{ticket_id:05d}")
    return ticket_id, ticket_number, "Justice Langene" if agent_id else None

def append_to_existing_ticket(ticket_id, message, company):
    uid, models, db, password = get_odoo_client(company)
    result = models.execute_kw(
        db, uid, password,
        'helpdesk.ticket', 'read',
        [[ticket_id], ['description']]
    )
    current_desc = result[0].get("description", "")
    new_desc = f"{current_desc}\n\nCustomer follow-up: {message}"

    models.execute_kw(
        db, uid, password,
        'helpdesk.ticket', 'write',
        [[ticket_id], {'description': new_desc}]
    )

def find_open_ticket(phone, company):
    uid, models, db, password = get_odoo_client(company)
    partner_id = get_or_create_partner(phone, company)
    time_threshold = (datetime.now() - timedelta(hours=24)).strftime('%Y-%m-%d %H:%M:%S')

    closed_stage_ids = []
    for stage in ['Closed', 'Cancelled']:
        sid = get_stage_id(stage, company)
        if sid:
            closed_stage_ids.append(sid)

    domain = [
        ['partner_id', '=', partner_id],
        ['create_date', '>=', time_threshold]
    ]
    if closed_stage_ids:
        domain.append(['stage_id', 'not in', closed_stage_ids])

    result = models.execute_kw(
        db, uid, password,
        'helpdesk.ticket', 'search_read',
        [domain],
        {'fields': ['id', 'number', 'stage_id', 'user_id', 'create_date'], 'limit': 1, 'order': 'create_date desc'}
    )
    return result[0] if result else None
