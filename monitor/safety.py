"""Decides whether a URL is safe to call (protection against SSRF)."""
import ipaddress
import socket
from urllib.parse import urlsplit

INVALID_URL = "Invalid URL"
NOT_ALLOWED = "This address is not allowed"
UNREACHABLE = "Could not reach the server"

# IPv6 ranges that can carry a hidden IPv4 address.
EXTRA_BLOCKED = [ipaddress.ip_network(n) for n in ("64:ff9b::/96", "2002::/16", "2001::/32")]


class UnsafeURL(Exception):
    pass


def is_public_ip(text):
    ip = ipaddress.ip_address(text.split("%")[0])
    if ip.version == 6 and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    if any(ip.version == net.version and ip in net for net in EXTRA_BLOCKED):
        return False
    return ip.is_global and not ip.is_multicast


def resolve(url):
    """Return (parts, host, port, ip) for a safe URL, or raise UnsafeURL."""
    try:
        parts = urlsplit(url)
        port = parts.port
        host = parts.hostname
        if parts.scheme not in ("http", "https") or not host or "@" in parts.netloc:
            raise UnsafeURL(INVALID_URL)
        host = host.encode("idna").decode("ascii")
    except (ValueError, UnicodeError):
        raise UnsafeURL(INVALID_URL)
    if port is None:
        port = 443 if parts.scheme == "https" else 80

    try:
        found = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except (OSError, UnicodeError):
        raise UnsafeURL(UNREACHABLE)

    addresses = [item[4][0] for item in found]
    # Every address of the name must be public.
    if not addresses or not all(is_public_ip(a) for a in addresses):
        raise UnsafeURL(NOT_ALLOWED)
    return parts, host, port, addresses[0]
