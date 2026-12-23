"""Bounded extraction from PDFs and direct public HTTP(S) connections."""
import ipaddress
import socket
import threading
import time
from urllib.parse import urljoin, urlsplit

import urllib3
from bs4 import BeautifulSoup
from fastapi import HTTPException

from .analysis import MAX_TEXT

PDF_LIMIT = 5 * 1024 * 1024
WEB_LIMIT = 2 * 1024 * 1024
PDF_LOCK = threading.Lock()


def pdf_text(data):
    import pymupdf
    if len(data) > PDF_LIMIT:
        raise HTTPException(413, "PDF exceeds 5 MiB.")
    if not data.startswith(b"%PDF-"):
        raise HTTPException(415, "Expected a PDF file.")
    try:
        with PDF_LOCK, pymupdf.open(stream=data, filetype="pdf") as doc:
            if doc.needs_pass:
                raise HTTPException(422, "Password-protected PDFs are unsupported.")
            if len(doc) > 100:
                raise HTTPException(413, "PDF exceeds 100 pages.")
            parts, size = [], 0
            for page in doc:
                for block in page.get_text("blocks", sort=True):
                    if block[6] == 0:
                        parts.append(" ".join(block[4].split()))
                        size += len(parts[-1])
                        if size > MAX_TEXT:
                            raise HTTPException(413, "PDF text is too long.")
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(422, "Could not read this PDF.") from exc
    text = "\n".join(parts)
    if not text.strip():
        raise HTTPException(422, "No selectable text. Scanned PDFs require OCR.")
    return text


def destination(url):
    if len(url) > 4096 or "\\" in url or any(ord(c) < 33 for c in url):
        raise ValueError
    u = urlsplit(url)
    if u.scheme not in ("http", "https") or not u.hostname or u.username is not None:
        raise ValueError
    port = 443 if u.scheme == "https" else 80
    host = u.hostname.encode("idna").decode("ascii").rstrip(".")
    if u.port not in (port, None) or "%" in host or host == "localhost" or host.endswith(".localhost"):
        raise ValueError
    addresses = [ipaddress.ip_address(res[4][0])
                 for res in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)]
    for addr in addresses:
        if (not addr.is_global or addr.is_multicast or addr.is_reserved
                or addr.is_loopback or addr.is_link_local or addr.is_unspecified
                or (addr.version == 6 and (addr.ipv4_mapped or addr.sixtofour or addr.teredo))):
            raise ValueError
    if not addresses:
        raise ValueError
    return u, host, str(min(addresses, key=lambda ip: ip.version))


def url_text(url):
    deadline = time.monotonic() + 15
    try:
        for _ in range(4):
            u, host, address = destination(url)
            if time.monotonic() >= deadline:
                raise TimeoutError
            # Pin the socket to a checked address. Keep the requested name for TLS and HTTP.
            pool = (urllib3.HTTPSConnectionPool(address, server_hostname=host, assert_hostname=host)
                    if u.scheme == "https" else urllib3.HTTPConnectionPool(address))
            path = (u.path or "/") + ("?" + u.query if u.query else "")
            with pool:
                res = pool.urlopen("GET", path, redirect=False, retries=False, preload_content=False,
                    headers={"Host": f"[{host}]" if ":" in host else host, "Accept-Encoding": "identity"},
                    timeout=urllib3.Timeout(connect=4, read=5))
                try:
                    if res.status in (301, 302, 303, 307, 308) and res.headers.get("Location"):
                        url = urljoin(url, res.headers["Location"])
                        continue
                    mime = res.headers.get("Content-Type", "").split(";")[0].lower().strip()
                    if res.status != 200 or mime not in ("text/html", "text/plain", "application/xhtml+xml"):
                        raise HTTPException(422, "Expected a readable policy web page. Try pasting text.")
                    if res.headers.get("Content-Encoding", "identity").lower() != "identity":
                        raise HTTPException(422, "Compressed page unsupported. Try pasting text.")
                    data = bytearray()
                    for chunk in res.stream(16384, decode_content=False):
                        if time.monotonic() > deadline:
                            raise TimeoutError
                        data.extend(chunk)
                        if len(data) > WEB_LIMIT:
                            raise HTTPException(413, "Page exceeds 2 MiB.")
                finally:
                    res.close()
            if mime == "text/plain":
                return data.decode("utf8", errors="replace"), host.removeprefix("www.")
            soup = BeautifulSoup(bytes(data), "html.parser")
            for elem in soup.select("script,style,noscript,nav,footer,header,svg,form"):
                elem.decompose()
            main = soup.find("main") or soup.find("article") or soup
            for elem in main.select("p,li,div,br,h1,h2,h3,tr"):
                elem.insert_before("\n")
                elem.insert_after("\n")
            site = soup.find("meta", attrs={"property": "og:site_name"})
            published_name = str(site.get("content", "")).strip() if site else ""
            return main.get_text(" "), published_name[:120] or host.removeprefix("www.")
        raise HTTPException(422, "Too many redirects.")
    except ValueError as exc:
        raise HTTPException(422, "Use a public HTTP or HTTPS URL on its default port.") from exc
    except urllib3.exceptions.NewConnectionError as exc:
        raise HTTPException(502, "Could not connect to the policy website.") from exc
    except (TimeoutError, urllib3.exceptions.TimeoutError) as exc:
        raise HTTPException(504, "Policy request timed out.") from exc
    except (OSError, urllib3.exceptions.HTTPError) as exc:
        raise HTTPException(502, "Could not fetch the policy. Try pasting text.") from exc
