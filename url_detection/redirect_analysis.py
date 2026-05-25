"""
Redirect chain analysis with SSRF protection.
"""

import socket
import ipaddress
import requests
from urllib.parse import urlparse

from config import MAX_REDIRECTS, REDIRECT_TIMEOUT


# =========================================================
# SSRF PROTECTION
# =========================================================

def is_private_ip(ip_str):
    """
    Check if IP address is private/internal.

    Args:
        ip_str: IP address string

    Returns:
        bool: True if private, False otherwise
    """
    try:
        ip = ipaddress.ip_address(ip_str)
        return ip.is_private or ip.is_loopback or ip.is_link_local
    except ValueError:
        return False


def is_safe_url(url):
    """
    Check if URL is safe to fetch (SSRF protection).

    Args:
        url: URL to check

    Returns:
        bool: True if safe, False if potentially dangerous
    """
    try:
        parsed = urlparse(url)
        hostname = parsed.hostname

        if not hostname:
            return False

        # Resolve hostname to IP
        ip = socket.gethostbyname(hostname)

        # Block private/internal IPs
        if is_private_ip(ip):
            return False

        return True

    except Exception:
        return False


# =========================================================
# REDIRECT ANALYSIS
# =========================================================

def analyze_redirects(url, max_redirects=MAX_REDIRECTS, timeout=REDIRECT_TIMEOUT):
    """
    Follow redirect chain and return all URLs.

    Args:
        url: Starting URL
        max_redirects: Maximum redirects to follow
        timeout: Timeout for each request

    Returns:
        list: Chain of URLs (including original), or empty list on error
    """
    # SSRF protection
    if not is_safe_url(url):
        return []

    chain = []

    try:
        session = requests.Session()
        session.max_redirects = max_redirects

        # Use a custom adapter to track redirects
        response = session.get(
            url,
            allow_redirects=True,
            timeout=timeout,
            verify=False  # Skip SSL verification for analysis
        )

        # Get redirect chain from history
        chain.append(url)

        for resp in response.history:
            chain.append(resp.url)

        # Add final URL
        if response.url not in chain:
            chain.append(response.url)

        return chain

    except Exception:
        # Return at least the original URL
        return [url] if not chain else chain


def is_cross_domain_redirect(original_url, final_url):
    """
    Check if redirect crosses domain boundaries.

    Args:
        original_url: Starting URL
        final_url: Final URL after redirects

    Returns:
        bool: True if cross-domain, False otherwise
    """
    try:
        original_domain = urlparse(original_url).netloc
        final_domain = urlparse(final_url).netloc

        # Remove www prefix for comparison
        original_clean = original_domain.replace('www.', '')
        final_clean = final_domain.replace('www.', '')

        return original_clean != final_clean

    except Exception:
        return False
