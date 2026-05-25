"""
Rule-based security checks for phishing detection.
These rules run BEFORE ML prediction and can provide strong signals.
"""

from features import get_typosquatting_features
from reputation_engine import get_domain_age
from url_validation import is_valid_url
import re


class SecurityRule:
    """Base class for security rules."""

    def __init__(self, name, weight, description):
        """
        Args:
            name: Rule identifier
            weight: Risk score (0-100, higher = more phishing risk)
            description: Human-readable explanation
        """
        self.name = name
        self.weight = weight
        self.description = description

    def check(self, url, context=None):
        """
        Check if rule triggers for given URL.

        Args:
            url: URL to check
            context: Optional dict with pre-computed data (domain_age, ssl_info, etc.)

        Returns:
            dict with:
                - triggered: bool
                - risk_score: int (0-100)
                - reason: str
                - data: dict (optional extra data)
        """
        raise NotImplementedError


class TyposquattingRule(SecurityRule):
    """Detects typosquatting of popular brands."""

    def __init__(self):
        super().__init__(
            name="typosquatting",
            weight=85,  # Very high risk
            description="Domain is a typo of a popular brand"
        )

    def check(self, url, context=None):
        typo = get_typosquatting_features(url)

        if typo['is_typosquatting'] == 1:
            # Create human-friendly message
            substitution = typo.get('substitution_description', 'character substitution detected')
            brand = typo['closest_brand_match'].capitalize()

            reason = f"Typosquatting detected: domain {substitution} to mimic {brand}"

            return {
                "triggered": True,
                "risk_score": self.weight,
                "reason": reason,
                "data": typo
            }

        return {
            "triggered": False,
            "risk_score": 0,
            "reason": "No typosquatting detected",
            "data": typo
        }


class NonExistentDomainRule(SecurityRule):
    """Flags domains that don't exist (WHOIS fails)."""

    def __init__(self):
        super().__init__(
            name="non_existent_domain",
            weight=95,  # Critical - domain doesn't exist!
            description="Domain is not registered and does not exist"
        )

    def check(self, url, context=None):
        domain_age = context.get('domain_age') if context else None

        if domain_age is None:
            domain_age = get_domain_age(url, timeout_seconds=3)

        # If WHOIS failed, domain likely doesn't exist
        if domain_age is None:
            return {
                "triggered": True,
                "risk_score": self.weight,
                "reason": "Domain does not exist or is not registered",
                "data": None
            }

        return {
            "triggered": False,
            "risk_score": 0,
            "reason": "Domain exists",
            "data": domain_age
        }


class IPAddressInURLRule(SecurityRule):
    """Flags URLs with IP addresses instead of domain names."""

    def __init__(self):
        super().__init__(
            name="ip_address_url",
            weight=70,
            description="URL uses IP address instead of domain name"
        )

    def check(self, url, context=None):
        # Check for IP address pattern
        ip_pattern = r'https?://\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}'

        if re.search(ip_pattern, url):
            return {
                "triggered": True,
                "risk_score": self.weight,
                "reason": "URL uses IP address instead of domain name",
                "data": None
            }

        return {
            "triggered": False,
            "risk_score": 0,
            "reason": "URL uses domain name",
            "data": None
        }


class SuspiciousKeywordsRule(SecurityRule):
    """Flags URLs with multiple suspicious keywords."""

    def __init__(self):
        super().__init__(
            name="suspicious_keywords",
            weight=30,  # Medium risk (common in legitimate URLs too)
            description="URL contains multiple suspicious keywords"
        )

        self.keywords = [
            'verify', 'secure', 'account', 'update', 'login',
            'banking', 'confirm', 'suspend', 'alert', 'urgent'
        ]

    def check(self, url, context=None):
        url_lower = url.lower()
        found_keywords = [kw for kw in self.keywords if kw in url_lower]

        # Trigger if 2+ suspicious keywords
        if len(found_keywords) >= 2:
            return {
                "triggered": True,
                "risk_score": self.weight,
                "reason": f"Multiple suspicious keywords: {', '.join(found_keywords)}",
                "data": {"keywords": found_keywords}
            }

        return {
            "triggered": False,
            "risk_score": 0,
            "reason": "No excessive suspicious keywords",
            "data": {"keywords": found_keywords}
        }


# =========================================================
# RULE ENGINE
# =========================================================

class RuleEngine:
    """
    Rule-based phishing detection engine.
    Runs multiple security rules and combines their scores.
    """

    def __init__(self):
        self.rules = [
            TyposquattingRule(),
            NonExistentDomainRule(),
            IPAddressInURLRule(),
            SuspiciousKeywordsRule(),
        ]

    def evaluate(self, url, context=None):
        """
        Evaluate all rules against a URL.

        Args:
            url: URL to check
            context: Optional dict with pre-computed data

        Returns:
            dict with:
                - total_risk_score: int (0-100)
                - triggered_rules: list of triggered rule results
                - all_rules: list of all rule results
                - verdict: str ('safe', 'suspicious', 'dangerous')
        """

        results = []
        triggered = []
        total_risk = 0
        max_risk = 0

        for rule in self.rules:
            result = rule.check(url, context)
            result['rule_name'] = rule.name
            result['rule_description'] = rule.description

            results.append(result)

            if result['triggered']:
                triggered.append(result)
                total_risk += result['risk_score']
                max_risk = max(max_risk, result['risk_score'])

        # Normalize total risk to 0-100
        # Use max risk score as primary indicator, with total as secondary
        combined_risk = min(100, max_risk + (total_risk * 0.1))

        # Determine verdict
        if combined_risk >= 80:
            verdict = 'dangerous'
        elif combined_risk >= 50:
            verdict = 'suspicious'
        else:
            verdict = 'safe'

        return {
            "total_risk_score": round(combined_risk, 2),
            "max_risk_score": max_risk,
            "triggered_rules": triggered,
            "all_rules": results,
            "verdict": verdict,
            "summary": self._generate_summary(triggered, verdict)
        }

    def _generate_summary(self, triggered_rules, verdict):
        """Generate human-readable summary."""

        if not triggered_rules:
            return "No security rules triggered. URL appears safe based on rule checks."

        reasons = [rule['reason'] for rule in triggered_rules]

        if verdict == 'dangerous':
            return f"🚨 High risk detected: {'; '.join(reasons)}"
        elif verdict == 'suspicious':
            return f"⚠️ Suspicious indicators: {'; '.join(reasons)}"
        else:
            return f"Some concerns noted: {'; '.join(reasons)}"


# =========================================================
# CONVENIENCE FUNCTION
# =========================================================

def check_url_rules(url, context=None):
    """
    Convenience function to check URL against all rules.

    Args:
        url: URL to check
        context: Optional pre-computed data

    Returns:
        Rule engine evaluation results
    """
    engine = RuleEngine()
    return engine.evaluate(url, context)
