"""
Test script to demonstrate the new response structure
Domain info is now in reputation, not at the top level
"""
import sys
sys.path.insert(0, 'url_detection')

from pydantic_models import ThreatIntelligence

print("New Threat Intelligence Response Structure")
print("=" * 70)
print("\nOLD Structure (deprecated):")
print("""
threat_intelligence: {
    "signals": [...],
    "observations": [...],
    "domain": {...},           <-- REMOVED (redundant)
    "ssl": {...},
    "redirects": {...}
}
""")

print("\nNEW Structure (current):")
print("""
threat_intelligence: {
    "signals": [...],
    "observations": [...],
    "ssl": {...},
    "redirects": {...},
    "reputation": {            <-- NEW (contains domain info)
        "domain": {
            "creation_date": "2024-12-01",
            "age_days": 163,
            "whois_domain": "example.com",
            "exists": true
        }
    }
}
""")

print("\n" + "=" * 70)
print("Benefits:")
print("  ✅ No redundancy - domain info only in one place")
print("  ✅ Clear separation - reputation data grouped together")
print("  ✅ Extensible - easy to add more reputation signals")
print("  ✅ Backwards compatible - existing SSL and redirect fields unchanged")
print("=" * 70)
