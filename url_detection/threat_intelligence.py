"""
Threat Intelligence Module
Gathers and analyzes external data sources:
- Reputation Engine (domain age via WHOIS)
- SSL certificates
- Redirect chains
- DNS information
"""

from reputation_engine import analyze_domain_reputation
from domain_info import get_ssl_certificate_age
from redirect_analysis import analyze_redirects, is_cross_domain_redirect


class ThreatIntelligence:
    """
    Threat Intelligence analyzer.
    Gathers external data and provides risk assessment.
    """

    def __init__(self):
        self.data = {}
        self.signals = []
        self.observations = []
        self.risk_score = 0

    def analyze(self, url):
        """
        Gather and analyze threat intelligence for a URL.

        Returns:
            dict with intelligence data and risk signals
        """

        self.data = {}
        self.signals = []
        self.observations = []
        self.risk_score = 0

        # =====================================================
        # REPUTATION ENGINE (Domain Age)
        # =====================================================

        reputation_analysis = analyze_domain_reputation(url)

        # Merge reputation signals and observations
        self.signals.extend(reputation_analysis['signals'])
        self.observations.extend(reputation_analysis['observations'])

        # Add reputation data to a dedicated section
        self.data['reputation'] = reputation_analysis['data']

        # Calculate risk score from reputation signals
        for signal in reputation_analysis['signals']:
            self.risk_score += signal.get('risk_score', 0)

        # =====================================================
        # SSL CERTIFICATE INTELLIGENCE
        # =====================================================

        ssl_info = get_ssl_certificate_age(url)

        if ssl_info:
            ssl_age_days = ssl_info.get('ssl_age_days')
            self.data['ssl'] = {
                'issue_date': ssl_info.get('ssl_issue_date'),
                'age_days': ssl_age_days,
                'expiry_days': ssl_info.get('ssl_expiry_days'),
                'issuer': ssl_info.get('ssl_issuer')
            }

            # SSL certificate info - always observation (renewal is normal)
            if ssl_age_days is not None:
                if ssl_age_days <= 7:
                    message = 'SSL certificate was recently renewed'
                    category = 'informational'
                else:
                    message = f'SSL certificate is {ssl_age_days} days old'
                    category = 'trust_signal' if ssl_age_days > 30 else 'informational'

                self.observations.append({
                    'type': 'ssl_certificate',
                    'category': category,
                    'message': message,
                    'data': {
                        'age_days': ssl_age_days,
                        'issuer': ssl_info.get('ssl_issuer')
                    }
                })
        else:
            self.data['ssl'] = None

        # =====================================================
        # REDIRECT INTELLIGENCE
        # =====================================================

        redirect_chain = analyze_redirects(url)

        if redirect_chain and len(redirect_chain) > 1:
            final_url = redirect_chain[-1]
            redirect_count = len(redirect_chain) - 1
            is_cross_domain = is_cross_domain_redirect(url, final_url)

            self.data['redirects'] = {
                'count': redirect_count,
                'chain': redirect_chain,
                'final_url': final_url,
                'cross_domain': is_cross_domain
            }

            # Assess redirect risk - only flag if excessive redirects (3+)
            # Cross-domain redirects are common for legitimate sites (.com -> .org, http -> https)
            if redirect_count >= 3:
                if is_cross_domain:
                    self.signals.append({
                        'type': 'redirect',
                        'severity': 'high',
                        'message': f'Multiple cross-domain redirects detected ({redirect_count})',
                        'risk_score': 25
                    })
                    self.risk_score += 25
                else:
                    self.signals.append({
                        'type': 'redirect',
                        'severity': 'medium',
                        'message': f'Multiple redirects detected ({redirect_count})',
                        'risk_score': 15
                    })
                    self.risk_score += 15
            else:
                # Normal redirect behavior (1-2 redirects) - just observation
                if is_cross_domain:
                    self.observations.append({
                        'type': 'redirect',
                        'category': 'informational',
                        'message': 'Redirects to canonical website domain',
                        'data': {
                            'count': redirect_count,
                            'cross_domain': True,
                            'final_domain': final_url
                        }
                    })
                else:
                    self.observations.append({
                        'type': 'redirect',
                        'category': 'informational',
                        'message': 'Redirects to official destination domain',
                        'data': {
                            'count': redirect_count,
                            'cross_domain': False
                        }
                    })
        else:
            self.data['redirects'] = {
                'count': 0,
                'chain': redirect_chain or [],
                'final_url': url,
                'cross_domain': False
            }

        # =====================================================
        # RETURN RESULTS
        # =====================================================

        return {
            'signals': self.signals,
            'observations': self.observations,
            'data': self.data
        }


def analyze_threat_intelligence(url):
    """
    Convenience function to analyze threat intelligence.

    Args:
        url: URL to analyze

    Returns:
        Threat intelligence report
    """
    ti = ThreatIntelligence()
    return ti.analyze(url)
