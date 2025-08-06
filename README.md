# Multi-Company WhatsApp Helpdesk (FastAPI + Odoo + Supabase)

This project provides a modular, multi-tenant helpdesk backend for companies like WiTaxi, MyTaxi, etc. It integrates:

- WhatsApp via Twilio
- Odoo Helpdesk
- Supabase for thread message tracking
- FastAPI for API and webhook handling

---

## 📁 Folder Structure

``

app/

├── main.py                     # FastAPI entrypoint

├── app_config.py              # Loads per-company .env

├── api/

│   └── webhook.py             # WhatsApp webhook handler

├── clients/

│   ├── odoo_client.py

│   ├── supabase_client.py

│   └── whatsapp_client.py

├── core/

│   ├── auto_close_tickets.py

│   ├── track_activity.py

│   └── odoo_utils.py

logs/

└── activity/              # Auto-generated per company

.env.witaxi                    # Per-company environment files

.env.mytaxi

README.md

Dockerfile

requirements.txt

``

---

## 🚀 Features

- 🧠 Auto-assign agents and stage tickets in Odoo
- 💬 Handles WhatsApp messages & follow-ups via Twilio
- 🕓 Auto-close idle tickets after 5 minutes
- 🧾 Tracks conversations in Supabase
- 🧩 Supports unlimited companies via `.env.{company}` and `/webhook/{company}`

---

## 🏗️ Setup

1. Clone this repo:

```bash
git clone https://github.com/your-org/helpdesk-backend.git
cd helpdesk-backend
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Add your company-specific `.env` file (e.g. `.env.witaxi`):

```env
COMPANY_NAME=WiTaxi
HELPDESK_EMAIL=support@witaxi.co.za
SUPABASE_URL=https://xyz.supabase.co
SUPABASE_ROLE_KEY=your-supabase-role-key
ODOO_URL=http://your-odoo-instance
ODOO_DB=odoo_db
ODOO_USER=admin@witaxi
ODOO_PASS=odoo123
TWILIO_ACCOUNT_SID=ACxxxx
TWILIO_AUTH_TOKEN=xxxx
TWILIO_WHATSAPP_NUMBER=+27774927389
```

4. Run the server:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 10000
```

---

## 🧪 Webhook Usage

Each company uses its own endpoint:

```
POST /webhook/witaxi
POST /webhook/mytaxi
```

---

## 🛠️ Deployment

### Option 1: EC2 / Linux VPS

```bash
screen -S helpdesk
uvicorn app.main:app --host 0.0.0.0 --port 10000
```

### Option 2: Docker

```bash
docker build -t helpdesk .
docker run -p 10000:10000 helpdesk
```

---

## 📌 To Do

* Admin dashboard for managing tickets
* WebSocket interface for agents
* Multi-channel support (email, chat)

---

## 🧑‍💻 Author

Justice Langene

Intermediate Data Systems (Pty) Ltd

