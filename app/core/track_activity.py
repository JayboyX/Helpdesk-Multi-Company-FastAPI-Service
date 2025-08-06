# app/core/track_activity.py

import os
import logging
import csv
from datetime import datetime, timedelta

BASE_PATH = os.path.join(os.getcwd(), 'logs')

def _get_activity_file(company: str):
    return os.path.join(BASE_PATH, f'{company.lower()}_activity.log')

def track_activity(ticket_id: int, company: str):
    try:
        now = datetime.utcnow().isoformat()
        path = _get_activity_file(company)
        with open(path, 'a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([ticket_id, now])
        logging.debug(f"[{company}] Tracked activity for #{ticket_id}")
    except Exception as e:
        logging.error(f"[{company}] Error tracking activity: {str(e)}")

def get_last_activity(ticket_id: int, company: str):
    try:
        path = _get_activity_file(company)
        if not os.path.exists(path):
            return None
        last = None
        with open(path, 'r') as f:
            reader = csv.reader(f)
            for row in reader:
                if len(row) == 2 and row[0] == str(ticket_id):
                    last = row[1]
        return last
    except Exception as e:
        logging.error(f"[{company}] Error getting last activity: {str(e)}")
        return None

def cleanup_old_activities(company: str, days=30):
    try:
        path = _get_activity_file(company)
        if not os.path.exists(path):
            return

        cutoff = datetime.utcnow() - timedelta(days=days)
        activities = []

        with open(path, 'r') as f:
            reader = csv.reader(f)
            activities = [row for row in reader if len(row) == 2 and row[1] >= cutoff.isoformat()]

        with open(path, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerows(activities)

        logging.info(f"[{company}] Cleaned up old activity logs")
    except Exception as e:
        logging.error(f"[{company}] Error cleaning up activities: {str(e)}")
