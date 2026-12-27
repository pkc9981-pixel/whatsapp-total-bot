import os
import re
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

INSTANCE_ID = os.getenv("ULTRAMSG_INSTANCE", "")
TOKEN = os.getenv("ULTRAMSG_TOKEN", "")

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
        return "Bot chal raha hai", 200

    data = request.get_json(silent=True) or {}
    msg_data = data.get("data") if isinstance(data.get("data"), dict) else data

    if msg_data.get("fromMe") is True:
        return jsonify({"ok": True}), 200

    body = str(msg_data.get("body") or "")
    sender = str(msg_data.get("from") or "")
    total, count = calculate_total(body)

    if count > 0 and sender and INSTANCE_ID and TOKEN:
        url = f"https://api.ultramsg.com/{INSTANCE_ID}/messages/chat"
        requests.post(
            url,
            data={"token": TOKEN, "to": sender, "body": f"Entries: {count}\nTotal: {total}"},
            timeout=15,
        )

    return jsonify({"ok": True, "count": count, "total": total}), 200
