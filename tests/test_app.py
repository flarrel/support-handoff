import json
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from http.server import ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from unittest.mock import patch

from app import handler_for
from store import Queue
from workflow import EXAMPLES, GeminiRouter, Router


class AppTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(dir=Path(__file__).resolve().parents[2] / "internal" / "runtime")
        self.addCleanup(temp.cleanup)
        runbooks = json.loads((EXAMPLES / "runbooks.json").read_text())
        queue = Queue(Path(temp.name) / "test.sqlite3")
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler_for(queue, Router(), runbooks))
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{server.server_port}"
        self.sample = {
            "locale": "en",
            "resource": "help@example.test",
            "details": "The shared mailbox receives no incoming messages after a delivery change.",
        }

    def call(self, path, payload=None):
        data = None if payload is None else json.dumps(payload).encode()
        request = Request(self.url + path, data=data, headers={"Content-Type": "application/json"})
        with urlopen(request, timeout=5) as response:
            return json.load(response)

    def test_page_loads_with_assets(self):
        for path, phrase in (("/", "New request"), ("/app.js", "Prepare"), ("/style.css", "grid-template-columns")):
            with urlopen(self.url + path, timeout=5) as response:
                expected = "handoffs" if path == "/app.js" else phrase
                self.assertIn(expected, response.read().decode())

    def test_concurrent_submission_and_review(self):
        with ThreadPoolExecutor(5) as workers:
            items = list(workers.map(lambda _: self.call("/api/handoffs", self.sample)["item"], range(5)))
        self.assertEqual(len({item["id"] for item in items}), 1)
        self.assertEqual(len(self.call("/api/handoffs")["items"]), 1)
        item = items[0]
        self.assertEqual(item["draft"]["route"], "mail")
        path = f"/api/handoffs/{item['id']}/review"
        self.assertEqual(self.call(path, {"decision": "approved"})["item"]["status"], "approved")
        self.assertEqual(self.call(path, {"decision": "approved"})["item"]["status"], "approved")
        with self.assertRaises(HTTPError) as error:
            self.call(path, {"decision": "returned"})
        self.assertEqual(error.exception.code, 400)

    def test_missing_resource_and_bilingual_prompt(self):
        item = self.call("/api/handoffs", {**self.sample, "resource": "", "locale": "id"})["item"]
        self.assertEqual(item["status"], "needs_details")
        self.assertIn("mana yang terdampak?", item["draft"]["questions"][0])
        self.assertIsNone(item["draft"]["source"])
        with self.assertRaises(HTTPError) as error:
            self.call(f"/api/handoffs/{item['id']}/review", {"decision": "approved"})
        self.assertEqual(error.exception.code, 400)

    def test_imported_source_and_return(self):
        runbook = {"route": "mail", "title": "Test runbook", "text": "Confirm the mailbox owner."}
        item = self.call("/api/handoffs", {**self.sample, "runbook": runbook})["item"]
        self.assertEqual(item["draft"]["source"], {"kind": "imported", "title": runbook["title"], "excerpt": runbook["text"]})
        reviewed = self.call(f"/api/handoffs/{item['id']}/review", {"decision": "returned"})["item"]
        self.assertEqual(reviewed["status"], "returned")

    def test_invalid_runbook_route_is_client_error(self):
        with self.assertRaises(HTTPError) as error:
            self.call("/api/handoffs", {**self.sample, "runbook": {"route": ["mail"]}})
        self.assertEqual(error.exception.code, 400)


class GeminiTests(unittest.TestCase):
    def test_simulated_cloud_response(self):
        router = GeminiRouter("test-key", "gemini-test")
        with patch("workflow.urlopen") as send:
            response = send.return_value.__enter__.return_value
            response.read.return_value = json.dumps({"candidates": [{"content": {"parts": [{"text": "mail"}]}}]})
            self.assertEqual(router.choose("shared mailbox"), "mail")
            request = send.call_args.args[0]
            self.assertEqual(request.headers["X-goog-api-key"], "test-key")
            self.assertIn("aiplatform.googleapis.com", request.full_url)
            response.read.return_value = json.dumps({"candidates": [{"content": {"parts": [{"text": "invalid"}]}}]})
            with self.assertRaises(RuntimeError):
                router.choose("shared mailbox")
