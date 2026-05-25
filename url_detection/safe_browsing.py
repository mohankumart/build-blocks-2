import requests
import json
import os
import time
from datetime import datetime, timedelta
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

API_KEY = os.getenv("GOOGLE_SAFE_BROWSING_API_KEY")

# Cache configuration
CACHE_TTL_HOURS = 24
_cache = {}

# Rate limiting configuration
MAX_REQUESTS_PER_MINUTE = 10
_request_timestamps = []


def _is_cache_valid(cache_entry):
    """Check if a cache entry is still valid based on TTL."""
    if not cache_entry:
        return False
    expiry_time = cache_entry.get("expires_at")
    return expiry_time and datetime.now() < expiry_time


def _get_from_cache(url):
    """Retrieve a cached result if valid."""
    cache_entry = _cache.get(url)
    if _is_cache_valid(cache_entry):
        return cache_entry.get("result")
    return None


def _save_to_cache(url, result):
    """Save a result to cache with expiry timestamp."""
    _cache[url] = {
        "result": result,
        "expires_at": datetime.now() + timedelta(hours=CACHE_TTL_HOURS)
    }


def _check_rate_limit():
    """Check if we're within rate limits. Returns True if OK, False if rate limited."""
    now = time.time()
    one_minute_ago = now - 60

    # Remove timestamps older than 1 minute
    while _request_timestamps and _request_timestamps[0] < one_minute_ago:
        _request_timestamps.pop(0)

    # Check if we've exceeded the limit
    if len(_request_timestamps) >= MAX_REQUESTS_PER_MINUTE:
        return False

    return True


def _record_request():
    """Record a new API request timestamp."""
    _request_timestamps.append(time.time())


def check_safe_browsing(url, use_cache=True):
    # Check cache first
    if use_cache:
        cached_result = _get_from_cache(url)
        if cached_result is not None:
            cached_result["from_cache"] = True
            return cached_result

    if not API_KEY:
        return {
            "checked": False,
            "error": "GOOGLE_SAFE_BROWSING_API_KEY environment variable not set"
        }

    # Check rate limit
    if not _check_rate_limit():
        return {
            "checked": False,
            "error": f"Rate limit exceeded: max {MAX_REQUESTS_PER_MINUTE} requests per minute",
            "rate_limited": True
        }

    endpoint = f"https://safebrowsing.googleapis.com/v4/threatMatches:find?key={API_KEY}"

    payload = {
        "client": {
            "clientId": "coreemail-url-detector",
            "clientVersion": "1.0.0"
        },
        "threatInfo": {
            "threatTypes": [
                "MALWARE",                              # Malware hosting
                "SOCIAL_ENGINEERING",                   # Phishing
                "UNWANTED_SOFTWARE",                    # Suspicious software
                "POTENTIALLY_HARMFUL_APPLICATION"       # Risky apps
            ],
            "platformTypes": [
                "ANY_PLATFORM"
            ],
            "threatEntryTypes": [
                "URL"
            ],
            "threatEntries": [
                {
                    "url": url
                }
            ]
        }
    }

    try:
        # Record this request for rate limiting
        _record_request()

        response = requests.post(
            endpoint,
            json=payload,
            timeout=10
        )

        response.raise_for_status()

        data = response.json()

        matches = data.get("matches", [])

        result = {
            "checked": True,
            "flagged": len(matches) > 0,
            "matches": matches,
            "from_cache": False
        }

        # Cache the result
        if use_cache:
            _save_to_cache(url, result)

        return result

    except requests.RequestException as e:

        error_result = {
            "checked": False,
            "error": str(e),
            "from_cache": False
        }
        return error_result

if __name__ == "__main__":
    test_url = "https://micros0ft.com"

    # First call - will hit the API
    print("First call (API):")
    result = check_safe_browsing(test_url)
    print(json.dumps(result, indent=2))

    # Second call - will use cache
    print("\nSecond call (should be cached):")
    result = check_safe_browsing(test_url)
    print(json.dumps(result, indent=2))

    # Test rate limiting with multiple different URLs
    print("\nTesting rate limiting (11 different URLs):")
    for i in range(11):
        test_url_unique = f"https://example{i}.com"
        result = check_safe_browsing(test_url_unique, use_cache=False)
        if result.get("rate_limited"):
            print(f"Request {i+1}: Rate limited!")
            break
        else:
            print(f"Request {i+1}: OK")