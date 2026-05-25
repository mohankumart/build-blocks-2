"""
Test script for Reputation Engine
"""
import sys
sys.path.insert(0, 'url_detection')

from reputation_engine import analyze_domain_reputation

# Test with a well-known domain
print("Testing Reputation Engine with google.com")
print("=" * 60)

result = analyze_domain_reputation("https://google.com")

print("\nSignals (Risk Indicators):")
for signal in result['signals']:
    print(f"  - {signal['type']}: {signal['message']} (risk: {signal.get('risk_score', 0)})")

print("\nObservations (Informational):")
for obs in result['observations']:
    print(f"  - {obs['type']}: {obs['message']}")

print("\nReputation Data:")
print(f"  Domain: {result['data'].get('domain')}")

print("\n" + "=" * 60)
print("✅ Reputation Engine test completed")
