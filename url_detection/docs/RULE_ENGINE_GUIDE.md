# Rule Engine Architecture Guide

## Overview

The new architecture separates security rules from ML predictions for better accuracy and explainability.

## Architecture Flow

```
┌─────────────────────────────────────────────────────────────┐
│                        USER REQUEST                          │
│                     (URL to analyze)                         │
└───────────────────────────┬─────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                   STEP 1: URL VALIDATION                     │
│         ✓ Format check  ✓ Protocol  ✓ Domain syntax         │
└───────────────────────────┬─────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│              STEP 2: GATHER EXTERNAL DATA                    │
│     • SSL certificate info                                   │
│     • WHOIS domain age                                       │
│     • Redirect analysis                                      │
└───────────────────────────┬─────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│         STEP 3: RULE ENGINE (Security Checks)                │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ 1. Typosquatting Rule         (weight: 85)           │  │
│  │    ✓ micros0ft.com → microsoft                       │  │
│  └──────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ 2. Non-Existent Domain Rule   (weight: 95)           │  │
│  │    ✓ WHOIS failed → domain doesn't exist            │  │
│  └──────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ 3. New Domain Rule            (weight: 60)           │  │
│  │    ✓ Registered < 30 days ago                        │  │
│  └──────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ 4. New SSL Certificate Rule   (weight: 40)           │  │
│  │    ✓ SSL cert < 7 days old                           │  │
│  └──────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ 5. IP Address URL Rule        (weight: 70)           │  │
│  │    ✓ http://192.168.1.1 instead of domain           │  │
│  └──────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ 6. Suspicious Keywords Rule   (weight: 30)           │  │
│  │    ✓ 2+ keywords: verify, secure, account, etc.     │  │
│  └──────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ 7. Cross-Domain Redirect Rule (weight: 50)           │  │
│  │    ✓ Redirects to different domain                   │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                              │
│  Output: Risk Score (0-100), Triggered Rules                │
└───────────────────────────┬─────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│         STEP 4: ML MODEL (Pattern Detection)                 │
│                                                              │
│  • TF-IDF Character N-grams (300 features)                  │
│  • TF-IDF Word Tokens (5000 features)                       │
│  • Manual Features (10 features)                            │
│                                                              │
│  Output: Phishing Probability (0.0-1.0)                     │
└───────────────────────────┬─────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│       STEP 5: COMBINED RISK ENGINE (Smart Fusion)            │
│                                                              │
│  IF rule_risk >= 80:  (Critical)                            │
│      final_prob = max(ml_prob, 0.90)  ← Rule overrides      │
│                                                              │
│  ELIF rule_risk >= 50: (Suspicious)                         │
│      final_prob = max(ml_prob, 0.75)  ← Rule boosts ML      │
│                                                              │
│  ELSE:                 (No major rules)                     │
│      final_prob = ml_prob              ← Trust ML           │
│                                                              │
│  Output: Final Phishing Probability                         │
└───────────────────────────┬─────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│              STEP 6: FINAL VERDICT & RESPONSE                │
│                                                              │
│  • is_phishing: final_prob >= 0.7                           │
│  • confidence: calculated from probability                  │
│  • summary: human-readable explanation                      │
│  • triggered_rules: list of security concerns               │
│                                                              │
└───────────────────────────┬─────────────────────────────────┘
                            │
                            ▼
                     ┌─────────────┐
                     │   RESPONSE  │
                     └─────────────┘
```

## Rule Engine Rules

### 1. **Typosquatting Rule** (Weight: 85)

**What it detects:** Domains that are typos of popular brands

**Examples:**
- `micros0ft.com` → microsoft (distance=1) ✅
- `paypa1.com` → paypal (distance=1) ✅
- `g00gle.com` → google (distance=2) ✅

**Why it's strong:** Typosquatting is a deliberate phishing technique

### 2. **Non-Existent Domain Rule** (Weight: 95)

**What it detects:** Domains that don't exist (WHOIS fails)

**Examples:**
- `fake-bank-login-12345.com` (not registered) ✅

**Why it's critical:** Can't be legitimate if it doesn't exist!

### 3. **New Domain Rule** (Weight: 60)

**What it detects:** Domains registered < 30 days ago

**Examples:**
- Domain registered 5 days ago ✅

**Why it matters:** Phishing sites are often newly created

### 4. **New SSL Certificate Rule** (Weight: 40)

**What it detects:** SSL certificates < 7 days old

**Examples:**
- SSL cert issued 2 days ago ✅

**Why it matters:** Legitimate sites rarely change SSL frequently

### 5. **IP Address URL Rule** (Weight: 70)

**What it detects:** URLs using IP instead of domain

**Examples:**
- `http://192.168.1.1/login` ✅
- `https://203.0.113.42/secure` ✅

**Why it's suspicious:** Legitimate sites use domain names

### 6. **Suspicious Keywords Rule** (Weight: 30)

**What it detects:** 2+ suspicious keywords in URL

**Examples:**
- `secure-account-verify-login.com` (4 keywords) ✅
- `banking-update-urgent.net` (3 keywords) ✅

**Why it's medium risk:** Can appear in legitimate URLs too

### 7. **Cross-Domain Redirect Rule** (Weight: 50)

**What it detects:** Redirects to a different domain

**Examples:**
- `safe.com` → `malicious.ru` ✅

**Why it matters:** URL masking technique

## Combined Risk Engine Logic

### Priority Levels:

**1. Critical (Risk ≥ 80):**
- Typosquatting detected
- Domain doesn't exist
- Forces minimum 90% phishing probability

**2. Suspicious (Risk ≥ 50):**
- Multiple medium-risk rules triggered
- Forces minimum 75% phishing probability

**3. Safe (Risk < 50):**
- No major rules triggered
- Trust ML model prediction

### Examples:

| URL | Rule Score | ML Score | Final Score | Reason |
|-----|-----------|----------|-------------|---------|
| `micros0ft.com` | 85 | 0.40 | 0.90 | Typosquatting overrides ML |
| `new-site.com` (5 days) | 60 | 0.30 | 0.75 | New domain boosts to suspicious |
| `google.com` | 0 | 0.05 | 0.05 | No rules, trust ML |
| `fake-nonexistent.xyz` | 95 | 0.50 | 0.90 | Domain doesn't exist - critical |

## Advantages Over Pure ML

### **1. Explainability**
- Users see WHY a URL is flagged
- "Typosquatting detected" vs "Model says 85%"

### **2. Handles Edge Cases**
- New phishing techniques not in training data
- Typos of brands added after training

### **3. Fail-Safe**
- Critical rules always trigger
- ML can't override typosquatting detection

### **4. Confidence**
- High confidence for rule-based detections
- Lower confidence for pure ML predictions

### **5. Debugging**
- Easy to test individual rules
- `/debug/rules-only` endpoint

## API Endpoints

### Main Prediction (with Rules + ML)
```bash
POST /predict
{
  "url": "https://micros0ft.com"
}
```

### Debug: Rules Only (no ML)
```bash
POST /debug/rules-only
{
  "url": "https://micros0ft.com"
}
```

### Health Check
```bash
GET /health
```

## Usage

### Starting the Server

**Old API (ML only):**
```bash
uvicorn api:app --reload --port 8000
```

**New API (Rules + ML):**
```bash
uvicorn api_refactored:app --reload --port 8000
```

### Testing

```bash
# Test typosquatting
curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d '{"url": "https://micros0ft.com"}'

# Test rules only
curl -X POST http://localhost:8000/debug/rules-only \
  -H "Content-Type: application/json" \
  -d '{"url": "https://micros0ft.com"}'
```

## Migration Path

### Phase 1: Testing (Current)
- Keep both APIs running
- `api.py` - original (port 8000)
- `api_refactored.py` - new (port 8001)
- Compare results

### Phase 2: Switchover
- Rename `api.py` → `api_old.py`
- Rename `api_refactored.py` → `api.py`
- Use new architecture

### Phase 3: Optimization
- Add more rules as needed
- Fine-tune weights
- Add rule analytics

## Adding New Rules

```python
# In rule_engine.py

class MyCustomRule(SecurityRule):
    """Description of what this detects."""

    def __init__(self):
        super().__init__(
            name="my_custom_rule",
            weight=50,  # Risk score 0-100
            description="My custom security check"
        )

    def check(self, url, context=None):
        # Your detection logic here
        
        if condition_met:
            return {
                "triggered": True,
                "risk_score": self.weight,
                "reason": "Explanation of why",
                "data": {...}
            }
        
        return {
            "triggered": False,
            "risk_score": 0,
            "reason": "No issue",
            "data": None
        }

# Add to RuleEngine.__init__():
self.rules.append(MyCustomRule())
```

## Summary

✅ **Rule Engine:** Explicit security checks with clear explanations  
✅ **ML Model:** Pattern recognition for unknown threats  
✅ **Combined:** Best of both worlds with smart fusion  
✅ **Explainable:** Users know why URL is flagged  
✅ **Extensible:** Easy to add new rules  

The new architecture provides **defense in depth** - multiple layers working together!
