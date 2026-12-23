import asyncio
import os
import tempfile
import unittest

from server import Store, execute, serve


class StoreTests(unittest.TestCase):
    def test_commands(self):
        s = Store()
        self.assertEqual(execute(s, "set a 1"), "OK")
        self.assertEqual(execute(s, "GET a"), "1")
        self.assertEqual(execute(s, "DEL a"), "1")
        self.assertEqual(execute(s, "GET a"), "(nil)")
        self.assertTrue(execute(s, "NOPE").startswith("ERR"))

    def test_expiry(self):
        now = [100.0]
        s = Store(clock=lambda: now[0])
        execute(s, "SETEX a 5 hi")
        self.assertEqual(s.get("a"), "hi")
        now[0] = 105.0
        self.assertIsNone(s.get("a"))

    def test_persistence(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "data.aof")
            first = Store(path)
            first.set("a", "1")
            first.set("b", "2")
            first.delete("b")
            first.log.close()
            second = Store(path)
            self.assertEqual((second.get("a"), second.get("b")), ("1", None))
            second.log.close()


class NetworkTests(unittest.IsolatedAsyncioTestCase):
    async def test_ping(self):
        server = await serve(Store(), port=0)
        port = server.sockets[0].getsockname()[1]
        reader, writer = await asyncio.open_connection("127.0.0.1", port)
        writer.write(b"PING\n")
        self.assertEqual(await reader.readline(), b"PONG\n")
        writer.close()
        server.close()
        await server.wait_closed()


if __name__ == "__main__":
    unittest.main()
