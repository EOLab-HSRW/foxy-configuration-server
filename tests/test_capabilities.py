import unittest
import threading

from foxy_configuration_server.backends import (
    BackendBundle, MockConfigBackend, MockDeviceBackend, MockRebootBackend, MockWifiBackend,
)
from foxy_configuration_server.fcp import SessionContext
from foxy_configuration_server.product import Product


class CapabilityTestCase(unittest.TestCase):
    def setUp(self):
        self.config = MockConfigBackend()
        self.wifi = MockWifiBackend()
        self.reboot = MockRebootBackend()
        self.product = Product(BackendBundle(
            device=MockDeviceBackend(), config=self.config, wifi=self.wifi, reboot=self.reboot,
        ))
        self.connection = self.product.application().open_session(SessionContext(transport="serial"))

    def request(self, request_id, operation, args=None):
        return self.connection.dispatch({"v": 1, "id": request_id, "op": operation, "args": {} if args is None else args})

    def hello(self):
        return self.request(1, "hello")

    def test_product_advertises_installed_backends(self):
        capabilities = self.hello()["data"]["capabilities"]
        self.assertEqual(capabilities, ["device/1", "config/1", "wifi/1", "system.reboot/1"])
        self.assertNotIn("system.shutdown/1", capabilities)

    def test_missing_backend_means_missing_capability_and_operation(self):
        product = Product(BackendBundle(device=MockDeviceBackend()))
        connection = product.application().open_session(SessionContext(transport="serial"))
        hello = connection.dispatch({"v": 1, "id": 1, "op": "hello", "args": {}})
        self.assertEqual(hello["data"]["capabilities"], ["device/1"])
        missing = connection.dispatch({"v": 1, "id": 2, "op": "config.get", "args": {}})
        self.assertEqual(missing["error"]["code"], "unknown_operation")

    def test_session_policy_can_filter_network_capabilities(self):
        def policy(context, capability):
            return context.transport != "tls" or capability == "device/1"
        product = Product(self.product.backends, capability_allowed=policy)
        usb = product.application().open_session(SessionContext(transport="serial"))
        tls = product.application().open_session(SessionContext(transport="tls", principal="viewer"))
        self.assertEqual(usb.dispatch({"v":1,"id":1,"op":"hello","args":{}})["data"]["capabilities"], ["device/1","config/1","wifi/1","system.reboot/1"])
        self.assertEqual(tls.dispatch({"v":1,"id":1,"op":"hello","args":{}})["data"]["capabilities"], ["device/1"])

    def test_config_validation_is_not_in_backend(self):
        self.hello()
        invalid = self.request(2, "config.patch", {"set": {"hostname": "Bad Host"}})
        self.assertEqual(invalid["error"]["code"], "invalid_argument")
        self.assertEqual(self.config.hostname, "foxy-mock")

    def test_backend_conflict_is_translated_at_capability_boundary(self):
        self.hello()
        self.request(2, "config.patch", {"if_revision": 1, "set": {"hostname": "foxy-07"}})
        conflict = self.request(3, "config.patch", {"if_revision": 1, "set": {"hostname": "foxy-08"}})
        self.assertEqual(conflict["error"]["code"], "conflict")
        self.assertEqual(conflict["error"]["details"]["current_revision"], 2)

    def test_wifi_and_reboot(self):
        self.hello()
        connected = self.request(2, "wifi.connect", {"ssid": "FoxyLab", "password": "secret"})
        self.assertTrue(connected["ok"])
        rebooted = self.request(3, "system.reboot")
        self.assertTrue(rebooted["ok"])
        self.assertTrue(self.reboot.requested)


    def test_concurrent_revision_updates_are_serialized(self):
        first = self.product.application().open_session(SessionContext(transport="tls", principal="a"))
        second = self.product.application().open_session(SessionContext(transport="tls", principal="b"))
        for connection in (first, second):
            connection.dispatch({"v":1,"id":1,"op":"hello","args":{}})
        barrier = threading.Barrier(2)
        results = []

        def update(connection, hostname):
            barrier.wait()
            results.append(connection.dispatch({
                "v":1,"id":2,"op":"config.patch",
                "args":{"if_revision":1,"set":{"hostname":hostname}},
            }))

        threads = [
            threading.Thread(target=update, args=(first, "foxy-a")),
            threading.Thread(target=update, args=(second, "foxy-b")),
        ]
        for thread in threads: thread.start()
        for thread in threads: thread.join()
        self.assertEqual(sum(1 for result in results if result["ok"]), 1)
        self.assertEqual(sum(1 for result in results if result.get("error", {}).get("code") == "conflict"), 1)

    def test_shutdown_is_not_registered_until_backend_exists(self):
        self.hello()
        response = self.request(2, "system.shutdown")
        self.assertEqual(response["error"]["code"], "unknown_operation")


if __name__ == "__main__":
    unittest.main()
