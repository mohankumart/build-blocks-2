# Reputation Engine Architecture

## System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                 URL Phishing Detection API                  │
│                   (Three-Pillar System)                     │
└─────────────────────────────────────────────────────────────┘
                              │
           ┌──────────────────┼──────────────────┐
           │                  │                  │
           ▼                  ▼                  ▼
    ┌───────────┐      ┌───────────┐     ┌──────────────┐
    │  Pillar 1 │      │  Pillar 2 │     │   Pillar 3   │
    │   Rules   │      │    AI     │     │   Threat     │
    │           │      │  Analysis │     │ Intelligence │
    └───────────┘      └───────────┘     └──────────────┘
                                                 │
                        ┌────────────────────────┼────────────────────────┐
                        │                        │                        │
                        ▼                        ▼                        ▼
                ┌───────────────┐      ┌─────────────────┐      ┌──────────────┐
                │   REPUTATION  │      │ SSL Certificate │      │   Redirect   │
                │     ENGINE    │      │    Analysis     │      │   Analysis   │
                └───────────────┘      └─────────────────┘      └──────────────┘
                        │
                        │
                        ▼
                ┌───────────────┐
                │  Domain Age   │
                │   Analysis    │
                │   (WHOIS)     │
                └───────────────┘
```

## Module Dependencies

```
api.py
  ├── rule_engine.py
  │     └── reputation_engine.py (get_domain_age)
  │
  ├── threat_intelligence.py
  │     ├── reputation_engine.py (analyze_domain_reputation)
  │     ├── domain_info.py (get_ssl_certificate_age)
  │     └── redirect_analysis.py
  │
  └── pydantic_models.py
        └── ThreatIntelligence (includes reputation field)
```

## Data Flow

```
1. User Request
   └─> URL: "https://example.com"

2. Rule-Based Detection (Pillar 1)
   └─> Uses: reputation_engine.get_domain_age()
   └─> Checks: NonExistentDomainRule

3. AI Analysis (Pillar 2)
   └─> ML model prediction

4. Threat Intelligence (Pillar 3)
   │
   ├─> Reputation Engine
   │   ├─> get_domain_age()
   │   ├─> analyze_domain_reputation()
   │   └─> Returns: { signals, observations, data }
   │
   ├─> SSL Certificate Analysis
   │   └─> get_ssl_certificate_age()
   │
   └─> Redirect Analysis
       └─> analyze_redirects()

5. Response Structure
   {
     "threat_intelligence": {
       "signals": [...],
       "observations": [...],
       "domain": {...},
       "ssl": {...},
       "redirects": {...},
       "reputation": {           <-- NEW
         "domain": {
           "creation_date": "...",
           "age_days": 163,
           "whois_domain": "...",
           "exists": true
         }
       }
     }
   }
```

## Reputation Engine Components

### Current Implementation

```python
reputation_engine.py
├── get_domain_age(url)
│   └── Returns: { domain_creation_date, domain_age_days, whois_domain }
│
├── get_domain_age_cached(domain)
│   └── LRU cached version
│
└── analyze_domain_reputation(url)
    └── Returns: { signals, observations, data }
        ├── signals: Risk indicators with scores
        ├── observations: Informational findings
        └── data: Raw reputation data
```

### Risk Scoring Logic

```
Domain Age          Risk Level      Score    Severity
─────────────────────────────────────────────────────────
< 7 days            Extremely New     40      Critical
< 30 days           Very New          30      High
< 90 days           Relatively New    15      Medium
90-365 days         Established        0      Informational
> 365 days          Trusted            0      Trust Signal
```

## Future Extensions

The Reputation Engine can be extended to include:

```
reputation_engine.py (Future)
├── Domain Reputation
│   ├── Domain Age (✅ IMPLEMENTED)
│   ├── Domain History
│   ├── Registration Patterns
│   └── Abuse Records
│
├── IP Reputation
│   ├── IP Blocklists
│   ├── Geolocation Analysis
│   └── Hosting Provider Reputation
│
├── Certificate Reputation
│   ├── CA Trust Scores
│   ├── Certificate Age
│   └── Revocation Status
│
└── External Reputation Sources
    ├── VirusTotal
    ├── URLhaus
    ├── PhishTank
    └── Google Safe Browsing
```

## Integration Points

### 1. Rule Engine Integration
- `NonExistentDomainRule` uses `get_domain_age()` to check if domain exists
- Can be extended to add domain age rules

### 2. Threat Intelligence Integration
- Calls `analyze_domain_reputation()` to get full reputation analysis
- Merges reputation signals with other threat signals

### 3. API Response Integration
- Reputation data included in `threat_intelligence.reputation` field
- Clients can access reputation data separately from other intelligence

## Testing

```python
# Test Reputation Engine
from reputation_engine import analyze_domain_reputation

result = analyze_domain_reputation("https://google.com")

# Result structure:
{
  "signals": [
    {
      "type": "domain_age",
      "severity": "critical",
      "message": "Domain registered only 5 days ago",
      "risk_score": 40
    }
  ],
  "observations": [
    {
      "type": "domain_age",
      "category": "trust_signal",
      "message": "Domain registered 8000 days ago",
      "data": {"age_days": 8000}
    }
  ],
  "data": {
    "domain": {
      "creation_date": "1997-09-15",
      "age_days": 10000,
      "whois_domain": "google.com",
      "exists": true
    }
  }
}
```
