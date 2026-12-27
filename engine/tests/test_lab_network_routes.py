import asyncio
import json
import unittest
from unittest import mock

import engine_test_env  # noqa: F401
import lsl_api
import main
from fastapi.routing import APIRoute, APIWebSocketRoute
from test_access import APP, TABLET, lan_mode

LAPTOP = ("http://localhost:8000", "127.0.0.1")
VISITOR = ("https://evil.example", TABLET)

STATUS_PAGES = {"/health", "/lsl/status", "/lsl/streams", "/sources"}
OPEN_SOCKETS = {"/ws/biomarker", "/ws/heartrate", "/ws/live"}


def scope_of(kind, path, origin, host, **extra):
    headers = [(b"host", b"lab")] + ([(b"origin", origin.encode())] if origin else [])
    return {"type": kind, "path": path, "raw_path": path.encode(), "root_path": "", "scheme": "http", "query_string": b"",
            "headers": headers, "client": (host, 50000), "server": ("127.0.0.1", 8001), "asgi": {"version": "3.0"}, **extra}


def http(method, path, origin, host, language="en", body=None):
    sent = []
    scope = scope_of("http", path, origin, host, method=method, http_version="1.1")
    scope["headers"].append((b"accept-language", language.encode()))

    async def receive():
        return {"type": "http.request", "body": json.dumps(body or {}).encode(), "more_body": False}

    async def send(message):
        sent.append(message)

    asyncio.run(main.app(scope, receive, send))
    text = b"".join(message.get("body", b"") for message in sent)
    return sent[0]["status"], json.loads(text)


def socket(path, origin, host, *messages):
    incoming = [{"type": "websocket.connect"}, *({"type": "websocket.receive", "text": json.dumps(m)} for m in messages),
                {"type": "websocket.disconnect", "code": 1000}]
    sent = []

    async def receive():
        return incoming.pop(0)

    async def send(message):
        sent.append(message)

    asyncio.run(main.app(scope_of("websocket", path, origin, host, subprotocols=[]), receive, send))
    return sent


def all_routes(found):
    for route in found:
        included = getattr(route, "original_router", None)
        yield from all_routes(included.routes) if included else [route]


def routes():
    for route in all_routes(main.app.routes):
        if isinstance(route, APIRoute):
            for method in sorted(route.methods):
                yield method, route.path, route.path.replace("{kind}", "smartwatch")


class LabNetworkRouteTests(unittest.TestCase):

    def setUp(self):
        for name in ("recorder", "labrecorder_app", "bridge"):
            patcher = mock.patch.object(lsl_api, name)
            patcher.start()
            self.addCleanup(patcher.stop)
        network = lan_mode()
        network.start()
        self.addCleanup(network.stop)

    def test_a_tablet_steers_nothing(self):
        refused = {path: http(method, address, APP, TABLET)[0] for method, path, address in routes() if path not in STATUS_PAGES}
        self.assertIn("/lsl/recording/stop", refused)
        self.assertEqual({path for path, status in refused.items() if status != 403}, set())
        self.assertEqual(lsl_api.recorder.method_calls + lsl_api.labrecorder_app.method_calls + lsl_api.bridge.method_calls, [])

    def test_the_engine_shows_no_list_of_its_addresses(self):
        self.assertEqual({path: http("GET", path, *LAPTOP)[0] for path in ("/docs", "/redoc", "/openapi.json")},
                         {"/docs": 404, "/redoc": 404, "/openapi.json": 404})

    def test_this_computer_may_steer(self):
        lsl_api.recorder.status.return_value = {"recording": False}
        self.assertEqual(http("POST", "/lsl/recording/forget", *LAPTOP), (200, {"recording": False}))
        lsl_api.recorder.forget.assert_called_once_with()

    def test_a_route_that_changes_something_is_never_a_status_page(self):
        self.assertEqual({path for method, path, _address in routes() if method != "GET"} & STATUS_PAGES, set())
        self.assertLessEqual(STATUS_PAGES, {path for _method, path, _address in routes()})

    def test_a_foreign_page_learns_only_that_the_engine_runs(self):
        for method, path, address in routes():
            with self.subTest(path=path):
                self.assertEqual(http(method, address, *VISITOR)[0], 200 if path == "/health" else 403)

    def test_a_tablet_sees_the_sources_without_the_pairing_code(self):
        watch = {"kind": "smartwatch", "status": {"state": "running", "info": {"pairing": {"required": True, "code": "4711"}}}}
        with mock.patch.object(lsl_api.manager, "list", return_value=[watch]):
            codes = [http("GET", "/sources", *who)[1]["sources"][0]["status"]["info"]["pairing"]["code"] for who in (LAPTOP, (APP, TABLET))]
        self.assertEqual(codes, ["4711", None])

    def test_a_tablet_sends_no_markers(self):
        with mock.patch("stimuli_player_sync._log_trigger") as log:
            sent = socket("/ws", APP, TABLET, {"type": "trigger", "id": "a", "trigger_value": "1"})
        self.assertEqual(sent, [{"type": "websocket.close", "code": 1008, "reason": ""}])
        log.assert_not_called()

    def test_the_list_of_sockets_without_control_is_known(self):
        paths = {route.path for route in all_routes(main.app.routes) if isinstance(route, APIWebSocketRoute)}
        self.assertEqual(paths, {"/ws"} | OPEN_SOCKETS)

    def test_one_message_cannot_hold_up_the_markers_for_seconds(self):
        with mock.patch("uvicorn.run") as run, mock.patch("builtins.print"):
            main.main()
        self.assertEqual(run.call_args.kwargs["ws_max_size"], 1_000_000)

    def test_the_live_view_stays_in_the_lab_network(self):
        self.assertEqual(socket("/ws/live", APP, TABLET)[0]["type"], "websocket.accept")
        self.assertEqual(socket("/ws/live", *VISITOR), [{"type": "websocket.close", "code": 1008, "reason": ""}])


class DeviceSocketTests(unittest.TestCase):

    def test_a_website_does_not_send_pulse_values_but_every_device_does(self):
        for path in ("/ws/biomarker", "/ws/heartrate"):
            for origin, answer in ((None, "accept"), ("https://localhost", "accept"), ("https://evil.example", "close")):
                with self.subTest(path=path, origin=origin):
                    self.assertEqual(socket(path, origin, "127.0.0.1")[0]["type"], f"websocket.{answer}")


if __name__ == "__main__":
    unittest.main()
