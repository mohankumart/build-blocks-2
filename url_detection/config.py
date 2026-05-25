"""
Configuration constants for the phishing detection system.
"""

# =========================================================
# CLASSIFICATION THRESHOLD
# =========================================================

PHISHING_THRESHOLD = 0.7  # Probability threshold for classifying as phishing


# =========================================================
# CORS CONFIGURATION
# =========================================================

ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://localhost:8000",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:8000",
    "*",  # Allow all origins for development
]


# =========================================================
# CACHE CONFIGURATION
# =========================================================

DOMAIN_AGE_CACHE_SIZE = 1000  # Number of domain age results to cache
SSL_CACHE_SIZE = 1000  # Number of SSL certificate results to cache


# =========================================================
# TIMEOUT CONFIGURATION
# =========================================================

WHOIS_TIMEOUT = 3  # Seconds to wait for WHOIS lookup
SSL_TIMEOUT = 5  # Seconds to wait for SSL certificate check
REDIRECT_TIMEOUT = 5  # Seconds to wait for redirect analysis


# =========================================================
# REDIRECT CONFIGURATION
# =========================================================

MAX_REDIRECTS = 5  # Maximum number of redirects to follow
