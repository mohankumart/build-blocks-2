## Three-Pillar Architecture for Phishing Detection

## Overview

The system is divided into three independent, specialized analysis engines:

```
┌─────────────────────────────────────────────────────────────────┐
│                          URL INPUT                               │
└───────────────────────────┬─────────────────────────────────────┘
                            │
           ┌────────────────┼────────────────┐
           │                │                │
           ▼                ▼                ▼
┌──────────────────┐ ┌──────────────┐ ┌──────────────────┐
│  PILLAR 1:       │ │  PILLAR 2:   │ │  PILLAR 3:       │
│  Rule-Based      │ │  AI Analysis │ │  Threat Intel    │
│  Detection       │ │              │ │                  │
└──────────────────┘ └──────────────┘ └──────────────────┘
           │                │                │
           └────────────────┼────────────────┘
                            ▼
                   ┌────────────────┐
                   │ FINAL VERDICT  │
                   └────────────────┘
```

## Pillar 1: Rule-Based Detection

**Purpose:** Explicit security rules for known attack patterns

**Module:** `rule_engine.py`

**What it checks:**
- ✅ Typosquatting (micros0ft.com)
- ✅ IP address URLs (http://192.168.1.1)
- ✅ Suspicious keyword combinations
- ✅ Non-existent domains (WHOIS fails)

**Output:**
```json
{
  "verdict": "dangerous|suspicious|safe",
  "risk_score": 0-100,
  "triggered_rules": [
    {
      "rule_name": "typosquatting",
      "severity": "high",
      "reason": "Domain mimics 'microsoft' (distance=1)",
      "risk_score": 85
    }
  ]
}
```

**Characteristics:**
- Fast (~5ms)
- Explainable (clear reasons)
- No training needed
- Easy to update

## Pillar 2: AI Analysis

**Purpose:** ML-based pattern recognition for unknown threats

**Module:** `ML Model (train.py, features.py)`

**What it analyzes:**
- ✅ Character n-grams (TF-IDF)
- ✅ Word tokens (TF-IDF)
- ✅ 8 manual features (URL length, dots, hyphens, etc.)

**Output:**
```json
{
  "phishing_probability": 0.0-1.0,
  "confidence": 0.0-1.0,
  "suspicious_keywords": ["login", "verify"],
  "model_verdict": "phishing|legitimate"
}
```

**Characteristics:**
- Learns patterns
- Handles novel attacks
- Requires training
- ~20-50ms per prediction

## Pillar 3: Threat Intelligence

**Purpose:** External data sources and historical context

**Module:** `threat_intelligence.py`

**What it gathers:**
- ✅ Domain age (WHOIS)
- ✅ SSL certificate age & issuer
- ✅ Redirect chains
- ✅ Cross-domain redirects

**Output:**
```json
{
  "risk_score": 0-100,
  "threat_level": "low|medium|high",
  "signals": [
    {
      "type": "domain_age",
      "severity": "high",
      "message": "Domain registered only 5 days ago",
      "risk_score": 30
    }
  ],
  "data": {
    "domain": {"age_days": 5, "exists": true},
    "ssl": {"age_days": 3, "issuer": "Let's Encrypt"},
    "redirects": {"count": 2, "cross_domain": true}
  }
}
```

**Characteristics:**
- External API calls (WHOIS, SSL)
- Slower (~1-3s for WHOIS)
- Contextual information
- No training needed

## Combined Verdict Logic

### Risk Fusion Formula:

```python
# Get all three scores
rule_score = rule_based_detection.risk_score  # 0-100
ai_probability = ai_analysis.phishing_probability  # 0-1
threat_score = threat_intelligence.risk_score  # 0-100

# Priority-based fusion
if rule_score >= 80:
    # Critical rule (e.g., typosquatting)
    final_probability = max(ai_probability, 0.90)
    
elif rule_score >= 50:
    # Suspicious rule
    final_probability = max(ai_probability, 0.75)
    
elif threat_score >= 60:
    # High threat intelligence
    final_probability = max(ai_probability, 0.80)
    
else:
    # Trust AI model
    final_probability = ai_probability

# Apply threshold
is_phishing = final_probability >= 0.7
```

### Decision Matrix:

| Rules | AI | Threat | Final | Reason |
|-------|----|----|-------|--------|
| 85 (typo) | 0.3 | 20 | 0.90 | Rule overrides |
| 30 | 0.9 | 70 (new domain) | 0.90 | AI + Threat boost |
| 0 | 0.95 | 10 | 0.95 | Trust AI |
| 60 (suspicious) | 0.4 | 50 | 0.75 | Rule boosts |
| 0 | 0.2 | 0 | 0.20 | Safe |

## API Response Structure

### New Format (v4.0):

```json
{
  "url": "https://micros0ft.com",
  "is_phishing": true,
  "confidence": 0.98,
  "verdict_summary": "Phishing detected with high confidence",
  
  "rule_based_detection": {
    "verdict": "dangerous",
    "risk_score": 85,
    "triggered_rules": [
      {
        "rule_name": "typosquatting",
        "reason": "Domain mimics 'microsoft'",
        "risk_score": 85
      }
    ],
    "summary": "Typosquatting detected"
  },
  
  "ai_analysis": {
    "phishing_probability": 0.65,
    "confidence": 0.65,
    "suspicious_keywords": [],
    "model_verdict": "phishing"
  },
  
  "threat_intelligence": {
    "risk_score": 15,
    "threat_level": "low",
    "signals": [],
    "data": {
      "domain": {
        "age_days": 10359,
        "creation_date": "1997-12-30",
        "exists": true
      },
      "ssl": null,
      "redirects": {
        "count": 0,
        "cross_domain": false
      }
    }
  }
}
```

### Benefits:

1. **Clear separation** - Each pillar's contribution is visible
2. **Debugging** - Easy to see which pillar flagged it
3. **Explainability** - Users understand WHY it's phishing
4. **Flexibility** - Can weight/disable individual pillars
5. **Extensibility** - Add more rules/intelligence without touching ML

## Implementation Files

| File | Purpose |
|------|---------|
| `rule_engine.py` | Pillar 1: Security rules |
| `models/model.py` + `features.py` | Pillar 2: ML model |
| `threat_intelligence.py` | Pillar 3: External data |
| `api.py` | Orchestrates all three pillars |
| `pydantic_models.py` | Response structure |

## Migration Path

### Current State:
- ✅ Pillar 1 (Rule Engine) - Created
- ✅ Pillar 2 (ML Model) - Exists  
- ✅ Pillar 3 (Threat Intelligence) - Created
- ⏳ API Integration - In Progress

### Next Steps:
1. Update `api.py` to call all three pillars
2. Structure response into three sections
3. Update frontend to display three-pillar results
4. Test with various URLs
5. Fine-tune risk fusion logic

## Benefits of Three-Pillar Approach

### vs. Monolithic ML:
- ✅ **Explainable** - Know which pillar detected it
- ✅ **Fast** - Rules catch obvious cases quickly
- ✅ **Maintainable** - Update rules without retraining
- ✅ **Comprehensive** - Multiple detection methods

### vs. Rule-Only:
- ✅ **Adaptive** - ML learns new patterns
- ✅ **Handles unknown** - Not limited to known rules
- ✅ **Contextual** - Threat intel adds depth

### Best of Both Worlds:
- Rules: Fast, explicit, maintainable
- AI: Adaptive, pattern recognition
- Intel: Context, historical data

## Example Scenarios

### Scenario 1: Typosquatting
```
URL: micros0ft.com

Pillar 1 (Rules): 85/100 - Typosquatting detected
Pillar 2 (AI): 0.40 - Not sure (never seen in training)
Pillar 3 (Intel): 15/100 - Old domain (1997)

Final: PHISHING (0.90) - Rule overrides
Reason: "Typosquatting detected: mimics 'microsoft'"
```

### Scenario 2: New Phishing Site
```
URL: secure-banking-verify-12345.com

Pillar 1 (Rules): 30/100 - Suspicious keywords
Pillar 2 (AI): 0.92 - Strong phishing signal
Pillar 3 (Intel): 70/100 - Domain 3 days old

Final: PHISHING (0.92) - AI + Intel agree
Reason: "ML pattern + New domain (3 days)"
```

### Scenario 3: Legitimate New Site
```
URL: my-new-startup.com

Pillar 1 (Rules): 0/100 - No rules triggered
Pillar 2 (AI): 0.15 - Looks legitimate
Pillar 3 (Intel): 40/100 - Domain 10 days old

Final: SAFE (0.85 confidence)
Reason: "No threats detected, though domain is new"
```

## Summary

The three-pillar architecture provides:
- **Defense in depth** (multiple detection layers)
- **Explainability** (clear reasons)
- **Flexibility** (easy to update)
- **Comprehensive** (rules + AI + context)

Each pillar is independent, testable, and maintainable!
