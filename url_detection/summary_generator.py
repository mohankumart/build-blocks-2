"""
Human-readable summary generation for phishing detection results.
"""


def generate_summary(
    is_phishing: bool,
    confidence: float,
    suspicious_keywords: list[str],
    redirect_count: int,
    redirect_chain: list[str],
    final_url: str | None,
    cross_domain_redirect: bool,
    ssl_age_days: int | None = None,
    domain_age_days: int | None = None,
    domain_exists: bool | None = None
) -> str:
    """
    Generate a human-readable summary for the UI.

    Args:
        is_phishing: Whether URL is classified as phishing
        confidence: Confidence score (0-1)
        suspicious_keywords: List of detected suspicious keywords
        redirect_count: Number of redirects
        redirect_chain: Full redirect chain
        final_url: Final destination URL
        cross_domain_redirect: Whether redirect crosses domains
        ssl_age_days: SSL certificate age in days
        domain_age_days: Domain registration age in days
        has_suspicious_subdomain: Whether URL uses suspicious subdomain
        domain_exists: Whether domain is registered (False = huge red flag!)

    Returns:
        Human-readable summary string
    """

    if is_phishing:
        if confidence >= 0.95:
            risk_desc = "extremely high risk"
        elif confidence >= 0.85:
            risk_desc = "high risk"
        elif confidence >= 0.75:
            risk_desc = "moderate risk"
        else:
            risk_desc = "potential risk"

        summary = f"This URL appears to be a phishing attempt with {risk_desc}."

        if domain_exists is False:
            summary += " 🚨 CRITICAL: This domain is NOT REGISTERED and does not exist. This is almost certainly a phishing attempt or broken link."

        if suspicious_keywords:
            top_keywords = suspicious_keywords[:3]
            keywords_text = ", ".join(f'"{kw}"' for kw in top_keywords)
            summary += f" Suspicious patterns detected: {keywords_text}."

        if redirect_count > 0:
            summary += f" Warning: This URL redirects {redirect_count} time{'s' if redirect_count > 1 else ''}."

            if cross_domain_redirect and final_url:
                summary += f" It redirects to a different domain."

        if ssl_age_days is not None and ssl_age_days < 30:
            summary += f" Warning: SSL certificate is only {ssl_age_days} days old (phishing sites often have very new certificates)."

        if domain_age_days is not None and domain_age_days < 90:
            summary += f" Warning: Domain was registered only {domain_age_days} days ago."

        summary += " Proceed with caution and avoid entering sensitive information."

    else:
        summary = "This URL appears to be safe. No significant phishing indicators detected."

        if domain_exists is False:
            summary = "⚠️ WARNING: While our ML model classifies this as safe, the domain does NOT EXIST and is not registered. This could be a typo, a test URL, or the site may have been taken down. Do not trust this URL."

        if ssl_age_days is not None:
            if ssl_age_days < 7:
                summary += f" However, note that the SSL certificate is only {ssl_age_days} days old."
            elif ssl_age_days > 365:
                summary += f" The site has an established SSL certificate, which adds to its legitimacy."

        if domain_age_days is not None:
            if domain_age_days < 30:
                summary += f" Note: Domain was registered only {domain_age_days} days ago."
            elif domain_age_days > 1825:  # 5 years
                years = domain_age_days // 365
                summary += f" Domain has been registered for {years} years, indicating an established presence."

    return summary
