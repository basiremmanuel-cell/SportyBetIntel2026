
import os
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
OWNER_CHAT_ID = os.getenv("OWNER_CHAT_ID", "")
TELEGRAM_API = f"https://api.telegram.org/bot{BOT_TOKEN}"

def send_message(chat_id, message):
    requests.post(
        f"{TELEGRAM_API}/sendMessage",
        json={"chat_id": chat_id, "text": message},
        timeout=15
    )

@app.route("/", methods=["GET"])
def home():
    return "SPORTY WHALE is running!"

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "running"})

@app.route("/webhook", methods=["POST"])
def webhook():
    update = request.get_json(silent=True) or {}
    msg = update.get("message", {})
    chat = msg.get("chat", {})
    chat_id = str(chat.get("id", ""))
    command = msg.get("text", "").strip().lower()

    if not chat_id:
        return "OK"

    if OWNER_CHAT_ID and chat_id != OWNER_CHAT_ID:
        return "OK"

    if command.startswith("/start"):
        reply = (
            "🐋 Welcome to SPORTY WHALE!\n\n"
            "Your personal football assistant.\n\n"
            "/today - Today's selections\n"
            "/tips - Available tips\n"
            "/results - Recorded results\n"
            "/help - Help"
        )
    elif command.startswith("/today") or command.startswith("/tips"):
        reply = (
            "🐋 SPORTY WHALE\n\n"
            "No verified selections have been added yet.\n"
            "This basic version does not generate automatic predictions."
        )
    elif command.startswith("/results"):
        reply = "No match results have been recorded yet."
    elif command.startswith("/help"):
        reply = "Use /start, /today, /tips or /results."
    else:
        reply = "Unknown command. Send /help to see available commands."

    send_message(chat_id, reply)
    return "OK"

if BOT_TOKEN and os.getenv("RENDER_EXTERNAL_URL"):
    try:
        webhook_url = os.getenv("RENDER_EXTERNAL_URL").rstrip("/") + "/webhook"
        requests.post(
            f"{TELEGRAM_API}/setWebhook",
            json={"url": webhook_url},
            timeout=20
        )
    except requests.RequestException:
        pass
if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 10000))
    )
