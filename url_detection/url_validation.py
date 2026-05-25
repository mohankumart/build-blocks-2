"""
URL validation utilities.
"""

import re
from urllib.parse import urlparse


def is_valid_url(url):
    """
    Check if a URL is valid and well-formed.

    Args:
        url: URL string to validate

    Returns:
        bool: True if valid, False otherwise
    """
    if not url or not isinstance(url, str):
        return False

    # Remove whitespace
    url = url.strip()

    # Check minimum length
    if len(url) < 4:
        return False

    # Add http:// if no scheme present
    if not url.startswith(('http://', 'https://')):
        url = 'http://' + url

    try:
        result = urlparse(url)

        # Must have a scheme and netloc (domain)
        if not result.scheme or not result.netloc:
            return False

        # Check if domain contains at least one dot (e.g., example.com)
        # or is localhost
        if '.' not in result.netloc and result.netloc != 'localhost':
            return False

        return True

    except Exception:
        return False


def normalize_url_for_validation(url):
    """
    Normalize URL for validation by adding scheme if missing.

    Args:
        url: URL string

    Returns:
        str: Normalized URL
    """
    if not url:
        return url

    url = url.strip()

    if not url.startswith(('http://', 'https://')):
        url = 'http://' + url

    return url
