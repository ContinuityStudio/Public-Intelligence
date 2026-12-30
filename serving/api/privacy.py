"""Keeps what people type, and who they are, out of the server log."""

from __future__ import annotations

import logging


class NoPersonalLog(logging.Filter):
    """Uvicorn logs the client address and the whole URL. This drops the address and the query string."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.args, tuple) and len(record.args) == 5:
            _, method, path, version, status = record.args
            record.args = ("-", method, str(path).split("?", 1)[0], version, status)
        return True


def clean_access_log() -> None:
    log = logging.getLogger("uvicorn.access")
    if not any(isinstance(f, NoPersonalLog) for f in log.filters):
        log.addFilter(NoPersonalLog())
