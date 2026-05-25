"""
Reputation Engine Module
Part of Threat Intelligence - handles domain reputation analysis.

Currently includes:
- Domain age analysis (WHOIS)
- Google Safe Browsing reputation
"""

from datetime import datetime, timezone
from functools import lru_cache
from urllib.parse import urlparse
import whois
import tldextract
import concurrent.futures

from config import DOMAIN_AGE_CACHE_SIZE, WHOIS_TIMEOUT
from safe_browsing import check_safe_browsing


# =========================================================
# DOMAIN AGE ANALYSIS
# =========================================================

@lru_cache(maxsize=DOMAIN_AGE_CACHE_SIZE)
def get_domain_age_cached(domain):
    """Cached version of get_domain_age."""
    return get_domain_age(domain)


def get_domain_age(url_or_domain, timeout_seconds=WHOIS_TIMEOUT):
    """
    Get domain registration age using WHOIS with timeout.

    Args:
        url_or_domain: Full URL or just domain
        timeout_seconds: Timeout for WHOIS lookup

    Returns:
        dict with domain age info, or None if lookup fails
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

        # Extract root domain (e.g., google.com from sub.google.com)
        ext = tldextract.extract(domain)
        root_domain = f"{ext.domain}.{ext.suffix}"

        # Run WHOIS lookup with timeout
        with concurrent.futures.ThreadPoolExecutor() as executor:
            future = executor.submit(whois.whois, root_domain)
            w = future.result(timeout=timeout_seconds)

        # Get creation date
        creation_date = w.creation_date

        if isinstance(creation_date, list):
            creation_date = creation_date[0]

        if creation_date:
            # Calculate age in days
            if creation_date.tzinfo is None:
                creation_date = creation_date.replace(tzinfo=timezone.utc)

            now = datetime.now(timezone.utc)
            age_days = (now - creation_date).days

            return {
                'domain_creation_date': creation_date.strftime('%Y-%m-%d'),
                'domain_age_days': age_days,
                'whois_domain': root_domain
            }

        return None

    except Exception:
        return None


# =========================================================
# SAFE BROWSING ANALYSIS
# =========================================================

def analyze_safe_browsing_reputation(url):
    """
    Analyze URL reputation using Google Safe Browsing API.

    Args:
        url: URL to check

    Returns:
        dict with Safe Browsing analysis:
        - signals: list of risk signals
        - observations: list of neutral observations
        - data: raw Safe Browsing data
    """
    signals = []
    observations = []
    data = {}

    # Check Safe Browsing
    sb_result = check_safe_browsing(url)
    data['safe_browsing'] = sb_result

    if sb_result.get('checked'):
        if sb_result.get('flagged'):
            # URL is flagged by Safe Browsing
            matches = sb_result.get('matches', [])
            threat_types = [match.get('threatType') for match in matches]

            # Determine severity based on threat type
            threat_descriptions = {
                'MALWARE': ('Malware hosting', 'critical', 50),
                'SOCIAL_ENGINEERING': ('Phishing', 'critical', 45),
                'UNWANTED_SOFTWARE': ('Suspicious software', 'high', 35),
                'POTENTIALLY_HARMFUL_APPLICATION': ('Risky apps', 'medium', 25)
            }

            for threat_type in threat_types:
                description, severity, risk_score = threat_descriptions.get(
                    threat_type,
                    ('Unknown threat', 'high', 30)
                )
                signals.append({
                    'type': 'safe_browsing_threat',
                    'severity': severity,
                    'message': f'URL flagged by Google Safe Browsing: {description}',
                    'risk_score': risk_score,
                    'threat_type': threat_type,
                    'threat_description': description
                })
        else:
            # URL is clean
            observations.append({
                'type': 'safe_browsing',
                'category': 'trust_signal',
                'message': 'URL verified clean by Google Safe Browsing',
                'data': {'from_cache': sb_result.get('from_cache', False)}
            })
    else:
        # Safe Browsing check failed
        error_msg = sb_result.get('error', 'Unknown error')
        if sb_result.get('rate_limited'):
            observations.append({
                'type': 'safe_browsing',
                'category': 'informational',
                'message': 'Safe Browsing check skipped due to rate limiting',
                'data': {'error': error_msg}
            })
        else:
            observations.append({
                'type': 'safe_browsing',
                'category': 'informational',
                'message': f'Safe Browsing check failed: {error_msg}',
                'data': {'error': error_msg}
            })

    return {
        'signals': signals,
        'observations': observations,
        'data': data
    }


# =========================================================
# REPUTATION SCORING
# =========================================================

def analyze_domain_reputation(url):
    """
    Analyze domain reputation based on domain age and Safe Browsing.

    Args:
        url: URL to analyze

    Returns:
        dict with reputation analysis:
        - signals: list of risk signals
        - observations: list of neutral observations
        - data: raw reputation data
    """
    signals = []
    observations = []
    data = {}

    # Check Safe Browsing first (fast check)
    sb_analysis = analyze_safe_browsing_reputation(url)
    signals.extend(sb_analysis['signals'])
    observations.extend(sb_analysis['observations'])
    data.update(sb_analysis['data'])

    # Get domain age
    domain_age_info = get_domain_age(url, timeout_seconds=3)

    if domain_age_info:
        age_days = domain_age_info.get('domain_age_days')
        data['domain'] = {
            'creation_date': domain_age_info.get('domain_creation_date'),
            'age_days': age_days,
            'whois_domain': domain_age_info.get('whois_domain'),
            'exists': True
        }

        # Assess domain age risk
        if age_days is not None:
            if age_days < 7:
                signals.append({
                    'type': 'domain_age',
                    'severity': 'critical',
                    'message': f'Domain registered only {age_days} days ago (extremely new)',
                    'risk_score': 40
                })
            elif age_days < 30:
                signals.append({
                    'type': 'domain_age',
                    'severity': 'high',
                    'message': f'Domain registered only {age_days} days ago (very new)',
                    'risk_score': 30
                })
            elif age_days < 90:
                signals.append({
                    'type': 'domain_age',
                    'severity': 'medium',
                    'message': f'Domain registered {age_days} days ago (relatively new)',
                    'risk_score': 15
                })
            else:
                # Trust signal for established domains
                category = 'trust_signal' if age_days > 365 else 'informational'
                observations.append({
                    'type': 'domain_age',
                    'category': category,
                    'message': f'Domain registered {age_days} days ago',
                    'data': {'age_days': age_days}
                })
    else:
        # Domain doesn't exist
        data['domain'] = {
            'exists': False
        }
        signals.append({
            'type': 'domain_existence',
            'severity': 'critical',
            'message': 'Domain is not registered or does not exist',
            'risk_score': 50
        })

    return {
        'signals': signals,
        'observations': observations,
        'data': data
    }
