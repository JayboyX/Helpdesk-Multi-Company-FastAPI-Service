import os
from fastapi import FastAPI
import logging

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

from app.api import webhook

app = FastAPI()

@app.get("/")
def root():
    return {"message": "WiTaxiHelpdesk backend running"}

@app.get("/health")
def health_check():
    return {"status": "healthy"}

# Register the webhook routes
app.include_router(webhook.router)
