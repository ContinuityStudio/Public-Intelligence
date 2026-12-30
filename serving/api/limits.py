"""A rate limit that does not store who is asking (PLT-31).

The sender's address is turned into a code with a random key, and only the code is counted. The key
and all counts live in memory and are thrown away when the time window ends, so nobody can turn a
code back into an address or follow a sender from one window to the next.

Each server process counts on its own. Behind a proxy, run uvicorn with `--proxy-headers` and
`--forwarded-allow-ips`, or every sender looks the same. A second limit covers all senders together.
"""

from __future__ import annotations

import hashlib
import secrets
import threading
import time
from collections import Counter
from collections.abc import Callable


class RateLimit:
    def __init__(self, per_sender: int, overall: int, seconds: int, clock: Callable[[], float] = time.monotonic):
        self.per_sender, self.overall, self.seconds, self._clock = per_sender, overall, seconds, clock
        self._lock = threading.Lock()
        self._new_window()

    def _new_window(self) -> None:
        self._ends = self._clock() + self.seconds
        self._key, self._counts, self._total = secrets.token_bytes(32), Counter(), 0

    def allow(self, sender: str) -> int:
        """0 when the request may go on, otherwise the number of seconds to wait."""
        with self._lock:
            if self._clock() >= self._ends:
                self._new_window()
            code = hashlib.blake2b(sender.encode(), key=self._key, digest_size=16).digest()
            if self._counts[code] >= self.per_sender or self._total >= self.overall:
                return max(1, int(self._ends - self._clock()) + 1)
            self._counts[code] += 1
            self._total += 1
            return 0
