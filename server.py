"""A tiny Redis-like key-value server: asyncio, key expiry and an append-only log."""
import asyncio
import json
import time


class Store:
    def __init__(self, path=None, clock=time.time):
        self.data, self.expiry, self.clock, self.log = {}, {}, clock, None
        if path:
            try:
                with open(path) as f:
                    for line in f:
                        self._apply(json.loads(line))
            except FileNotFoundError:
                pass
            self.log = open(path, "a")

    def _apply(self, record):
        op, key, *rest = record
        if op == "set":
            self.data[key], self.expiry[key] = rest
        else:
            self.data.pop(key, None)
            self.expiry.pop(key, None)

    def _write(self, record):
        self._apply(record)
        if self.log:
            self.log.write(json.dumps(record) + "\n")
            self.log.flush()

    def set(self, key, value, ttl=None):
        self._write(["set", key, value, None if ttl is None else self.clock() + ttl])

    def get(self, key):
        deadline = self.expiry.get(key)
        if deadline is not None and self.clock() >= deadline:
            self.delete(key)
        return self.data.get(key)

    def delete(self, key):
        existed = key in self.data
        if existed:
            self._write(["del", key])
        return existed


def execute(store, line):
    """Run one text command and return the reply."""
    parts = line.split()
    if not parts:
        return "ERR empty command"
    cmd, args = parts[0].upper(), parts[1:]
    if cmd == "PING" and not args:
        return "PONG"
    if cmd == "SET" and len(args) == 2:
        store.set(*args)
        return "OK"
    if cmd == "SETEX" and len(args) == 3 and args[1].isdigit():
        store.set(args[0], args[2], int(args[1]))
        return "OK"
    if cmd == "GET" and len(args) == 1:
        value = store.get(args[0])
        return "(nil)" if value is None else value
    if cmd == "DEL" and len(args) == 1:
        return "1" if store.delete(args[0]) else "0"
    return "ERR unknown command or wrong arguments"


async def serve(store, host="127.0.0.1", port=6380):
    async def handle(reader, writer):
        try:
            while line := await reader.readline():
                writer.write((execute(store, line.decode(errors="replace")) + "\n").encode())
                await writer.drain()
        finally:
            writer.close()

    return await asyncio.start_server(handle, host, port)


async def main():
    server = await serve(Store("data.aof"))
    print("listening on 127.0.0.1:6380")
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    asyncio.run(main())
