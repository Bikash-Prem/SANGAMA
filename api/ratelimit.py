"""Token-bucket rate limiting. Redis (atomic Lua) when REDIS_URL is set, else in-process."""

from __future__ import annotations

import threading
import time
from typing import Protocol

LUA = """
local key = KEYS[1]
local rate = tonumber(ARGV[1])
local burst = tonumber(ARGV[2])
local now = tonumber(ARGV[3])
local b = redis.call('HMGET', key, 'tokens', 'ts')
local tokens = tonumber(b[1]) or burst
local ts = tonumber(b[2]) or now
tokens = math.min(burst, tokens + (now - ts) * rate)
local allowed = 0
local retry = 0
if tokens >= 1 then
  tokens = tokens - 1
  allowed = 1
else
  retry = (1 - tokens) / rate
end
redis.call('HSET', key, 'tokens', tokens, 'ts', now)
redis.call('EXPIRE', key, math.ceil(burst / rate) + 1)
return {allowed, tostring(retry)}
"""


class RateLimiter(Protocol):
    def allow(self, key: str) -> tuple[bool, float]: ...


class MemoryRateLimiter:
    def __init__(self, per_minute: int = 120, burst: int | None = None, clock=time.monotonic):
        self.rate = per_minute / 60.0
        self.burst = float(burst or max(10, per_minute // 2))
        self.clock = clock
        self._b: dict[str, tuple[float, float]] = {}
        self._lock = threading.Lock()

    def allow(self, key: str) -> tuple[bool, float]:
        now = self.clock()
        with self._lock:
            tokens, ts = self._b.get(key, (self.burst, now))
            tokens = min(self.burst, tokens + (now - ts) * self.rate)
            if tokens >= 1:
                self._b[key] = (tokens - 1, now)
                return True, 0.0
            self._b[key] = (tokens, now)
            return False, (1 - tokens) / self.rate


class RedisRateLimiter:
    def __init__(self, client, per_minute: int = 120, burst: int | None = None, prefix: str = "rl:"):
        self.client = client
        self.rate = per_minute / 60.0
        self.burst = float(burst or max(10, per_minute // 2))
        self.prefix = prefix
        self._script = client.register_script(LUA)

    def allow(self, key: str) -> tuple[bool, float]:
        try:
            allowed, retry = self._script(keys=[self.prefix + key], args=[self.rate, self.burst, time.time()])
            return bool(int(allowed)), float(retry)
        except Exception:  # noqa: BLE001 - Redis down: fail open, but only for rate limiting
            return True, 0.0
