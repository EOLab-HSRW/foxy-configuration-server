import json
import socket
import threading
import unittest

from foxy_configuration_server.backends import BackendBundle, MockDeviceBackend
from foxy_configuration_server.product import Product
from foxy_configuration_server.transports import create_tcp_server


class TcpTransportTestCase(unittest.TestCase):
    def test_each_tcp_connection_gets_an_fcp_session(self):
        application = Product(BackendBundle(device=MockDeviceBackend())).application()
        server = create_tcp_server(application, "127.0.0.1", 0)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            host, port = server.server_address
            with socket.create_connection((host, port), timeout=2) as client:
                client.sendall(b'{"v":1,"id":1,"op":"hello","args":{}}\n')
                response = json.loads(client.makefile("rb").readline())
                self.assertEqual(response["data"]["capabilities"], ["device/1"])
            with socket.create_connection((host, port), timeout=2) as second:
                second.sendall(b'{"v":1,"id":1,"op":"device.get","args":{}}\n')
                response = json.loads(second.makefile("rb").readline())
                self.assertEqual(response["error"]["code"], "operation_failed")
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)


if __name__ == "__main__":
    unittest.main()
