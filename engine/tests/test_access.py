import asyncio
import importlib
import os
import unittest
from types import SimpleNamespace
from unittest import mock

import engine_test_env  # noqa: F401
import access

LAB_PC = "192.168.1.10"
TABLET = "192.168.1.20"
APP = f"http://{LAB_PC}:8000"


def lan_mode(remote=False):
    origins = access.lan_origins([LAB_PC], "LAB-PC")
    return mock.patch.multiple(access, LAN_MODE=True, OWN_ADDRESSES={LAB_PC}, LAN_ORIGINS=origins,
                               ALLOWED_ORIGINS=access.configured_origins() | origins, ALLOW_REMOTE=remote)


def single_laptop():
    return mock.patch.multiple(access, LAN_MODE=False, OWN_ADDRESSES=set(), LAN_ORIGINS=set(),
                               ALLOWED_ORIGINS=access.configured_origins(), ALLOW_REMOTE=False)


def connection(origin, host, asked_for="localhost:8001"):
    headers = {"host": asked_for, **({"origin": origin} if origin is not None else {})}
    return SimpleNamespace(headers=headers, client=SimpleNamespace(host=host) if host else None)


class AccessRuleTests(unittest.TestCase):

    def test_origins_of_the_app_on_this_computer(self):
        self.assertEqual(access.lan_origins([LAB_PC], "LAB-PC"), {
            "http://192.168.1.10:8000", "http://192.168.1.10:5173", "http://LAB-PC:8000", "http://LAB-PC:5173",
            "http://lab-pc:8000", "http://lab-pc:5173"})
        self.assertEqual(access.lan_origins([], ""), set())

    def test_addresses(self):
        self.assertEqual(access.normalize_host("::ffff:192.168.1.5"), "192.168.1.5")
        self.assertEqual(access.normalize_host(None), "")
        for host in ("192.168.1.5", "10.0.0.3", "172.20.1.1", "169.254.3.4", "fd00::1"):
            self.assertTrue(access.is_lab_network(host), host)
        for host in ("8.8.8.8", "203.0.114.1", "abc", "", None):
            self.assertFalse(access.is_lab_network(host), host)

    def test_single_laptop_stays_as_before(self):
        with single_laptop():
            self.assertTrue(access.may_control("http://localhost:5173", "127.0.0.1"))
            self.assertTrue(access.may_control(None, "127.0.0.1"))
            self.assertFalse(access.may_control("https://evil.example", "127.0.0.1"))
            self.assertFalse(access.may_control("http://localhost:5173", TABLET))
            self.assertFalse(access.may_view(APP, TABLET))
            self.assertIn("this computer only", access.describe())

    def test_a_website_cannot_borrow_the_address_of_this_computer(self):
        with single_laptop(), mock.patch("socket.gethostname", return_value="LAB-PC"):
            for host in ("localhost:8001", "127.0.0.1:8001", "[::1]:8001", f"{LAB_PC}:8001", "lab-pc:8001", "LAB-PC.local:8001", None):
                self.assertTrue(access.may_control(None, "127.0.0.1", host), host)
            for host in ("evil.example:8001", "evil.example", "localhost.evil.example:8001", "[kaputt"):
                self.assertFalse(access.may_view(None, "127.0.0.1", host), host)

    def test_websites_are_told_apart_from_the_app_and_from_devices(self):
        devices = (None, "file://", "capacitor://localhost", "https://localhost", f"http://{LAB_PC}:8001", "http://lab-pc.local:8001")
        with lan_mode(), mock.patch("socket.gethostname", return_value="LAB-PC"):
            self.assertEqual([origin for origin in (*devices, APP, "http://localhost:5173") if access.is_foreign_page(origin)], [])
            for origin in ("https://evil.example", "http://evil.example:8001", "http://8.8.8.8", "http://[kaputt", "null"):
                self.assertTrue(access.is_foreign_page(origin), origin)

    def test_tablet_in_the_lab_network_may_look_but_not_trigger(self):
        with lan_mode():
            self.assertTrue(access.may_view(APP, TABLET))
            self.assertTrue(access.may_view("http://lab-pc:8000", TABLET))
            self.assertTrue(access.may_view(f"http://{LAB_PC}:5173", TABLET))
            self.assertTrue(access.may_view(APP, "::ffff:192.168.1.20"))
            self.assertFalse(access.may_control(APP, TABLET))
            self.assertIn(APP, access.describe())

    def test_what_a_tablet_may_not_see(self):
        with lan_mode():
            self.assertFalse(access.may_view("https://evil.example", TABLET))
            self.assertFalse(access.may_view("http://localhost:8000", TABLET))
            self.assertFalse(access.may_view(None, TABLET))
            self.assertFalse(access.may_view(APP, "8.8.8.8"))
            self.assertFalse(access.may_view(APP, None))

    def test_the_lab_pc_opened_by_its_network_address(self):
        with lan_mode():
            self.assertTrue(access.may_control(APP, LAB_PC))
            self.assertTrue(access.may_control("http://localhost:8000", "127.0.0.1"))

    def test_remote_triggers_only_when_switched_on(self):
        with lan_mode(remote=True):
            self.assertTrue(access.may_control(APP, TABLET))
            self.assertFalse(access.may_control("https://evil.example", TABLET))
            self.assertIn("ENGINE_ALLOW_REMOTE_TRIGGERS", access.describe())

    def test_lab_network_mode_is_read_from_the_environment(self):
        def restore():
            importlib.reload(access)
        self.addCleanup(restore)
        with mock.patch.dict(os.environ, {"EEG_LAN": "1", "ENGINE_ALLOWED_ORIGINS": "http://localhost:8000"}), \
                mock.patch("socket.gethostname", return_value="LAB-PC"), \
                mock.patch.object(access.socket, "gethostbyname_ex", return_value=("LAB-PC", [], [LAB_PC])):
            importlib.reload(access)
            self.assertTrue(access.LAN_MODE)
            self.assertIn(LAB_PC, access.OWN_ADDRESSES)
            self.assertIn("http://lab-pc:8000", access.ALLOWED_ORIGINS)
            self.assertIn("http://localhost:8000", access.ALLOWED_ORIGINS)
        with mock.patch.dict(os.environ, {"EEG_LAN": "0"}):
            importlib.reload(access)
            self.assertFalse(access.LAN_MODE)
            self.assertEqual(access.LAN_ORIGINS, set())


class StatusEndpointTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        import lsl_api
        cls.api = lsl_api

    def run_async(self, coroutine):
        return asyncio.run(coroutine)

    def test_tablet_gets_the_status_without_control(self):
        with lan_mode():
            status = self.run_async(self.api.lsl_status(connection(APP, TABLET)))
            self.assertIs(status["control"], False)
            sources = self.run_async(self.api.sources_list(connection(APP, TABLET)))
            self.assertIs(sources["control"], False)
            local = self.run_async(self.api.lsl_status(connection("http://localhost:8000", "127.0.0.1")))
            self.assertIs(local["control"], True)

    def test_control_is_refused_for_the_tablet(self):
        from fastapi import HTTPException
        with lan_mode():
            with self.assertRaises(HTTPException) as refused:
                self.api.require_control(connection(APP, TABLET))
            self.assertEqual(refused.exception.status_code, 403)
            self.assertFalse(access.connection_may_control(connection(APP, TABLET)))
            self.assertTrue(access.connection_may_view(connection(APP, TABLET)))

    def test_foreign_pages_get_nothing(self):
        from fastapi import HTTPException
        with lan_mode():
            for origin, host in (("https://evil.example", TABLET), (APP, "8.8.8.8"), (None, TABLET), (None, "127.0.0.1")):
                with self.assertRaises(HTTPException) as refused:
                    self.run_async(self.api.lsl_status(connection(origin, host, "evil.example:8001")))
                self.assertEqual(refused.exception.status_code, 403, (origin, host))

    def test_pairing_code_stays_on_the_lab_pc(self):
        items = [{"kind": "smartwatch", "status": {"info": {"pairing": {"required": True, "code": "482913"}}}},
                 {"kind": "unicorn", "status": None}]
        hidden = self.api.without_secrets(items)
        self.assertEqual(hidden[0]["status"]["info"]["pairing"], {"required": True, "code": None})
        self.assertEqual(items[0]["status"]["info"]["pairing"]["code"], "482913")
        self.assertIsNone(hidden[1]["status"])


if __name__ == "__main__":
    unittest.main()
