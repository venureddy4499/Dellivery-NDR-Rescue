import tempfile
_PROJECT_TEST_DIR = tempfile.TemporaryDirectory()
import os
os.environ['DATA_DIR'] = _PROJECT_TEST_DIR.name
os.environ["ENABLE_EVAL"] = "true"
import unittest
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from greetings import LANGUAGES, OPENINGS, greeting
from main import Start, app, start
from tms import TMS, TmsError


class StarterTests(unittest.TestCase):
    def test_preview(self):
        web = TestClient(app)
        self.assertEqual(web.get("/").status_code, 200)
        for reason in OPENINGS:
            for lang in LANGUAGES:
                response = web.get("/api/preview", params={"reason": reason, "language": lang})
                self.assertEqual(response.json()["text"], greeting(reason, lang))
        self.assertIn("தமிழ்", greeting("ADDRESS_ISSUE", None))

    @patch("tms.httpx.request")
    def test_pagination(self, send):
        send.side_effect = [httpx.Response(200, json={"data": [1], "next_page": 2}),
                            httpx.Response(200, json={"data": [2], "next_page": None})]
        self.assertEqual(list(TMS("fake").events()), [1, 2])
        self.assertEqual(send.call_args.kwargs["params"]["page"], 2)

    @patch("tms.time.sleep")
    @patch("tms.httpx.request")
    def test_lost_write_response(self, send, sleep):
        applied = set()

        def server(method, url, **kwargs):
            action_id = kwargs["headers"]["Idempotency-Key"]
            if action_id not in applied:
                applied.add(action_id)
                raise httpx.ReadTimeout("Lost response after commit")
            return httpx.Response(200, json={"ok": True})

        send.side_effect = server
        TMS("fake").request("/shipments/TEST/reattempt", body={"slot": "morning"},
                            action_id="saved-action-1")
        self.assertEqual(applied, {"saved-action-1"})
        self.assertEqual(send.call_count, 2)

    @patch("tms.time.sleep")
    @patch("tms.httpx.request")
    def test_retry_limits_and_server_errors(self, send, sleep):
        send.side_effect = [httpx.Response(429, headers={"Retry-After": "9"}),
                            httpx.Response(500), httpx.Response(200, json={"data": []})]
        self.assertIsNone(TMS("fake").lookup("MISSING"))
        self.assertEqual([call.args[0] for call in sleep.call_args_list], [9, 1])

    @patch("tms.httpx.request", return_value=httpx.Response(401))
    def test_invalid_key_is_not_retried(self, send):
        with self.assertRaises(TmsError):
            TMS("bad").lookup("TEST")
        self.assertEqual(send.call_count, 1)

    @patch("tms.TMS.request")
    def test_existing_opt_out(self, send):
        row = {"awb": "TEST", "ndr_id": "N1", "customer": {"preferred_language": "ta"},
               "reason_code": "ADDRESS_ISSUE"}
        send.side_effect = [{"data": [row]}, {"opted_out": True}]
        reply = start(Start(awb="TEST", tms_api_key="fake"))
        self.assertEqual(reply["messages"], [])

    @patch("tms.time.sleep")
    @patch("tms.time.monotonic", side_effect=[0] * 31 + [60])
    def test_rate_limit(self, clock, sleep):
        from tms import reserve
        for _ in range(31):
            reserve("separate-test")
        sleep.assert_called_once_with(60)

    @patch("tms.TMS.request")
    def test_start_accepts_json(self, send):
        row = {"awb": "TEST", "ndr_id": "N2", "customer": {"preferred_language": "ta"},
               "reason_code": "ADDRESS_ISSUE"}
        send.side_effect = [{"data": [row]}, {"opted_out": False}]
        response = TestClient(app).post("/api/eval/conversations",
                                        json={"awb": "TEST", "tms_api_key": "fake"})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["conversation_id"])
        self.assertEqual(response.json()["messages"], [{"text": greeting("ADDRESS_ISSUE", "ta")}])
