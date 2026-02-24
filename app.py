import json
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError

from config import Settings
from intents import SCHEMA_GUIDE, sql_hint_for_message
from llm import generate_answer
from models import ChatRequest, ChatResponse, LLMInput
from sessions import SessionStore


SETTINGS = Settings.from_env()
SESSIONS = SessionStore(max_history=20)
UI_PATH = Path(__file__).parent / "ui" / "index.html"


class AppHandler(BaseHTTPRequestHandler):
    server_version = "InventoryChat/1.0"

    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        try:
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
            # Client disconnected before receiving the full response.
            return

    def _send_html(self, status: int, html: str) -> None:
        body = html.encode("utf-8")
        try:
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
            # Browser closed/aborted while response was being sent.
            return

    def do_OPTIONS(self) -> None:
        self.send_response(HTTPStatus.NO_CONTENT)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()

    def do_GET(self) -> None:
        if self.path in ("/", "/ui", "/ui/", "/ui/index.html"):
            if UI_PATH.exists():
                self._send_html(HTTPStatus.OK, UI_PATH.read_text(encoding="utf-8"))
                return
            self._send_html(HTTPStatus.NOT_FOUND, "<h1>ui/index.html not found</h1>")
            return
        self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

    def do_POST(self) -> None:
        if self.path != "/api/chat":
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})
            return

        started = time.perf_counter()
        try:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8")
            request_json = json.loads(raw)
            if hasattr(ChatRequest, "model_validate"):
                req = ChatRequest.model_validate(request_json)
            else:
                req = ChatRequest.parse_obj(request_json)
        except Exception as ex:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": f"Invalid request: {ex}"})
            return

        session_history = SESSIONS.get(req.session_id)
        hint = sql_hint_for_message(req.message)

        llm_input = LLMInput(
            session_messages=session_history,
            user_message=f"{req.message}\n\nSchema summary:\n{SCHEMA_GUIDE}",
            sql_hint=hint,
        )

        try:
            llm_result = generate_answer(SETTINGS, llm_input)
        except (HTTPError, URLError, TimeoutError, RuntimeError) as ex:
            self._send_json(HTTPStatus.BAD_GATEWAY, {"error": f"LLM provider error: {ex}"})
            return
        except Exception as ex:
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": f"Server error: {ex}"})
            return

        SESSIONS.append(req.session_id, "user", req.message)
        SESSIONS.append(req.session_id, "assistant", llm_result.natural_language_answer)

        latency_ms = int((time.perf_counter() - started) * 1000)
        response = ChatResponse(
            natural_language_answer=llm_result.natural_language_answer,
            sql_query=llm_result.sql_query,
            token_usage=llm_result.token_usage,
            latency_ms=latency_ms,
            model=llm_result.model,
        )
        if hasattr(response, "model_dump"):
            payload = response.model_dump()
        else:
            payload = response.dict()
        self._send_json(HTTPStatus.OK, payload)

    def log_message(self, fmt: str, *args) -> None:
        return


def run() -> None:
    server = HTTPServer((SETTINGS.host, SETTINGS.port), AppHandler)
    print(f"Listening on http://{SETTINGS.host}:{SETTINGS.port}")
    server.serve_forever()


if __name__ == "__main__":
    run()
