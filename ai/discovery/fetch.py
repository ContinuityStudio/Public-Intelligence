"""Fetches a public page under the rules of pi_platform/candidates/allowlist.yaml (SEED-05).

Every request goes through `PoliteFetcher.get`, and `requested` keeps each address that was sent, so a
test can prove that no other host was asked. Redirects are followed one step at a time, because a redirect
can leave the allowlist.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import httpx
import yaml
from pydantic import BaseModel, ConfigDict

from pi_platform.config import allowlist_path, user_agent

REDIRECTS = {301, 302, 303, 307, 308}
LONGEST_WAIT = 120  # seconds. A site that asks for a longer pause between requests is left alone.


class NotFetched(RuntimeError):
    """The rules do not allow this request, or the site did not answer with a usable page."""


class Defaults(BaseModel):
    model_config = ConfigDict(extra="forbid")

    min_seconds_between_requests: float
    max_requests_per_search: int
    timeout_seconds: float
    max_bytes: int
    obey_robots_txt: bool


class Domain(BaseModel):
    model_config = ConfigDict(extra="forbid")

    domain: str
    reason: str


class Catalogue(BaseModel):
    """A data portal with a search of its own (OGC API Records, as ArcGIS Hub has)."""

    model_config = ConfigDict(extra="forbid")

    publisher: str
    search: str
    page: str


class Allowlist(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: int
    defaults: Defaults
    domains: list[Domain]
    catalogues: list[Catalogue] = []

    def allows(self, url: str) -> bool:
        parts = urlsplit(url)
        try:
            port = parts.port
        except ValueError:
            return False
        host = (parts.hostname or "").rstrip(".").lower()
        return (parts.scheme == "https" and port in (None, 443) and not parts.username and not parts.password
                and any(host == d.domain or host.endswith(f".{d.domain}") for d in self.domains))


def load_allowlist(path: Path | None = None) -> Allowlist:
    return Allowlist.model_validate(yaml.safe_load((path or allowlist_path()).read_text(encoding="utf-8")))


@dataclass(frozen=True)
class Page:
    url: str
    status: int
    content: bytes
    media_type: str


@dataclass
class PoliteFetcher:
    allowlist: Allowlist
    client: httpx.Client
    sleep: Callable[[float], None] = time.sleep
    clock: Callable[[], float] = time.monotonic
    requested: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self._left = self.allowlist.defaults.max_requests_per_search
        self._robots: dict[str, RobotFileParser] = {}
        self._last: dict[str, float] = {}
        self._pages: dict[str, Page] = {}

    def new_search(self) -> None:
        """A new search may send its own requests. Waiting times and robots.txt carry over."""
        self._left = self.allowlist.defaults.max_requests_per_search

    def get(self, url: str) -> Page:
        """The page behind an address. A page that this run already has is not asked for again."""
        if url not in self._pages:
            self._pages[url] = self._follow(url, robots=True)
        return self._pages[url]

    def _follow(self, url: str, robots: bool) -> Page:
        while True:
            if not self.allowlist.allows(url):
                raise NotFetched(f"not on the allowlist: {url}")
            if robots and self.allowlist.defaults.obey_robots_txt:
                rules = self._rules(url)
                if not rules.can_fetch(user_agent(), url):
                    raise NotFetched(f"robots.txt does not allow {url}")
            page, to = self._send(url)
            if to is None:
                return page
            url = urljoin(url, to)

    def _rules(self, url: str) -> RobotFileParser:
        host = urlsplit(url).netloc.lower()
        if host not in self._robots:
            page = self._follow(f"https://{host}/robots.txt", robots=False)
            rules = RobotFileParser()
            if page.status in (404, 410):
                rules.parse([])  # the site answered that it has no such file, so it sets no rules
            elif page.status == 200 and "html" not in page.media_type:
                rules.parse(page.content.decode("utf-8", errors="replace").splitlines())
            else:
                raise NotFetched(f"robots.txt of {host} cannot be read (status {page.status})")
            self._robots[host] = rules
        return self._robots[host]

    def _wait(self, host: str) -> None:
        rules = self._robots.get(host)
        asked = float((rules and rules.crawl_delay(user_agent())) or 0)
        if asked > LONGEST_WAIT:
            raise NotFetched(f"{host} asks for {asked:.0f} seconds between requests")
        pause = max(asked, self.allowlist.defaults.min_seconds_between_requests)
        if host in self._last:
            self.sleep(max(0.0, self._last[host] + pause - self.clock()))

    def _send(self, url: str) -> tuple[Page, str | None]:
        """One request. Returns the page, and where it redirects to."""
        rules, host = self.allowlist.defaults, urlsplit(url).netloc.lower()
        if self._left <= 0:
            raise NotFetched(f"this search used its {rules.max_requests_per_search} requests")
        self._wait(host)
        self._left -= 1
        self.requested.append(url)
        started, body = self.clock(), bytearray()
        try:
            with self.client.stream("GET", url, headers={"User-Agent": user_agent()}, follow_redirects=False,
                                    timeout=rules.timeout_seconds) as res:
                if res.status_code in REDIRECTS and "location" in res.headers:
                    return Page(url, res.status_code, b"", ""), res.headers["location"]
                for chunk in res.iter_bytes():
                    body += chunk
                    if len(body) > rules.max_bytes:
                        raise NotFetched(f"larger than {rules.max_bytes} bytes: {url}")
                    if self.clock() - started > 4 * rules.timeout_seconds:
                        raise NotFetched(f"too slow: {url}")
                media = res.headers.get("content-type", "").split(";")[0].strip().lower()
                return Page(url, res.status_code, bytes(body), media), None
        except httpx.HTTPError as exc:
            raise NotFetched(f"{type(exc).__name__}: {url}") from exc
        finally:
            self._last[host] = self.clock()
