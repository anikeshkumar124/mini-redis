# Mini Redis

![tests](https://github.com/anikeshkumar124/mini-redis/actions/workflows/test.yml/badge.svg)

A tiny Redis-like key-value server written with Python's standard library.

## Features
- Many clients at once with `asyncio`
- `PING`, `SET`, `SETEX`, `GET`, `DEL`
- Keys expire after a TTL
- An append-only log restores data after a restart

It uses a simple line protocol, not Redis RESP. Values cannot contain spaces.

## Run
```sh
python server.py
# in another terminal
nc 127.0.0.1 6380
```

## Test
```sh
python -m unittest
```
