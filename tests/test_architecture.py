from pathlib import Path
import unittest


PACKAGE = Path("src/foxy_configuration_server")


class ArchitectureTestCase(unittest.TestCase):
    def test_backends_do_not_import_fcp(self):
        for path in (PACKAGE / "backends").glob("*.py"):
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("foxy_configuration_server.fcp", text, path)

    def test_core_does_not_import_product_capabilities_or_backends(self):
        for path in (PACKAGE / "fcp").glob("*.py"):
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("foxy_configuration_server.capabilities", text, path)
            self.assertNotIn("foxy_configuration_server.backends", text, path)
            self.assertNotIn("foxy_configuration_server.transports", text, path)

    def test_transports_do_not_import_capabilities_or_backends(self):
        for path in (PACKAGE / "transports").glob("*.py"):
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("foxy_configuration_server.capabilities", text, path)
            self.assertNotIn("foxy_configuration_server.backends", text, path)

    def test_old_monolithic_entrypoints_are_absent(self):
        self.assertFalse((PACKAGE / "fcpd.py").exists())
        self.assertFalse((PACKAGE / "host.py").exists())
        self.assertFalse((PACKAGE / "web").exists())


if __name__ == "__main__":
    unittest.main()
