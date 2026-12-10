"""Run the Support Handoff review queue on loopback."""
import argparse
import json
import logging
import os
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from store import Queue
from workflow import EXAMPLES, GeminiRouter, Router, normalize, prepare

ROOT = Path(__file__).resolve().parent
DEFAULT_DB = ROOT.parent / "internal" / "runtime" / "handoffs.sqlite3"
MAX_BODY = 16_384
ASSETS = {
    "/": ("index.html", "text/html"),
    "/app.js": ("app.js", "text/javascript"),
    "/style.css": ("style.css", "text/css"),
}


def handler_for(queue, router, runbooks):
    class Handler(BaseHTTPRequestHandler):
        def reply(self, status, body, content_type):
            self.send_response(status)
            self.send_header("Content-Type", f"{content_type}; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'; base-uri 'none'")
            self.end_headers()
            self.wfile.write(body)

        def json_reply(self, status, payload):
            self.reply(status, json.dumps(payload, ensure_ascii=False).encode(), "application/json")

        def allowed_host(self):
            port = self.server.server_port
            host = self.headers.get("Host")
            return host in (f"127.0.0.1:{port}", f"localhost:{port}")

        def do_GET(self):
            if not self.allowed_host():
                self.json_reply(403, {"error": "Use the local server address."})
            elif self.path == "/api/handoffs":
                self.json_reply(200, {"items": queue.list(), "router": "Google Cloud Gemini" if isinstance(router, GeminiRouter) else "Local classifier"})
            elif self.path in ASSETS:
                name, mime = ASSETS[self.path]
                self.reply(200, (ROOT / "static" / name).read_bytes(), mime)
            else:
                self.json_reply(404, {"error": "Page not found."})

        def do_POST(self):
            origin = self.headers.get("Origin")
            if not self.allowed_host() or (origin and origin != f"http://{self.headers.get('Host')}"):
                self.json_reply(403, {"error": "Use the local server address."})
                return
            if self.headers.get_content_type() != "application/json":
                self.json_reply(415, {"error": "Send an application/json request."})
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= MAX_BODY:
                    self.close_connection = True
                    self.json_reply(413, {"error": "Request is empty or too large."})
                    return
                payload = json.loads(self.rfile.read(length))
                review = re.fullmatch(r"/api/handoffs/([0-9]{1,18})/review", self.path)
                if self.path == "/api/handoffs":
                    fields = normalize(payload)
                    item = queue.submit(fields, lambda entry: prepare(entry, router.choose, runbooks))
                elif review and isinstance(payload, dict):
                    item = queue.review(int(review[1]), payload.get("decision"))
                else:
                    self.json_reply(404, {"error": "Action not found."})
                    return
            except ValueError as error:
                self.json_reply(400, {"error": str(error)})
            except KeyError:
                self.json_reply(404, {"error": "Handoff not found."})
            except RuntimeError as error:
                self.json_reply(502, {"error": str(error)})
            else:
                self.json_reply(200, {"item": item})

    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--gemini", action="store_true")
    args = parser.parse_args()
    try:
        router = GeminiRouter(os.environ.get("GOOGLE_CLOUD_API_KEY"), os.environ.get("GEMINI_MODEL")) if args.gemini else Router()
    except ValueError as error:
        parser.error(str(error))
    args.db.parent.mkdir(parents=True, exist_ok=True)
    queue = Queue(args.db)
    runbooks = json.loads((EXAMPLES / "runbooks.json").read_text(encoding="utf-8"))
    with ThreadingHTTPServer(("127.0.0.1", args.port), handler_for(queue, router, runbooks)) as server:
        logging.basicConfig(level=logging.INFO, format="%(message)s")
        logging.info("Support Handoff at http://127.0.0.1:%s", server.server_port)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
