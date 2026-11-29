"""URL validation and SSRF protection for user-submitted scan targets."""

from __future__ import annotations

import ipaddress
import socket
from dataclasses import dataclass
from typing import Iterable
from urllib.parse import urljoin, urlparse, urlunparse

from app.config import get_settings

BLOCKED_HOSTNAMES = frozenset(
    {
        "localhost",
        "localhost.localdomain",
        "metadata.google.internal",
        "metadata.google",
        "instance-data",
        "metadata",
        "kubernetes",
        "kubernetes.default",
        "kubernetes.default.svc",
    }
)

BLOCKED_SUFFIXES = (".localhost", ".local", ".internal", ".lan", ".home", ".corp", ".private")

# Cloud metadata and well-known management addresses
BLOCKED_LITERAL_IPS = frozenset(
    {
        ipaddress.ip_address("169.254.169.254"),
        ipaddress.ip_address("169.254.170.2"),
        ipaddress.ip_address("100.100.100.200"),
        ipaddress.ip_address("fd00:ec2::254"),
    }
)

ALLOWED_SCHEMES = frozenset({"http", "https"})
PRODUCTION_PORTS = frozenset({80, 443})


class URLSafetyError(Exception):
    """Raised when a URL must not be scanned."""

    def __init__(self, message: str, *, code: str = "url_rejected") -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class ValidatedURL:
    original: str
    normalized: str
    hostname: str
    port: int | None
    scheme: str
    resolved_ips: tuple[str, ...]


def _hostname_is_ip(host: str) -> bool:
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return False


def _unwrap_ip(ip: ipaddress.IPv4Address | ipaddress.IPv6Address):
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        return ip.ipv4_mapped
    if isinstance(ip, ipaddress.IPv6Address) and ip.sixtofour is not None:
        return ip.sixtofour
    return ip


def is_ip_blocked(ip: ipaddress.IPv4Address | ipaddress.IPv6Address, *, allow_private: bool) -> bool:
    ip = _unwrap_ip(ip)
    if ip in BLOCKED_LITERAL_IPS:
        return True
    if ip.is_unspecified:
        return True
    if allow_private:
        # Metadata remains blocked even when private targets are allowed for local tests.
        return ip in BLOCKED_LITERAL_IPS
    if ip.is_loopback or ip.is_private or ip.is_link_local or ip.is_reserved or ip.is_multicast:
        return True
    if isinstance(ip, ipaddress.IPv4Address):
        if ip in ipaddress.ip_network("0.0.0.0/8"):
            return True
        if ip in ipaddress.ip_network("100.64.0.0/10"):
            return True
        if ip in ipaddress.ip_network("192.0.0.0/24"):
            return True
        if ip in ipaddress.ip_network("192.0.2.0/24"):
            return True
        if ip in ipaddress.ip_network("198.51.100.0/24"):
            return True
        if ip in ipaddress.ip_network("203.0.113.0/24"):
            return True
        if ip in ipaddress.ip_network("255.255.255.255/32"):
            return True
    if isinstance(ip, ipaddress.IPv6Address):
        if ip in ipaddress.ip_network("::/128"):
            return True
        if ip in ipaddress.ip_network("fc00::/7"):  # unique local
            return True
        if ip in ipaddress.ip_network("2001:db8::/32"):
            return True
    return False


def resolve_host_ips(hostname: str) -> list[ipaddress.IPv4Address | ipaddress.IPv6Address]:
    try:
        infos = socket.getaddrinfo(hostname, None, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise URLSafetyError(f"DNS resolution failed for host '{hostname}'", code="dns_failure") from exc

    ips: list[ipaddress.IPv4Address | ipaddress.IPv6Address] = []
    seen: set[str] = set()
    for info in infos:
        sockaddr = info[4]
        if not sockaddr:
            continue
        ip_str = sockaddr[0]
        if "%" in ip_str:
            ip_str = ip_str.split("%", 1)[0]
        if ip_str in seen:
            continue
        seen.add(ip_str)
        try:
            ips.append(ipaddress.ip_address(ip_str))
        except ValueError:
            continue
    if not ips:
        raise URLSafetyError(f"No addresses resolved for host '{hostname}'", code="dns_empty")
    return ips


def _check_hostname_policy(hostname: str, *, allow_private: bool) -> None:
    host_lower = hostname.strip().lower().rstrip(".")
    if not host_lower:
        raise URLSafetyError("URL hostname is missing", code="invalid_url")

    if host_lower in BLOCKED_HOSTNAMES or host_lower.endswith(BLOCKED_SUFFIXES):
        raise URLSafetyError(f"Hostname '{hostname}' is not allowed", code="blocked_hostname")

    if host_lower.isdigit():
        try:
            packed = ipaddress.IPv4Address(int(host_lower))
            if is_ip_blocked(packed, allow_private=allow_private):
                raise URLSafetyError(f"IP address '{packed}' is not allowed", code="blocked_ip")
        except (ValueError, OverflowError):
            pass

    if _hostname_is_ip(host_lower):
        ip = ipaddress.ip_address(host_lower)
        if is_ip_blocked(ip, allow_private=allow_private):
            raise URLSafetyError(f"IP address '{ip}' is not allowed", code="blocked_ip")


def assert_resolved_ips_safe(hostname: str, *, allow_private: bool) -> list[str]:
    _check_hostname_policy(hostname, allow_private=allow_private)
    if _hostname_is_ip(hostname):
        ip = ipaddress.ip_address(hostname)
        if is_ip_blocked(ip, allow_private=allow_private):
            raise URLSafetyError(f"IP address '{ip}' is not allowed", code="blocked_ip")
        return [str(ip)]

    ips = resolve_host_ips(hostname)
    for ip in ips:
        if is_ip_blocked(ip, allow_private=allow_private):
            raise URLSafetyError(
                f"Host '{hostname}' resolves to disallowed address {ip}",
                code="blocked_ip",
            )
    return [str(ip) for ip in ips]


def assert_host_allowlisted(hostname: str) -> None:
    settings = get_settings()
    allowed = settings.scan_allowed_host_list
    if not settings.scan_safe_mode:
        return
    if not allowed:
        raise URLSafetyError(
            "Safe scan mode is enabled and no SCAN_ALLOWED_HOSTS allowlist is configured. "
            "Arbitrary URL scanning is disabled.",
            code="safe_mode",
        )
    host = hostname.lower().rstrip(".")
    if host not in allowed and not any(host.endswith("." + h) for h in allowed):
        raise URLSafetyError(
            f"Host '{hostname}' is not on the scan allowlist. Production uses a host allowlist "
            "because this environment cannot isolate scanner egress at the network layer.",
            code="host_not_allowlisted",
        )


def normalize_scan_url(raw: str) -> ValidatedURL:
    stripped = raw.strip()
    if not stripped:
        raise URLSafetyError("URL is empty", code="invalid_url")

    parsed = urlparse(stripped)
    if not parsed.scheme:
        raise URLSafetyError("URL must include http:// or https://", code="invalid_scheme")
    scheme = parsed.scheme.lower()
    if scheme not in ALLOWED_SCHEMES:
        raise URLSafetyError(f"Protocol '{parsed.scheme}' is not supported", code="invalid_scheme")

    if parsed.username or parsed.password:
        raise URLSafetyError("URLs with embedded credentials are not allowed", code="credentials_forbidden")

    hostname = parsed.hostname
    if not hostname:
        raise URLSafetyError("URL hostname is missing", code="invalid_url")

    port = parsed.port
    if port is not None and not (1 <= port <= 65535):
        raise URLSafetyError("URL port is out of range", code="invalid_url")

    settings = get_settings()
    if settings.environment == "production" or settings.scan_restrict_ports:
        effective_port = port if port is not None else (443 if scheme == "https" else 80)
        if effective_port not in PRODUCTION_PORTS:
            raise URLSafetyError("Only ports 80 and 443 are allowed", code="blocked_port")

    if settings.environment == "production" and settings.scan_allow_private_targets:
        raise URLSafetyError(
            "SCAN_ALLOW_PRIVATE_TARGETS cannot be enabled in production",
            code="misconfigured",
        )

    assert_host_allowlisted(hostname)

    netloc = hostname if port is None else f"{hostname}:{port}"
    normalized = urlunparse((scheme, netloc, parsed.path or "/", parsed.params, parsed.query, ""))

    resolved = assert_resolved_ips_safe(hostname, allow_private=settings.scan_allow_private_targets)

    return ValidatedURL(
        original=stripped,
        normalized=normalized,
        hostname=hostname.lower(),
        port=port,
        scheme=scheme,
        resolved_ips=tuple(resolved),
    )


def revalidate_hostname(hostname: str, previous_ips: Iterable[str] | None = None) -> list[str]:
    """Resolve again after navigation to reduce (not eliminate) DNS rebinding / TOCTOU."""
    settings = get_settings()
    current = assert_resolved_ips_safe(hostname, allow_private=settings.scan_allow_private_targets)
    if previous_ips:
        before = set(previous_ips)
        after = set(current)
        if before and after.isdisjoint(before):
            raise URLSafetyError(
                f"DNS answers for '{hostname}' changed during the scan",
                code="dns_changed",
            )
    return current


def validate_request_url(
    url: str,
    *,
    allowed_hostnames: Iterable[str],
    allow_private: bool,
) -> None:
    parsed = urlparse(url)
    scheme = (parsed.scheme or "").lower()
    if scheme in {"data", "blob", "about"}:
        return
    if scheme and scheme not in ALLOWED_SCHEMES:
        raise URLSafetyError(f"Blocked request protocol: {scheme}", code="blocked_request")
    if parsed.username or parsed.password:
        raise URLSafetyError("Blocked request with credentials", code="credentials_forbidden")

    hostname = parsed.hostname
    if not hostname:
        raise URLSafetyError("Blocked request without hostname", code="blocked_request")

    allowed = {h.lower() for h in allowed_hostnames}
    if hostname.lower() not in allowed:
        raise URLSafetyError(f"Host '{hostname}' is outside scan scope", code="host_not_allowed")

    settings = get_settings()
    if settings.scan_restrict_ports or settings.environment == "production":
        port = parsed.port if parsed.port is not None else (443 if scheme == "https" else 80)
        if port not in PRODUCTION_PORTS:
            raise URLSafetyError("Blocked request port", code="blocked_port")

    assert_resolved_ips_safe(hostname, allow_private=allow_private)


def validate_redirect_target(redirect_url: str, base_url: str, *, allow_private: bool) -> str:
    absolute = urljoin(base_url, redirect_url)
    parsed = urlparse(absolute)
    if parsed.scheme.lower() not in ALLOWED_SCHEMES:
        raise URLSafetyError("Redirect to disallowed protocol", code="redirect_blocked")
    validate_request_url(absolute, allowed_hostnames=[parsed.hostname or ""], allow_private=allow_private)
    return absolute