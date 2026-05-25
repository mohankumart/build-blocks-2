# URL Detection - Project Structure

## 📁 Directory Organization

```
url_detection/
├── api.py                          # Main FastAPI application
├── pydantic_models.py              # Request/Response models
│
├── pillars/                        # Three-Pillar Architecture
│   ├── rule_engine/
│   │   └── rule_engine.py          # Pillar 1: Security rules (typosquatting, IP, keywords)
│   ├── ai_analysis/
│   │   ├── features.py             # Feature extraction & tokenization
│   │   ├── train.py                # Model training
│   │   ├── keyword_extraction.py   # Suspicious keyword extraction
│   │   └── url_phishing_model.pkl  # Trained ML model
│   └── threat_intelligence/
│       └── threat_intelligence.py  # Pillar 3: External data (domain age, SSL, redirects)
│
├── utils/                          # Shared utilities
│   ├── config.py                   # Configuration constants
│   ├── domain_info.py              # WHOIS & SSL lookups
│   ├── redirect_analysis.py        # Redirect chain analysis
│   └── url_validation.py           # URL validation
│
├── data/                           # Training data
│   ├── dataset.csv                 # Phishing + legitimate URLs
│   ├── training_data.py            # Data loading utilities
│   └── README.md
│
├── models/                         # Model architecture
│   └── model.py                    # Logistic Regression pipeline
│
├── docs/                           # Documentation
│   ├── README.md                   # Main documentation
│   ├── THREE_PILLAR_ARCHITECTURE.md
│   ├── DEPLOYMENT_READY_V4.md
│   ├── RULE_ENGINE_GUIDE.md
│   └── ...
│
└── legacy/                         # Backup files
    ├── api_old.py
    ├── api_v3_backup.py
    └── domain_info_old_complex.py
```

## 🏗️ Architecture

### Three Pillars

1. **Rule Engine** (`pillars/rule_engine/`)
   - Fast, explicit security rules
   - No external API calls
   - Rules: Typosquatting, IP URLs, Suspicious keywords, Non-existent domains

2. **AI Analysis** (`pillars/ai_analysis/`)
   - ML pattern recognition
   - Logistic Regression with TF-IDF features
   - Suspicious keyword extraction

3. **Threat Intelligence** (`pillars/threat_intelligence/`)
   - External data gathering
   - WHOIS lookups, SSL certificates, Redirect analysis
   - Separates signals (threats) from observations (info)

### Data Flow

```
URL → api.py
      ├─> Rule Engine        (fast, ~5ms)
      ├─> AI Analysis        (medium, ~20-50ms)
      └─> Threat Intelligence (slow, ~1-3s)
           ↓
      Risk Fusion
           ↓
      Final Verdict + Confidence Reasoning
```

## 🚀 Running the Application

```bash
# Start server
uvicorn api:app --reload --port 8000

# Test endpoints
curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com"}'

# Debug individual pillars
curl -X POST http://localhost:8000/debug/pillar1-rules -d '{"url": "..."}'
curl -X POST http://localhost:8000/debug/pillar2-ai -d '{"url": "..."}'
curl -X POST http://localhost:8000/debug/pillar3-intel -d '{"url": "..."}'
```

## 📝 Key Files

| File | Purpose |
|------|---------|
| `api.py` | Main FastAPI app, orchestrates three pillars |
| `pillars/rule_engine/rule_engine.py` | Security rules (typosquatting, etc.) |
| `pillars/ai_analysis/features.py` | Feature extraction for ML |
| `pillars/threat_intelligence/threat_intelligence.py` | External data gathering |
| `utils/domain_info.py` | WHOIS & SSL certificate lookups |
| `utils/config.py` | Configuration (thresholds, timeouts) |
| `pydantic_models.py` | API request/response models |

## 🔧 Configuration

Edit `utils/config.py` to adjust:
- `PHISHING_THRESHOLD`: Classification threshold (default: 0.7)
- `MAX_REDIRECTS`: Maximum redirect depth (default: 5)
- `REDIRECT_TIMEOUT`: Timeout for redirect analysis (default: 5s)
- `ALLOWED_ORIGINS`: CORS configuration

## 📊 Model Training

```bash
# Retrain the ML model
python3 pillars/ai_analysis/train.py

# Model is saved to: pillars/ai_analysis/url_phishing_model.pkl
```

## 🧪 Testing

```bash
# Test individual components
python3 -c "from pillars.rule_engine.rule_engine import check_url_rules; print(check_url_rules('https://paypa1.com'))"
python3 -c "from pillars.threat_intelligence.threat_intelligence import analyze_threat_intelligence; print(analyze_threat_intelligence('https://google.com'))"
```

## 📚 Documentation

- `docs/THREE_PILLAR_ARCHITECTURE.md` - Architecture overview
- `docs/DEPLOYMENT_READY_V4.md` - Deployment guide & test results
- `docs/RULE_ENGINE_GUIDE.md` - Rule engine details
- `docs/BRANDS_CONFIG.md` - Typosquatting brand list configuration

## 🔒 Security Features

- ✅ SSRF protection in redirect analysis
- ✅ URL validation before processing
- ✅ Timeout controls for external calls
- ✅ SSL verification
- ✅ Caching for WHOIS/SSL lookups

## 🎯 Response Structure

```json
{
  "url": "...",
  "is_phishing": true/false,
  "confidence": 0.95,
  "confidence_reasoning": [
    "Human-readable explanations..."
  ],
  "rule_based_detection": {
    "verdict": "safe|suspicious|dangerous",
    "risk_score": 85,
    "triggered_rules": [...]
  },
  "ai_analysis": {
    "phishing_probability": 0.92,
    "model_verdict": "phishing"
  },
  "threat_intelligence": {
    "signals": [],  // Actual threats
    "observations": [  // Neutral info
      {
        "type": "domain_age",
        "category": "trust_signal|informational",
        "message": "Domain has existed for 28 years, 8 months"
      }
    ]
  }
}
```

## Version

**v4.0** - Three-Pillar Architecture with explainability
