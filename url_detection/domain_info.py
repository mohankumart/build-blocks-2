"""
Domain information gathering: SSL certificate lookups.
"""

import ssl
import socket
from datetime import datetime, timezone
from functools import lru_cache
from urllib.parse import urlparse

from config import SSL_CACHE_SIZE, SSL_TIMEOUT


# =========================================================
# SSL CERTIFICATE
# =========================================================

@lru_cache(maxsize=SSL_CACHE_SIZE)
def get_ssl_certificate_info_cached(domain):
    """Cached version of get_ssl_certificate_age."""
    return get_ssl_certificate_age(domain)


def get_ssl_certificate_age(url_or_domain, timeout_seconds=SSL_TIMEOUT):
    """
    Get SSL certificate issue date and calculate age.

    Args:
        url_or_domain: Full URL or just domain
        timeout_seconds: Timeout for SSL connection

    Returns:
        dict with SSL certificate info, or None if fails
    """
    try:
        # Extract domain from URL
        if url_or_domain.startswith(('http://', 'https://')):
            parsed = urlparse(url_or_domain)
            domain = parsed.netloc
        else:
            domain = url_or_domain

        # Remove www prefix
        if domain.startswith('www.'):
            domain = domain[4:]

        # Get SSL certificate with timeout
        context = ssl.create_default_context()
        with socket.create_connection((domain, 443), timeout=timeout_seconds) as sock:
            with context.wrap_socket(sock, server_hostname=domain) as ssock:
                cert = ssock.getpeercert()

        # Parse dates
        not_before = cert.get('notBefore')
        not_after = cert.get('notAfter')
        issuer = dict(x[0] for x in cert.get('issuer', []))
        issuer_name = issuer.get('organizationName', 'Unknown')

        if not_before:
            # Parse SSL date format: 'Jan  1 00:00:00 2025 GMT'
            issue_date = datetime.strptime(not_before, '%b %d %H:%M:%S %Y %Z')
            issue_date = issue_date.replace(tzinfo=timezone.utc)

            now = datetime.now(timezone.utc)
            age_days = (now - issue_date).days

            # Calculate expiry days
            expiry_days = None
            if not_after:
                expiry_date = datetime.strptime(not_after, '%b %d %H:%M:%S %Y %Z')
                expiry_date = expiry_date.replace(tzinfo=timezone.utc)
                expiry_days = (expiry_date - now).days

            return {
                'ssl_issue_date': issue_date.strftime('%Y-%m-%d'),
                'ssl_age_days': age_days,
                'ssl_expiry_days': expiry_days,
                'ssl_issuer': issuer_name
            }

        return None

    except Exception:
        return None
