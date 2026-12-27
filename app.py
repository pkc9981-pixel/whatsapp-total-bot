import os
import re
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

VERIFY_TOKEN = os.getenv("VERIFY_TOKEN", "my_verify_token")
WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN", "")
PHONE_NUMBER_ID = os.getenv("PHONE_NUMBER_ID", "")

PAIR_PATTERN = re.compile(r"^\s*[^=\r\n]+\s*=\s*(-?\d+(?:\.\d+)?)\s*$", re.MULTILINE)


def calculate_total(text: str):
    matches = PAIR_PATTERN.findall(text or "")
    values = [float(v) for v in matches]
    total = sum(values)
    if values and all(v.is_integer() for v in values):
        total = int(total)
    return total, len(values)


@app.route("/webhook", methods=["GET", "POST"])
def webhook():
    if request.method == "GET":
        mode = request.args.get("hub.mode")
        token = request.args.get("hub.verify_token")
        challenge = request.args.get("hub.challenge")
        if mode == "subscribe" and token == VERIFY_TOKEN:
            return challenge, 200
        return "Bot chal raha hai", 200

    data = request.get_json(silent=True) or {}
    try:
        entries = data.get("entry", [])
        for entry in entries:
            for change in entry.get("changes", []):
                value = change.get("value", {})
                messages = value.get("messages", [])
                for msg in messages:
                    if msg.get("type") != "text":
                        continue
                    sender = msg.get("from", "")
                    body = msg.get("text", {}).get("body", "")
                    total, count = calculate_total(body)
                    if count > 0 and sender and WHATSAPP_TOKEN and PHONE_NUMBER_ID:
                        url = f"https://graph.facebook.com/v21.0/{PHONE_NUMBER_ID}/messages"
                        headers = {
                            "Authorization": f"Bearer {WHATSAPP_TOKEN}",
                            "Content-Type": "application/json",
                        }
                        payload = {
                            "messaging_product": "whatsapp",
                            "to": sender,
                            "type": "text",
                            "text": {"body": f"Entries: {count}\nTotal: {total}"},
                        }
                        requests.post(url, headers=headers, json=payload, timeout=15)
    except Exception as e:
        print("Webhook error:", e)

    return jsonify({"status": "ok"}), 200
