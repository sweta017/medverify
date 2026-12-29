"""Safely read the text of a web article sent by a user."""
import ipaddress
import re
import socket
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse

import httpx

MAX_BYTES = 1_000_000


def is_safe_url(url: str) -> bool:
    """Allow only normal public web addresses (blocks attacks on internal servers)."""
    try:
        parts = urlparse(url)
        if parts.scheme not in ("http", "https") or parts.port not in (None, 80, 443):
            return False
        addresses = socket.getaddrinfo(parts.hostname, None)
        return all(ipaddress.ip_address(a[4][0]).is_global for a in addresses)
    except (OSError, ValueError, TypeError):
        return False


class _Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.skip = 0
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "nav", "footer"):
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style", "nav", "footer") and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip and data.strip():
            self.parts.append(data.strip())


def article_text(url: str) -> str:
    """Return the article text, or an empty string if it cannot be read."""
    if re.search(r"(instagram|linkedin|facebook|youtube|youtu\.be|tiktok)", urlparse(url).netloc):
        return ""
    for _ in range(4):  # follow at most 3 redirects, checking each one
        if not is_safe_url(url):
            return ""
        with httpx.stream("GET", url, timeout=15, headers={"User-Agent": "MedVerify/0.1"}) as r:
            if r.is_redirect:
                url = urljoin(url, r.headers.get("location", ""))
                continue
            if r.status_code != 200 or "text/html" not in r.headers.get("content-type", ""):
                return ""
            body = b""
            for chunk in r.iter_bytes():
                body += chunk
                if len(body) > MAX_BYTES:
                    break
        parser = _Text()
        parser.feed(body.decode("utf-8", errors="ignore"))
        return " ".join(parser.parts)[:6000]
    return ""
