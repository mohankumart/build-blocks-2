import re
import numpy as np
from urllib.parse import urlparse
from pathlib import Path

# =========================================================
# POPULAR / TRUSTED DOMAINS
# =========================================================

# Configuration flag
#
# USE_BRANDS_FILE = False (current)
#   - Uses 64 hardcoded brands (fast for training/development)
#   - All critical phishing targets included
#   - Training completes faster
#
# USE_BRANDS_FILE = True (for production)
#   - Loads 200 brands from popular_brands.txt
#   - Generated from Tranco top 10k domains
#   - Better coverage for typosquatting detection
#   - Run extract_from_tranco.py to regenerate brands
#
USE_BRANDS_FILE = False


def load_popular_brands(file_path='popular_brands.txt'):
    """
    Load popular brands from text file.
    Falls back to hardcoded list if file not found.

    Returns:
        List of brand names
    """
    try:
        brands_file = Path(__file__).parent / file_path
        with open(brands_file, 'r') as f:
            brands = [line.strip() for line in f if line.strip()]
        print(f"[BRANDS] Loaded {len(brands)} brands from {file_path}")
        return brands
    except FileNotFoundError:
        print(f"[BRANDS] {file_path} not found, using fallback list")
        return _get_fallback_brands()
    except Exception as e:
        print(f"[BRANDS] Error loading {file_path}: {e}, using fallback")
        return _get_fallback_brands()


def _get_fallback_brands():
    """
    Fallback list if popular_brands.txt not found.
    Contains most commonly targeted brands (faster for training).
    """
    return [
        # Tech Giants
        "google", "microsoft", "amazon", "facebook", "apple", "meta",
        "yahoo", "outlook", "gmail", "hotmail",

        # Social Media
        "instagram", "linkedin", "twitter", "whatsapp", "telegram",
        "snapchat", "tiktok", "reddit", "youtube",

        # E-commerce
        "ebay", "walmart", "shopify", "etsy", "alibaba",

        # Streaming
        "netflix", "spotify", "hulu", "disney", "hbo",

        # Payment & Finance
        "paypal", "stripe", "venmo", "coinbase", "binance",
        "square", "cashapp",

        # US Banks
        "chase", "wellsfargo", "bankofamerica", "citibank", "usbank",
        "capitalone", "americanexpress", "discover",

        # Indian Banks
        "hdfc", "icici", "sbi", "axis", "kotak", "paytm",

        # Business Tools
        "github", "gitlab", "slack", "zoom", "salesforce",
        "dropbox", "box", "adobe", "office365",

        # Government/Shipping
        "irs", "usps", "fedex", "ups", "dhl"
    ]


# Load brands at module import time
if USE_BRANDS_FILE:
    POPULAR_DOMAINS = load_popular_brands()
    print(f"[BRANDS] Using {len(POPULAR_DOMAINS)} brands from file (production mode)")
else:
    POPULAR_DOMAINS = _get_fallback_brands()
    print(f"[BRANDS] Using {len(POPULAR_DOMAINS)} hardcoded brands (development mode)")

# =========================================================
# URL NORMALIZATION
# =========================================================

def normalize_url(url):
    """
    Normalize URL for consistent ML processing.

    - lowercase
    - remove http/https
    - remove www
    - remove trailing slash
    """

    url = str(url).lower().strip()

    # Remove scheme
    url = re.sub(r"^https?://", "", url)

    # Remove www
    url = re.sub(r"^www\.", "", url)

    # Remove trailing slash
    url = url.rstrip("/")

    return url


# =========================================================
# SAFE URL PARSING
# =========================================================

def safe_parse_url(url):
    """
    urlparse() breaks if scheme is missing.

    Example:
        google.com/test

    becomes:
        path='google.com/test'

    So temporarily add fake scheme only for parsing.
    """

    return urlparse("http://" + url)


# =========================================================
# EXTRACT ROOT DOMAIN NAME
# =========================================================

def extract_root_domain(domain):
    """
    Example:

    login-google-secure.com
    -> login-google-secure

    paypal.com
    -> paypal
    """

    parts = domain.split(".")

    if len(parts) >= 2:
        return parts[-2]

    return domain

# =========================================================
# LEVENSHTEIN DISTANCE
# =========================================================

def levenshtein_distance(s1, s2):

    if len(s1) < len(s2):
        return levenshtein_distance(s2, s1)

    if len(s2) == 0:
        return len(s1)

    previous_row = range(len(s2) + 1)

    for i, c1 in enumerate(s1):

        current_row = [i + 1]

        for j, c2 in enumerate(s2):

            insertions = previous_row[j + 1] + 1
            deletions = current_row[j] + 1

            substitutions = previous_row[j] + (c1 != c2)

            current_row.append(
                min(insertions, deletions, substitutions)
            )

        previous_row = current_row

    return previous_row[-1]


def detect_character_substitution(typo_domain, original_brand):
    """
    Detect specific character substitution for human-friendly message.

    Returns:
        str: Human-readable description of the substitution
    """
    # Common substitutions
    common_subs = {
        ('0', 'o'): "uses '0' instead of 'o'",
        ('0', 'O'): "uses '0' instead of 'O'",
        ('1', 'l'): "uses '1' instead of 'l'",
        ('1', 'i'): "uses '1' instead of 'i'",
        ('5', 's'): "uses '5' instead of 's'",
        ('3', 'e'): "uses '3' instead of 'e'",
        ('8', 'b'): "uses '8' instead of 'b'",
        ('vv', 'w'): "uses 'vv' instead of 'w'",
        ('rn', 'm'): "uses 'rn' instead of 'm'",
    }

    # Check character-by-character for single substitutions
    if len(typo_domain) == len(original_brand):
        for i, (t_char, o_char) in enumerate(zip(typo_domain, original_brand)):
            if t_char != o_char:
                sub_key = (t_char, o_char)
                if sub_key in common_subs:
                    return common_subs[sub_key]
                return f"character substitution detected ('{t_char}' instead of '{o_char}')"

    # Check for additions
    if len(typo_domain) == len(original_brand) + 1:
        return "extra character added"

    # Check for deletions
    if len(typo_domain) == len(original_brand) - 1:
        return "character removed"

    # Generic fallback
    return "character substitution detected"


# =========================================================
# TYPO FEATURE EXTRACTION
# =========================================================

def get_typosquatting_features(url_or_domain):
    """
    Detect typosquatting against popular brands.

    Used by Rule Engine for real-time detection (not during model training).

    Args:
        url_or_domain: Can be full URL (https://example.com) or just domain (example.com)
    """

    # Normalize and extract domain
    normalized = normalize_url(url_or_domain)
    parsed = safe_parse_url(normalized)
    domain = parsed.netloc if parsed.netloc else normalized
    root_domain = extract_root_domain(domain)

    min_distance = 999
    closest_brand = ""

    for brand in POPULAR_DOMAINS:
        # Exact match - not typosquatting
        if root_domain == brand:
            return {
                "is_typosquatting": 0,
                "min_levenshtein_distance": 0,
                "closest_brand_match": brand,
                "substitution_description": None
            }

        # Calculate distance
        dist = levenshtein_distance(root_domain, brand)

        if dist < min_distance:
            min_distance = dist
            closest_brand = brand

    # Only flag distance=1 to avoid false positives
    # (distance=2 catches too many legitimate domains like "meme" vs "meta")
    is_typosquatting = int(
        min_distance == 1 and
        root_domain != closest_brand
    )

    # Detect specific substitution for human-friendly message
    substitution_description = None
    if is_typosquatting and min_distance <= 2:
        substitution_description = detect_character_substitution(root_domain, closest_brand)

    return {
        "is_typosquatting": is_typosquatting,
        "min_levenshtein_distance": min_distance,
        "closest_brand_match": closest_brand,
        "substitution_description": substitution_description
    }


# =========================================================
# URL TOKENIZER
# =========================================================

def tokenize_url(url):
    """
    Convert URL into meaningful word tokens.
    """

    try:
        # Normalize first
        url = normalize_url(url)

        # Skip invalid/empty URLs
        if not url or len(url) < 3:
            return ""

        # Safe parse
        parsed = safe_parse_url(url)

        text = (
            parsed.netloc + " " +
            parsed.path + " " +
            parsed.query
        )

        # Split using URL separators
        tokens = re.split(
            r"[\/\.\-\_\?\=\&\:]+",
            text
        )

        # Remove empty tokens
        tokens = [
            t.lower()
            for t in tokens
            if t
        ]

        return " ".join(tokens)

    except Exception:
        # Return empty string for invalid URLs
        return ""


# =========================================================
# MANUAL FEATURES
# =========================================================

def manual_features(urls):

    features = []

    for url in urls:

        # Normalize URL
        url = normalize_url(url)

        # Safe parse
        parsed = safe_parse_url(url)

        domain = parsed.netloc

        # NOTE: Typosquatting is now handled by Rule Engine (rule_engine.py)
        # Removed from manual features to avoid redundancy and keep clean separation:
        # - Rule Engine: Explicit known patterns (typosquatting, IP addresses, etc.)
        # - ML Model: Pattern learning from unknown threats

        feature_dict = {

            # URL length
            "url_length":
                len(url),

            # Number of dots
            "num_dots":
                url.count("."),

            # Number of hyphens
            "num_hyphens":
                url.count("-"),

            # IP address in domain
            "has_ip":
                int(bool(
                    re.search(
                        r"\d+\.\d+\.\d+\.\d+",
                        domain
                    )
                )),

            # Total digits
            "num_digits":
                sum(c.isdigit() for c in url),

            # Subdomain count
            "subdomain_count":
                max(0, domain.count(".") - 1),

            # Path depth
            "path_depth":
                len([
                    p for p in parsed.path.split("/")
                    if p
                ]),

            # Suspicious keyword count
            "suspicious_keyword_count":
                sum(
                    keyword in url
                    for keyword in [
                        "login",
                        "verify",
                        "secure",
                        "account",
                        "update",
                        "banking",
                        "signin"
                    ]
                )
        }

        features.append(
            list(feature_dict.values())
        )

    return np.array(features)


manual_feature_names = [
    "url_length",
    "num_dots",
    "num_hyphens",
    "has_ip",
    "num_digits",
    "subdomain_count",
    "path_depth",
    "suspicious_keyword_count"
    # NOTE: Typosquatting removed - now handled by Rule Engine
]
