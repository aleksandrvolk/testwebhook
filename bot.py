import json
import os
import sys
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib import error, parse, request


BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "").strip()
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "8080"))


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def log(message: str) -> None:
    print(f"[{utc_now()}] {message}", flush=True)


def telegram_api(method: str, payload: dict) -> tuple[bool, str]:
    if not BOT_TOKEN:
        return False, "BOT_TOKEN is empty, Telegram call skipped."

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/{method}"
    data = json.dumps(payload).encode("utf-8")
    req = request.Request(
        url=url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with request.urlopen(req, timeout=10) as response:
            body = response.read().decode("utf-8", errors="replace")
            return True, body
    except error.URLError as exc:
        return False, str(exc)


def extract_chat_data(update: dict) -> tuple[int | None, str | None]:
    message = update.get("message") or update.get("edited_message") or {}
    chat = message.get("chat") or {}
    text = message.get("text")
    return chat.get("id"), text


class WebhookHandler(BaseHTTPRequestHandler):
    server_version = "WebhookCheckBot/1.0"

    def _send_json(self, code: int, payload: dict) -> None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        if self.path in ("/", "/health"):
            self._send_json(200, {"ok": True, "service": "webhook-check-bot"})
            return
        self._send_json(404, {"ok": False, "error": "Not found"})

    def do_POST(self) -> None:
        if self.path != "/webhook":
            self._send_json(404, {"ok": False, "error": "Not found"})
            return

        if WEBHOOK_SECRET:
            incoming_secret = self.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
            if incoming_secret != WEBHOOK_SECRET:
                log("Rejected webhook request: invalid secret token.")
                self._send_json(403, {"ok": False, "error": "Invalid webhook secret"})
                return

        length_header = self.headers.get("Content-Length", "0")
        try:
            content_length = int(length_header)
        except ValueError:
            content_length = 0

        raw_body = self.rfile.read(max(content_length, 0))
        decoded_body = raw_body.decode("utf-8", errors="replace")

        log(f"Webhook received. Bytes={len(raw_body)}")
        log(f"Payload: {decoded_body}")

        try:
            update = json.loads(decoded_body) if decoded_body else {}
        except json.JSONDecodeError:
            self._send_json(400, {"ok": False, "error": "Invalid JSON"})
            return

        chat_id, text = extract_chat_data(update)
        if chat_id:
            outgoing_text = (
                "Webhook работает ✅\n"
                f"Время (UTC): {utc_now()}\n"
                f"Твой текст: {text or '(без текста)'}"
            )
            ok, response_text = telegram_api(
                "sendMessage",
                {"chat_id": chat_id, "text": outgoing_text},
            )
            if ok:
                log("Reply sent to Telegram chat.")
            else:
                log(f"Reply failed: {response_text}")

        self._send_json(200, {"ok": True})

    def log_message(self, format: str, *args) -> None:
        log(f"{self.client_address[0]} - {format % args}")


def set_webhook(public_url: str) -> int:
    payload = {"url": f"{public_url.rstrip('/')}/webhook"}
    if WEBHOOK_SECRET:
        payload["secret_token"] = WEBHOOK_SECRET

    ok, response_text = telegram_api("setWebhook", payload)
    if ok:
        log(f"setWebhook response: {response_text}")
        return 0

    log(f"setWebhook failed: {response_text}")
    return 1


def main() -> int:
    if len(sys.argv) >= 3 and sys.argv[1] == "--set-webhook":
        return set_webhook(sys.argv[2].strip())

    if not BOT_TOKEN:
        log("Warning: BOT_TOKEN is empty. Bot can receive requests but can't answer Telegram.")

    server = HTTPServer((HOST, PORT), WebhookHandler)
    log(f"Starting webhook-check-bot on {HOST}:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        log("Shutting down...")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
