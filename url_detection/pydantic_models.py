"""
Pydantic models for request/response validation.
"""

from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional


class URLRequest(BaseModel):
    """Request model for URL analysis."""
    url: str = Field(..., description="URL to analyze")


class ScreenshotRequest(BaseModel):
    """Request model for screenshot job."""
    url: str = Field(..., description="URL to capture screenshot")
    url_analysis_id: str = Field(..., description="URL analysis ID for tracking")


class ScreenshotResponse(BaseModel):
    """Response model for screenshot job creation."""
    job_id: str
    url: str
    url_analysis_id: str
    status: str
    message: str
    s3_key: Optional[str] = None
    s3_bucket: Optional[str] = None


# =========================================================
# SECTION MODELS (Three-Pillar Architecture)
# =========================================================

class RuleBasedDetection(BaseModel):
    """Rule-based detection results."""
    verdict: str  # 'safe', 'suspicious', 'dangerous'
    risk_score: float  # 0-100
    triggered_rules: List[Dict[str, Any]]
    summary: str


class AIAnalysis(BaseModel):
    """AI/ML model analysis results."""
    phishing_probability: float  # 0.0-1.0
    confidence: float  # 0.0-1.0
    suspicious_keywords: List[str]
    model_verdict: str  # 'legitimate', 'phishing'


class ThreatIntelligence(BaseModel):
    """Threat intelligence data."""
    signals: List[Dict[str, Any]]  # Actual threats (each has risk_score field)
    observations: List[Dict[str, Any]]  # Neutral technical findings (informational only)
    ssl: Optional[Dict[str, Any]] = None
    redirects: Optional[Dict[str, Any]] = None
    reputation: Optional[Dict[str, Any]] = None  # Reputation Engine data (domain age + Google Safe Browsing)


# =========================================================
# UNIFIED RESPONSE MODEL
# =========================================================

class URLResponse(BaseModel):
    """
    Unified response model with three-pillar architecture:
    1. Rule-based Detection
    2. AI Analysis
    3. Threat Intelligence
    """
    url: str
    is_phishing: bool
    confidence: float
    verdict_summary: str
    confidence_reasoning: List[str]  # Human-readable explanation of the verdict

    # Three pillars
    rule_based_detection: RuleBasedDetection
    ai_analysis: AIAnalysis
    threat_intelligence: ThreatIntelligence
