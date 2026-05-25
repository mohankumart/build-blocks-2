"""
FastAPI application for URL phishing detection.

Three-Pillar Architecture:
1. Rule-Based Detection (explicit security rules)
2. AI Analysis (ML pattern recognition)
3. Threat Intelligence (external data sources)
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
import pandas as pd
import urllib3

# Disable SSL warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Local imports
from train import load_model
from features import normalize_url, tokenize_url
from config import PHISHING_THRESHOLD, ALLOWED_ORIGINS
from pydantic_models import (
    URLRequest,
    URLResponse,
    RuleBasedDetection,
    AIAnalysis,
    ThreatIntelligence as ThreatIntelligenceModel
)
from url_validation import is_valid_url
from domain_info import get_ssl_certificate_info_cached, get_domain_age_cached
from keyword_extraction import extract_suspicious_keywords
from rule_engine import check_url_rules
from threat_intelligence import analyze_threat_intelligence


# =========================================================
# FASTAPI APP
# =========================================================

app = FastAPI(
    title="URL Phishing Detection API",
    description="Multi-layer phishing detection: Rule Engine + ML Model",
    version="3.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =========================================================
# LOAD MODEL
# =========================================================

model = None


@app.on_event("startup")
def load_ml_model():
    """Load the ML model on startup."""
    global model

    model_path = Path(__file__).parent / "url_phishing_model.pkl"

    model = load_model(str(model_path))

    print("✅ ML model loaded successfully")


# =========================================================
# MAIN PREDICT ENDPOINT
# =========================================================

@app.post("/predict", response_model=URLResponse)
def predict_url(request: URLRequest):
    """
    Multi-layer phishing detection:
    1. URL Validation
    2. Rule Engine (security checks)
    3. ML Model (pattern detection)
    4. Combined Risk Engine
    5. Final Verdict
    """

    global model

    if model is None:
        raise HTTPException(
            status_code=500,
            detail="Model not loaded"
        )

    # =====================================================
    # STEP 1: VALIDATE URL
    # =====================================================

    original_url = request.url.strip()

    if not original_url:
        raise HTTPException(
            status_code=400,
            detail="URL cannot be empty"
        )

    if not is_valid_url(original_url):
        raise HTTPException(
            status_code=400,
            detail="Please enter a valid URL or domain"
        )

    # =====================================================
    # STEP 2: GATHER EXTERNAL DATA
    # =====================================================

    # SSL certificate info
    ssl_info = get_ssl_certificate_age(original_url)

    # Domain age (WHOIS)
    domain_age_info = get_domain_age(original_url, timeout_seconds=3)

    # Redirect analysis
    redirect_chain = analyze_redirects(original_url)
    redirect_count = max(len(redirect_chain) - 1, 0)
    final_url = redirect_chain[-1] if redirect_chain else original_url
    cross_domain_redirect = is_cross_domain_redirect(original_url, final_url)

    # Create context for rule engine
    context = {
        'ssl_info': ssl_info,
        'domain_age': domain_age_info,
        'redirect_chain': redirect_chain
    }

    # =====================================================
    # STEP 3: RULE ENGINE (Security Checks)
    # =====================================================

    rule_results = check_url_rules(original_url, context=context)
    rule_risk_score = rule_results['total_risk_score']
    triggered_rules = rule_results['triggered_rules']

    # =====================================================
    # STEP 4: ML MODEL (Pattern Detection)
    # =====================================================

    normalized_url = normalize_url(original_url)
    tokens = tokenize_url(normalized_url)

    input_df = pd.DataFrame({
        "url": [normalized_url],
        "tokens": [tokens]
    })

    ml_phishing_probability = float(
        model.predict_proba(input_df)[0][1]
    )

    # =====================================================
    # STEP 5: COMBINED RISK ENGINE
    # =====================================================

    # Combine rule-based score and ML score
    if rule_risk_score >= 80:
        # Critical rule triggered - override ML
        phishing_probability = max(ml_phishing_probability, 0.90)
    elif rule_risk_score >= 50:
        # Suspicious rules - boost ML
        phishing_probability = max(ml_phishing_probability, 0.75)
    else:
        # No major rules - trust ML
        phishing_probability = ml_phishing_probability

    # =====================================================
    # STEP 6: FINAL VERDICT
    # =====================================================

    is_phishing = phishing_probability >= PHISHING_THRESHOLD
    confidence = phishing_probability if is_phishing else (1 - phishing_probability)

    # =====================================================
    # EXTRACT SUSPICIOUS KEYWORDS
    # =====================================================

    if is_phishing:
        suspicious_keywords = extract_suspicious_keywords(
            model=model,
            input_df=input_df
        )
    else:
        suspicious_keywords = []

    # =====================================================
    # PARSE EXTERNAL DATA
    # =====================================================

    ssl_issue_date = None
    ssl_age_days = None
    ssl_issuer = None

    if ssl_info:
        ssl_issue_date = ssl_info["ssl_issue_date"]
        ssl_age_days = ssl_info["ssl_age_days"]
        ssl_issuer = ssl_info["ssl_issuer"]

    domain_creation_date = None
    domain_age_days = None
    whois_domain = None
    domain_exists = None

    if domain_age_info:
        domain_creation_date = domain_age_info.get("domain_creation_date")
        domain_age_days = domain_age_info.get("domain_age_days")
        whois_domain = domain_age_info.get("whois_domain")
        domain_exists = True
    else:
        domain_exists = False

    # =====================================================
    # GENERATE SUMMARY
    # =====================================================

    summary = generate_summary(
        is_phishing=is_phishing,
        confidence=confidence,
        suspicious_keywords=suspicious_keywords,
        redirect_count=redirect_count,
        redirect_chain=redirect_chain,
        final_url=final_url,
        cross_domain_redirect=cross_domain_redirect,
        ssl_age_days=ssl_age_days,
        domain_age_days=domain_age_days,
        domain_exists=domain_exists,
    )

    # Add rule engine findings to summary
    if triggered_rules:
        rule_reasons = [rule['reason'] for rule in triggered_rules[:3]]
        summary = f"{summary}\n\n🛡️ Security Rules: {'; '.join(rule_reasons)}"

    # =====================================================
    # RESPONSE
    # =====================================================

    return URLResponse(
        url=original_url,
        is_phishing=is_phishing,
        confidence=round(confidence, 4),
        summary=summary,
        suspicious_keywords=suspicious_keywords,
        redirect_count=redirect_count,
        redirect_chain=redirect_chain,
        final_url=final_url,
        cross_domain_redirect=cross_domain_redirect,
        ssl_issue_date=ssl_issue_date,
        ssl_age_days=ssl_age_days,
        ssl_issuer=ssl_issuer,
        domain_creation_date=domain_creation_date,
        domain_age_days=domain_age_days,
        whois_domain=whois_domain,
        domain_exists=domain_exists
    )


# =========================================================
# HEALTH CHECK
# =========================================================

@app.get("/health")
def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "model_loaded": model is not None
    }


# =========================================================
# ROOT ENDPOINT
# =========================================================

@app.get("/")
def root():
    """Root endpoint."""
    return {
        "message": "URL Phishing Detection API with Rule Engine",
        "version": "3.0.0",
        "architecture": "Multi-layer: Rule Engine + ML Model",
        "status": "running"
    }


# =========================================================
# DEBUG ENDPOINTS - Clear Caches
# =========================================================

@app.post("/debug/clear-ssl-cache")
def clear_ssl_cache():
    """Clear the SSL certificate cache for testing."""
    get_ssl_certificate_info_cached.cache_clear()
    return {
        "message": "SSL certificate cache cleared",
        "cache_info": str(get_ssl_certificate_info_cached.cache_info())
    }


@app.post("/debug/clear-domain-cache")
def clear_domain_cache():
    """Clear the WHOIS domain age cache for testing."""
    get_domain_age_cached.cache_clear()
    return {
        "message": "WHOIS domain age cache cleared",
        "cache_info": str(get_domain_age_cached.cache_info())
    }


@app.post("/debug/clear-all-caches")
def clear_all_caches():
    """Clear all caches (SSL and WHOIS) for testing."""
    get_ssl_certificate_info_cached.cache_clear()
    get_domain_age_cached.cache_clear()
    return {
        "message": "All caches cleared",
        "ssl_cache_info": str(get_ssl_certificate_info_cached.cache_info()),
        "domain_cache_info": str(get_domain_age_cached.cache_info())
    }


@app.post("/debug/rules-only")
def debug_rules_only(request: URLRequest):
    """
    Test rule engine only (no ML).
    Useful for debugging security rules.
    """

    original_url = request.url.strip()

    if not original_url or not is_valid_url(original_url):
        raise HTTPException(status_code=400, detail="Invalid URL")

    # Gather data
    ssl_info = get_ssl_certificate_age(original_url)
    domain_age_info = get_domain_age(original_url, timeout_seconds=3)
    redirect_chain = analyze_redirects(original_url)

    context = {
        'ssl_info': ssl_info,
        'domain_age': domain_age_info,
        'redirect_chain': redirect_chain
    }

    # Run rule engine
    rule_results = check_url_rules(original_url, context=context)

    return {
        "url": original_url,
        "rule_engine_verdict": rule_results['verdict'],
        "total_risk_score": rule_results['total_risk_score'],
        "max_risk_score": rule_results['max_risk_score'],
        "triggered_rules": rule_results['triggered_rules'],
        "summary": rule_results['summary']
    }
