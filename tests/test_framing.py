import unittest
from foxy_configuration_server.transports.framing import LineFramer


class FramingTestCase(unittest.TestCase):
    def test_partial_and_multiple_frames(self):
        framer = LineFramer(maximum=32)
        framer.feed(b'{"a":1')
        self.assertIsNone(framer.pop())
        framer.feed(b'}\n{"b":2}\r\n')
        self.assertEqual(framer.pop().frame, b'{"a":1}')
        self.assertEqual(framer.pop().frame, b'{"b":2}')

    def test_oversized_frame_is_discarded_until_delimiter(self):
        framer = LineFramer(maximum=4)
        framer.feed(b'123456\nOK\n')
        self.assertEqual(framer.pop().error, "frame_too_large")
        self.assertEqual(framer.pop().frame, b'OK')


if __name__ == "__main__":
    unittest.main()
