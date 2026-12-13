"""Monitoring: Telegram messages (optional, enabled with env variables).

TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID  ->  create a bot with @BotFather.
"""
import os

import requests


def send_telegram(text):
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat:
        print("[notify] Telegram not configured (set TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID)")
        return False
    r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                      data={"chat_id": chat, "text": text[:4000]}, timeout=30)
    print("[notify] telegram status", r.status_code)
    return r.ok
