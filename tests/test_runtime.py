import unittest
from unittest.mock import patch

from foxy_configuration_server.fcp import SessionContext
from foxy_configuration_server.runtime import build_product


class RuntimeDiscoveryTestCase(unittest.TestCase):
    def test_only_available_linux_capabilities_are_advertised(self):
        with patch("foxy_configuration_server.runtime.shutil.which", return_value=None):
            product = build_product()
        registry = product.registry_for(SessionContext(transport="test"))
        self.assertEqual(registry.capabilities(), ["device/1"])

    def test_mock_runtime_advertises_all_builtin_capabilities(self):
        product = build_product(mock=True)
        registry = product.registry_for(SessionContext(transport="test"))
        self.assertEqual(
            registry.capabilities(),
            ["device/1", "config/1", "wifi/1", "system.reboot/1"],
        )


if __name__ == "__main__":
    unittest.main()
