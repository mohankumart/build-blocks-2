"""
Domain information utilities: SSL certificate age and WHOIS domain age.
"""

import socket
import ssl
import ipaddress
import whois
import concurrent.futures
from urllib.parse import urlparse
from datetime import datetime, timezone
from functools import lru_cache

from config import DOMAIN_AGE_CACHE_SIZE, SSL_CACHE_SIZE, WHOIS_TIMEOUT, SSL_TIMEOUT


# =========================================================
# SSL CERTIFICATE AGE
# =========================================================

@lru_cache(maxsize=SSL_CACHE_SIZE)
def get_ssl_certificate_info_cached(hostname: str) -> dict | None:
    """
    Cached SSL certificate lookup.
    Returns dict with issue_date, age_days, and issuer, or None if unavailable.
    """
    print(f"[SSL] Checking certificate for: {hostname}")

    try:
        # Skip IP addresses
        try:
            ipaddress.ip_address(hostname)
            print(f"[SSL] Skipping IP address: {hostname}")
            return None
        except ValueError:
            pass  # Not an IP, proceed

        # Create SSL context
        context = ssl.create_default_context()

        # Connect and get certificate
        with socket.create_connection((hostname, 443), timeout=SSL_TIMEOUT) as sock:
            with context.wrap_socket(sock, server_hostname=hostname) as ssock:
                cert = ssock.getpeercert()

                not_before = cert.get('notBefore')
                not_after = cert.get('notAfter')

                if not not_before:
                    print(f"[SSL] No issue date in certificate for {hostname}")
                    return None

                # Parse dates (format: 'Apr 20 12:34:56 2026 GMT')
                issue_date = datetime.strptime(not_before, '%b %d %H:%M:%S %Y %Z')
                expiry_date = datetime.strptime(not_after, '%b %d %H:%M:%S %Y %Z')

                age_days = (datetime.now() - issue_date).days
                days_until_expiry = (expiry_date - datetime.now()).days

                # Extract issuer organization
                issuer = cert.get('issuer', ())
                issuer_org = "Unknown"
                for field in issuer:
                    for key, value in field:
                        if key == 'organizationName':
                            issuer_org = value
                            break

                result = {
                    "ssl_issue_date": issue_date.strftime("%Y-%m-%d"),
                    "ssl_age_days": age_days,
                    "ssl_expiry_days": days_until_expiry,
                    "ssl_issuer": issuer_org
                }

                print(f"[SSL] Result for {hostname}: {result}")
                return result

    except socket.timeout:
        print(f"[SSL] Connection timeout for {hostname}")
        return None
    except ssl.SSLError as e:
        print(f"[SSL] SSL error for {hostname}: {e}")
        return None
    except Exception as e:
        print(f"[SSL] Check failed for {hostname}: {type(e).__name__}: {e}")
        return None


def get_ssl_certificate_age(url: str) -> dict | None:
    """
    Get SSL certificate issue date and age in days.
    Much faster and more reliable than WHOIS lookups.

    Args:
        url: URL to check

    Returns:
        dict with ssl_issue_date, ssl_age_days, ssl_expiry_days, and ssl_issuer,
        or None if unavailable

    Note: Only works for HTTPS sites. Fast (~100ms) and reliable.
    """
    try:
        parsed = urlparse(url)
        hostname = parsed.netloc.lower().replace("www.", "")

        if not hostname:
            print(f"[SSL] No hostname extracted from URL: {url}")
            return None

        # If URL uses http://, try https:// version
        if parsed.scheme == 'http':
            print(f"[SSL] URL uses HTTP, attempting HTTPS for {hostname}")

        print(f"[SSL] Extracted hostname from '{url}': {hostname}")

        return get_ssl_certificate_info_cached(hostname)

    except Exception as e:
        print(f"[SSL] Error for {url}: {type(e).__name__}: {e}")
        return None


# =========================================================
# DOMAIN AGE (WHOIS)
# =========================================================

@lru_cache(maxsize=DOMAIN_AGE_CACHE_SIZE)
def get_domain_age_cached(hostname: str) -> dict | None:
    """
    Cached WHOIS lookup for domain age.
    Returns dict with creation_date and age_days, or None if unavailable.

    Note: Domain registration date can be misleading:
    - Domains can be transferred between owners
    - Shows original registration, not current ownership
    - Much slower than SSL certificate checks (2-10s vs 100ms)
    """
    print(f"[WHOIS] Looking up domain: {hostname}")

    try:
        # Skip IP addresses - WHOIS won't work
        try:
            ipaddress.ip_address(hostname)
            print(f"[WHOIS] Skipping IP address: {hostname}")
            return None
        except ValueError:
            pass  # Not an IP, proceed with WHOIS

        # Perform WHOIS query (no built-in timeout in python-whois)
        domain_info = whois.whois(hostname)
        creation_date = domain_info.creation_date

        # Sometimes WHOIS returns list
        if isinstance(creation_date, list):
            print(f"[WHOIS] Got list of dates for {hostname}: {creation_date}")
            creation_date = creation_date[0]

        if not creation_date:
            print(f"[WHOIS] No creation date found for {hostname}")
            return None

        print(f"[WHOIS] Found creation date for {hostname}: {creation_date}")

        # Handle timezone-aware vs naive datetime
        if creation_date.tzinfo is not None:
            # creation_date is timezone-aware, compare with aware datetime
            now = datetime.now(timezone.utc)
            # Convert creation_date to UTC if needed
            if creation_date.tzinfo != timezone.utc:
                creation_date = creation_date.astimezone(timezone.utc)
        else:
            # creation_date is naive, use naive datetime
            now = datetime.now()

        age_days = (now - creation_date).days

        result = {
            "domain_creation_date": creation_date.strftime("%Y-%m-%d"),
            "domain_age_days": age_days
        }

        print(f"[WHOIS] Result for {hostname}: {result}")
        return result

    except Exception as e:
        # Log but don't fail - WHOIS is unreliable
        print(f"[WHOIS] Lookup failed for {hostname}: {type(e).__name__}: {e}")
        return None


def extract_registered_domain(hostname: str) -> str:
    """
    Extract the registered domain from a hostname.

    Examples:
        hdfc-login.bank.in -> bank.in
        www.example.com -> example.com
        subdomain.example.co.uk -> example.co.uk

    Note: This is a simplified version. For production, use a library like 'tldextract'
    """
    # Known multi-part TLDs
    multi_part_tlds = [
        'co.uk', 'co.in', 'co.jp', 'com.au', 'net.au', 'org.au',
        'ac.uk', 'gov.uk', 'com.br', 'gov.in', 'co.za', 'org.za'
    ]

    parts = hostname.split('.')

    # Check for multi-part TLD
    if len(parts) >= 3:
        potential_tld = '.'.join(parts[-2:])
        if potential_tld in multi_part_tlds:
            # Return domain.tld.ctld (e.g., bank.co.in)
            if len(parts) >= 3:
                return '.'.join(parts[-3:])

    # Standard TLD - return last 2 parts
    if len(parts) >= 2:
        return '.'.join(parts[-2:])

    return hostname


def is_suspicious_subdomain(hostname: str, registered_domain: str) -> bool:
    """
    Check if subdomain contains suspicious patterns.

    Phishers often use legitimate brand names in subdomains:
    - paypal-login.evil.com
    - secure-amazon.phishing.net
    - hdfc-login.bank.in
    """
    if hostname == registered_domain:
        return False  # No subdomain

    subdomain = hostname.replace('.' + registered_domain, '')
    subdomain = subdomain.replace('www.', '')

    # Common brand names often used in phishing
    suspicious_keywords = [
        'paypal', 'amazon', 'google', 'microsoft', 'apple', 'facebook',
        'netflix', 'ebay', 'instagram', 'twitter', 'linkedin', 'yahoo',
        'login', 'signin', 'secure', 'account', 'verify', 'update',
        'banking', 'bank', 'hdfc', 'icici', 'sbi', 'chase', 'wellsfargo',
        'confirm', 'validation', 'suspended', 'locked', 'support'
    ]

    subdomain_lower = subdomain.lower()

    for keyword in suspicious_keywords:
        if keyword in subdomain_lower:
            return True

    return False


def analyze_subdomain(url: str) -> dict:
    """
    Analyze URL for suspicious subdomain patterns.

    This runs independently of WHOIS lookups, so we always get subdomain info
    even if the domain doesn't exist.

    Args:
        url: URL to analyze

    Returns:
        dict with registered_domain, full_hostname, and has_suspicious_subdomain
    """
    try:
        # Add scheme if missing for proper parsing
        if not url.startswith(("http://", "https://")):
            url = "https://" + url

        hostname = (
            urlparse(url)
            .netloc
            .lower()
            .replace("www.", "")
        )

        if not hostname:
            return {
                "registered_domain": None,
                "full_hostname": None,
                "has_suspicious_subdomain": False
            }

        # Extract registered domain
        registered_domain = extract_registered_domain(hostname)

        # Check for suspicious subdomain
        has_suspicious_subdomain = is_suspicious_subdomain(hostname, registered_domain)

        return {
            "registered_domain": registered_domain,
            "full_hostname": hostname,
            "has_suspicious_subdomain": has_suspicious_subdomain
        }

    except Exception as e:
        print(f"[Subdomain Analysis] Error for {url}: {e}")
        return {
            "registered_domain": None,
            "full_hostname": None,
            "has_suspicious_subdomain": False
        }


def get_domain_age(url: str, timeout_seconds: int = WHOIS_TIMEOUT) -> dict | None:
    """
    Get domain creation date and age in days with timeout protection.

    Args:
        url: URL to extract domain from
        timeout_seconds: Max time to wait for WHOIS (default 3s)

    Returns:
        dict with creation_date, age_days, and subdomain warning, or None if unavailable/timeout

    Note: This function can be slow (2-10s) and is unreliable:
    - WHOIS servers rate-limit requests
    - Domain transfers don't update registration date
    - Can show misleading dates (e.g., facebook.com registered before Facebook existed)
    - WHOIS only tracks registered domains, NOT subdomains
    - Consider using SSL certificate age instead for more relevant data
    """
    try:
        hostname = (
            urlparse(url)
            .netloc
            .lower()
            .replace("www.", "")
        )

        if not hostname:
            print(f"[WHOIS] No hostname extracted from URL: {url}")
            return None

        print(f"[WHOIS] Extracted hostname from '{url}': {hostname}")

        # Extract registered domain
        registered_domain = extract_registered_domain(hostname)
        print(f"[WHOIS] Registered domain: {registered_domain}")

        # Check for suspicious subdomain
        has_suspicious_subdomain = is_suspicious_subdomain(hostname, registered_domain)
        if has_suspicious_subdomain:
            print(f"[WHOIS] WARNING: Suspicious subdomain detected in {hostname}")

        # Use cached lookup with timeout wrapper
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(get_domain_age_cached, registered_domain)
            try:
                result = future.result(timeout=timeout_seconds)

                if result:
                    # Always add registered domain info
                    result["registered_domain"] = registered_domain
                    result["full_hostname"] = hostname

                    # Add warning flag if suspicious subdomain detected
                    if has_suspicious_subdomain:
                        result["has_suspicious_subdomain"] = True
                    else:
                        result["has_suspicious_subdomain"] = False

                return result

            except concurrent.futures.TimeoutError:
                print(f"[WHOIS] Timeout ({timeout_seconds}s) for {registered_domain}")
                return None

    except Exception as e:
        print(f"[WHOIS] Error for {url}: {type(e).__name__}: {e}")
        return None
