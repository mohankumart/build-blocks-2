"""
FastAPI application for URL phishing detection.

Three-Pillar Architecture v4.0:
1. Rule-Based Detection (explicit security rules)
2. AI Analysis (ML pattern recognition)
3. Threat Intelligence (external data sources)
   - Reputation Engine (domain age + Google Safe Browsing)
   - SSL certificates
   - Redirect chains
"""

import json
import os

import boto3
from botocore.exceptions import ClientError

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
import pandas as pd
import urllib3
import uuid
from datetime import datetime, timezone

from sse_starlette.sse import EventSourceResponse
import asyncio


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
    ThreatIntelligence as ThreatIntelModel,
    ScreenshotRequest,
    ScreenshotResponse
)
from url_validation import is_valid_url
from domain_info import get_ssl_certificate_info_cached
from reputation_engine import get_domain_age_cached
from keyword_extraction import extract_suspicious_keywords
from rule_engine import check_url_rules
from threat_intelligence import analyze_threat_intelligence
from database import initialize_database, execute_query
from redis_queue import push_screenshot_job, get_queue_length


# =========================================================
# FASTAPI APP
# =========================================================

app = FastAPI(
    title="URL Phishing Detection API",
    description="Three-Pillar Architecture: Rules + AI + Threat Intelligence",
    version="4.0.0"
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
    """Load the ML model and initialize database on startup."""
    global model

    model_path = Path(__file__).parent / "url_phishing_model.pkl"
    model = load_model(str(model_path))

    print("✅ ML model loaded successfully")

    # Initialize database schema
    try:
        initialize_database()
    except Exception as e:
        print(f"⚠️  Database initialization failed: {e}")
        print("Continuing without database (screenshot endpoint will not work)")


# =========================================================
# MAIN PREDICT ENDPOINT - THREE PILLARS
# =========================================================

@app.post("/predict", response_model=URLResponse)
def predict_url(request: URLRequest):
    """
    Three-pillar phishing detection:

    PILLAR 1: Rule-Based Detection (explicit security rules)
    PILLAR 2: AI Analysis (ML pattern recognition)
    PILLAR 3: Threat Intelligence (external data sources)
    """

    global model

    if model is None:
        raise HTTPException(
            status_code=500,
            detail="Model not loaded"
        )

    # ========================================================
    # STEP 1: VALIDATE URL
    # ========================================================

    original_url = request.url.strip()

    if not original_url:
        raise HTTPException(status_code=400, detail="URL cannot be empty")

    if not is_valid_url(original_url):
        raise HTTPException(status_code=400, detail="Please enter a valid URL or domain")

    # ========================================================
    # STEP 2: PILLAR 1 - RULE-BASED DETECTION
    # ========================================================

    rule_results = check_url_rules(original_url, context=None)

    pillar1_rule_based = RuleBasedDetection(
        verdict=rule_results['verdict'],
        risk_score=rule_results['total_risk_score'],
        triggered_rules=rule_results['triggered_rules'],
        summary=rule_results['summary']
    )

    # ========================================================
    # STEP 3: PILLAR 2 - AI ANALYSIS
    # ========================================================

    normalized_url = normalize_url(original_url)
    tokens = tokenize_url(normalized_url)

    input_df = pd.DataFrame({
        "url": [normalized_url],
        "tokens": [tokens]
    })

    ml_phishing_probability = float(model.predict_proba(input_df)[0][1])
    ml_verdict = "phishing" if ml_phishing_probability >= PHISHING_THRESHOLD else "legitimate"

    # Extract suspicious keywords if phishing
    if ml_phishing_probability >= PHISHING_THRESHOLD:
        suspicious_keywords = extract_suspicious_keywords(model=model, input_df=input_df)
    else:
        suspicious_keywords = []

    pillar2_ai_analysis = AIAnalysis(
        phishing_probability=ml_phishing_probability,
        confidence=ml_phishing_probability if ml_phishing_probability >= 0.5 else (1 - ml_phishing_probability),
        suspicious_keywords=suspicious_keywords,
        model_verdict=ml_verdict
    )

    # ========================================================
    # STEP 4: PILLAR 3 - THREAT INTELLIGENCE
    # ========================================================

    threat_intel = analyze_threat_intelligence(original_url)

    pillar3_threat_intel = ThreatIntelModel(
        signals=threat_intel['signals'],
        observations=threat_intel['observations'],
        ssl=threat_intel['data'].get('ssl'),
        redirects=threat_intel['data'].get('redirects'),
        reputation=threat_intel['data'].get('reputation')
    )

    # ========================================================
    # STEP 5: COMBINED VERDICT (Risk Fusion)
    # ========================================================

    rule_score = pillar1_rule_based.risk_score
    ai_probability = pillar2_ai_analysis.phishing_probability

    # Calculate threat intel risk score from signals
    threat_score = sum(signal.get('risk_score', 0) for signal in pillar3_threat_intel.signals)
    threat_score = min(100, threat_score)  # Cap at 100

    # Check for critical Safe Browsing threats (highest priority)
    has_critical_safe_browsing = any(
        signal.get('type') == 'safe_browsing_threat' and signal.get('severity') == 'critical'
        for signal in pillar3_threat_intel.signals
    )

    # Priority-based fusion
    if has_critical_safe_browsing:
        # Google Safe Browsing flagged as malware or phishing (highest priority)
        final_probability = max(ai_probability, 0.95)
        primary_reason = "Google Safe Browsing threat database match"
    elif rule_score >= 80:
        # Critical rule triggered (e.g., typosquatting)
        final_probability = max(ai_probability, 0.90)
        primary_reason = "Critical security rule triggered"
    elif rule_score >= 50:
        # Suspicious rules
        final_probability = max(ai_probability, 0.75)
        primary_reason = "Suspicious pattern detected by rules"
    elif threat_score >= 40:
        # High threat intelligence (lowered threshold from 60)
        final_probability = max(ai_probability, 0.80)
        primary_reason = "High threat intelligence signals"
    else:
        # Trust AI model
        final_probability = ai_probability
        primary_reason = "AI pattern analysis"

    # Final verdict
    is_phishing = final_probability >= PHISHING_THRESHOLD
    confidence = final_probability if is_phishing else (1 - final_probability)

    # ========================================================
    # STEP 6: GENERATE VERDICT SUMMARY & REASONING
    # ========================================================

    confidence_reasoning = []

    if is_phishing:
        verdict_summary = f"⚠️ PHISHING DETECTED (Confidence: {confidence:.2%})\n"
        verdict_summary += f"Primary Detection: {primary_reason}\n"

        # Add details from each pillar
        if pillar1_rule_based.triggered_rules:
            rule_names = [r['rule_name'] for r in pillar1_rule_based.triggered_rules[:2]]
            verdict_summary += f"• Rules: {', '.join(rule_names)}\n"

            # Reasoning for phishing rules
            for rule in pillar1_rule_based.triggered_rules[:2]:
                confidence_reasoning.append(f"Security rule triggered: {rule['reason']}")

        if ai_probability >= 0.7:
            verdict_summary += f"• AI: {ai_probability:.0%} phishing probability\n"
            confidence_reasoning.append(f"AI model classified as phishing with {ai_probability:.0%} probability")

        if pillar3_threat_intel.signals:
            signal_types = [s['type'] for s in pillar3_threat_intel.signals[:2]]
            verdict_summary += f"• Threat Intel: {', '.join(signal_types)}\n"

            # Reasoning for threat signals
            for signal in pillar3_threat_intel.signals[:2]:
                confidence_reasoning.append(f"Threat signal: {signal['message']}")

    else:
        verdict_summary = f"✅ SAFE (Confidence: {confidence:.2%})\n"
        verdict_summary += "No significant phishing indicators detected."

        # Reasoning for legitimate
        if not pillar1_rule_based.triggered_rules:
            confidence_reasoning.append("No phishing rules triggered")

        if ai_probability < 0.5:
            confidence_reasoning.append(f"AI model classified URL as legitimate ({(1-ai_probability):.0%} confidence)")

        # Add trust signals from observations (only when NOT phishing)
        for obs in pillar3_threat_intel.observations:
            if obs.get('category') == 'trust_signal':
                if obs['type'] == 'domain_age':
                    age_days = obs['data']['age_days']
                    age_years = age_days // 365
                    remaining_days = age_days % 365
                    age_months = remaining_days // 30

                    if age_years > 1:
                        if age_months > 0:
                            confidence_reasoning.append(f"Domain has existed for {age_years} years, {age_months} months")
                        else:
                            confidence_reasoning.append(f"Domain has existed for {age_years} years")
                elif obs['type'] == 'ssl_certificate':
                    confidence_reasoning.append(f"Valid SSL certificate from {obs['data']['issuer']}")
                elif obs['type'] == 'safe_browsing':
                    confidence_reasoning.append("URL verified clean by Google Safe Browsing")

        if not pillar3_threat_intel.signals:
            confidence_reasoning.append("No malicious threat intelligence indicators detected")

    # ========================================================
    # STEP 7: POST-PROCESS OBSERVATIONS
    # ========================================================

    # Downgrade trust_signal to informational when phishing detected
    # (old domain doesn't make typosquatting safe)
    if is_phishing:
        for obs in pillar3_threat_intel.observations:
            if obs.get('category') == 'trust_signal':
                obs['category'] = 'informational'

    # ========================================================
    # RESPONSE
    # ========================================================

    return URLResponse(
        url=original_url,
        is_phishing=is_phishing,
        confidence=round(confidence, 4),
        verdict_summary=verdict_summary,
        confidence_reasoning=confidence_reasoning,
        rule_based_detection=pillar1_rule_based,
        ai_analysis=pillar2_ai_analysis,
        threat_intelligence=pillar3_threat_intel
    )


# =========================================================
# SCREENSHOT ENDPOINT
# =========================================================

@app.post("/screenshot", response_model=ScreenshotResponse)
def create_screenshot_job(request: ScreenshotRequest):
    """
    Create a screenshot job for a given URL.

    This endpoint:
    1. Validates the URL
    2. Generates a unique job_id
    3. Creates a database entry with 'pending' status
    4. Pushes the job to Redis queue for processing

    Returns the job_id for tracking.
    """

    url = request.url.strip()
    url_analysis_id = request.url_analysis_id.strip()

    # Validate URL
    if not url:
        raise HTTPException(status_code=400, detail="URL cannot be empty")

    if not is_valid_url(url):
        raise HTTPException(status_code=400, detail="Please enter a valid URL or domain")

    if not url_analysis_id:
        raise HTTPException(status_code=400, detail="url_analysis_id cannot be empty")

    # Generate unique job ID
    job_id = str(uuid.uuid4())

    try:
        # Create database entry with 'pending' status
        insert_query = """
        INSERT INTO url_analysis_jobs
        (id, url, url_analysis_id, status, created_at, updated_at)
        VALUES (%s, %s, %s, %s, %s, %s)
        """

        now = datetime.now(timezone.utc)
        execute_query(
            insert_query,
            (job_id, url, url_analysis_id, 'pending', now, now),
            fetch=False
        )

        # Push job to Redis queue
        job_data = {
            'job_id': job_id,
            'url': url,
            'url_analysis_id': url_analysis_id
        }

        success = push_screenshot_job(job_data)

        if not success:
            raise HTTPException(
                status_code=500,
                detail="Failed to queue screenshot job"
            )

        return ScreenshotResponse(
            job_id=job_id,
            url=url,
            url_analysis_id=url_analysis_id,
            status='pending',
            message='Screenshot job created and queued successfully'
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to create screenshot job: {str(e)}"
        )


# =========================================================
# DEBUG ENDPOINTS
# =========================================================

@app.post("/debug/pillar1-rules")
def debug_pillar1(request: URLRequest):
    """Test Pillar 1: Rule-Based Detection only."""

    original_url = request.url.strip()
    if not original_url or not is_valid_url(original_url):
        raise HTTPException(status_code=400, detail="Invalid URL")

    rule_results = check_url_rules(original_url, context=None)

    return {
        "pillar": "Rule-Based Detection",
        "verdict": rule_results['verdict'],
        "risk_score": rule_results['total_risk_score'],
        "triggered_rules": rule_results['triggered_rules'],
        "summary": rule_results['summary']
    }


@app.post("/debug/pillar2-ai")
def debug_pillar2(request: URLRequest):
    """Test Pillar 2: AI Analysis only."""

    global model
    if model is None:
        raise HTTPException(status_code=500, detail="Model not loaded")

    original_url = request.url.strip()
    if not original_url or not is_valid_url(original_url):
        raise HTTPException(status_code=400, detail="Invalid URL")

    normalized_url = normalize_url(original_url)
    tokens = tokenize_url(normalized_url)

    input_df = pd.DataFrame({
        "url": [normalized_url],
        "tokens": [tokens]
    })

    ml_probability = float(model.predict_proba(input_df)[0][1])
    ml_verdict = "phishing" if ml_probability >= PHISHING_THRESHOLD else "legitimate"

    return {
        "pillar": "AI Analysis",
        "phishing_probability": round(ml_probability, 4),
        "verdict": ml_verdict,
        "threshold": PHISHING_THRESHOLD
    }


@app.post("/debug/pillar3-intel")
def debug_pillar3(request: URLRequest):
    """Test Pillar 3: Threat Intelligence only."""

    original_url = request.url.strip()
    if not original_url or not is_valid_url(original_url):
        raise HTTPException(status_code=400, detail="Invalid URL")

    threat_intel = analyze_threat_intelligence(original_url)

    return {
        "pillar": "Threat Intelligence",
        "signals": threat_intel['signals'],
        "observations": threat_intel['observations'],
        "data": threat_intel['data']
    }


# =========================================================
# CACHE MANAGEMENT
# =========================================================

@app.post("/debug/clear-caches")
def clear_all_caches():
    """Clear all caches (SSL and WHOIS)."""
    get_ssl_certificate_info_cached.cache_clear()
    get_domain_age_cached.cache_clear()
    return {
        "message": "All caches cleared",
        "ssl_cache": str(get_ssl_certificate_info_cached.cache_info()),
        "domain_cache": str(get_domain_age_cached.cache_info())
    }


# =========================================================
# HEALTH & INFO
# =========================================================

@app.get("/health")
def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "model_loaded": model is not None,
        "architecture": "Three-Pillar (Rules + AI + Threat Intel)",
        "version": "4.0.0"
    }


@app.get("/")
def root():
    """Root endpoint with architecture info."""
    return {
        "message": "URL Phishing Detection API",
        "version": "4.0.0",
        "architecture": {
            "pillar_1": "Rule-Based Detection (security rules)",
            "pillar_2": "AI Analysis (ML pattern recognition)",
            "pillar_3": "Threat Intelligence (external data)"
        },
        "endpoints": {
            "predict": "POST /predict",
            "screenshot": "POST /screenshot",
            "debug_pillar1": "POST /debug/pillar1-rules",
            "debug_pillar2": "POST /debug/pillar2-ai",
            "debug_pillar3": "POST /debug/pillar3-intel"
        },
        "status": "running"
    }

def _get_job_from_db(job_id: str):
    rows = execute_query(
        "SELECT id, status, s3_bucket, s3_key, error_message FROM url_analysis_jobs WHERE id = %s",
        (job_id,),
        fetch=True,
    )
    return dict(rows[0]) if rows else None


def _generate_presigned_url(s3_bucket: str, s3_key: str, expiry: int = 3600):
    try:
        endpoint_url = os.getenv("AWS_ENDPOINT_URL")
        s3 = boto3.client("s3", endpoint_url=endpoint_url)
        return s3.generate_presigned_url(
            "get_object",
            Params={"Bucket": s3_bucket, "Key": s3_key},
            ExpiresIn=expiry,
        )
    except ClientError:
        return None


@app.get("/jobs/{job_id}/events")
async def stream_job_events(job_id: str, request: Request):
    async def event_generator():
        previous_status = None

        while True:
            if await request.is_disconnected():
                break

            job = await asyncio.to_thread(_get_job_from_db, job_id)

            if not job:
                yield {"event": "error", "data": json.dumps({"error": "Job not found"})}
                break

            current_status = job["status"]

            if current_status != previous_status:
                payload = {"job_id": job_id, "status": current_status}

                if current_status == "completed" and job.get("s3_bucket") and job.get("s3_key"):
                    payload["screenshot_url"] = await asyncio.to_thread(
                        _generate_presigned_url, job["s3_bucket"], job["s3_key"]
                    )
                elif current_status == "failed":
                    payload["error"] = job.get("error_message")

                yield {"event": "message", "data": json.dumps(payload)}
                previous_status = current_status

            if current_status in ("completed", "failed"):
                break

            await asyncio.sleep(1)

    return EventSourceResponse(event_generator())


