import json
import unittest

from foxy_configuration_server.fcp import FCPApplication, OperationRegistry, ProtocolError, SessionContext


class FCPCoreTestCase(unittest.TestCase):
    def make_application(self):
        contexts = []

        def registry_factory(context):
            contexts.append(context)
            registry = OperationRegistry()

            def echo(args, session):
                unknown = set(args) - {"value"}
                if unknown:
                    field = sorted(unknown)[0]
                    raise ProtocolError("invalid_argument", "Unknown argument", path=f"args.{field}")
                return {"value": args.get("value"), "transport": session.context.transport}

            registry.register_capability("demo/1", {"demo.echo": echo})
            return registry

        return FCPApplication(registry_factory), contexts

    def test_registry_is_created_per_connection(self):
        app, contexts = self.make_application()
        first = app.open_session(SessionContext(transport="serial"))
        second = app.open_session(SessionContext(transport="tls", principal="admin"))
        self.assertEqual(len(contexts), 2)
        self.assertIsNot(first.registry, second.registry)

    def test_hello_advertises_runtime_registry_only(self):
        app, _ = self.make_application()
        connection = app.open_session(SessionContext(transport="tcp"))
        response = connection.dispatch({"v": 1, "id": 1, "op": "hello", "args": {}})
        self.assertEqual(response["data"], {"protocol": 1, "capabilities": ["demo/1"]})

    def test_handler_receives_transport_context(self):
        app, _ = self.make_application()
        connection = app.open_session(SessionContext(transport="tls", principal="operator"))
        connection.dispatch({"v": 1, "id": 1, "op": "hello", "args": {}})
        response = connection.dispatch({"v": 1, "id": 2, "op": "demo.echo", "args": {"value": 7}})
        self.assertEqual(response["data"], {"value": 7, "transport": "tls"})

    def test_every_registered_operation_has_advertised_capability(self):
        registry = OperationRegistry()
        registry.register_capability("demo/1", {"demo.echo": lambda _args, _session: {}})
        self.assertFalse(hasattr(registry, "register_operation"))

    def test_registry_freezes_when_session_opens(self):
        app, _ = self.make_application()
        connection = app.open_session(SessionContext(transport="serial"))
        with self.assertRaises(RuntimeError):
            connection.registry.register_capability("late/1", {"late.get": lambda _args, _session: {}})

    def test_operation_requires_hello(self):
        app, _ = self.make_application()
        connection = app.open_session(SessionContext(transport="serial"))
        response = connection.dispatch({"v": 1, "id": 1, "op": "demo.echo", "args": {}})
        self.assertEqual(response["error"]["code"], "operation_failed")

    def test_invalid_json_and_oversized_frames_have_null_id(self):
        app, _ = self.make_application()
        connection = app.open_session(SessionContext(transport="serial"))
        invalid = json.loads(connection.handle_frame(b"not-json"))
        oversized = json.loads(connection.handle_frame(b"x" * (16 * 1024 + 1)))
        self.assertIsNone(invalid["id"])
        self.assertEqual(invalid["error"]["code"], "invalid_json")
        self.assertEqual(oversized["error"]["code"], "invalid_frame")

    def test_capability_registration_is_atomic(self):
        registry = OperationRegistry()
        registry.register_capability("demo/1", {"demo.echo": lambda _args, _session: {}})
        with self.assertRaises(ValueError):
            registry.register_capability("broken/1", {
                "broken.new": lambda _args, _session: {},
                "demo.echo": lambda _args, _session: {},
            })
        self.assertEqual(registry.capabilities(), ["demo/1"])
        self.assertIsNone(registry.get("broken.new"))


if __name__ == "__main__":
    unittest.main()
