"""
Extract brands from Tranco zip file and update POPULAR_DOMAINS in features.py.
"""

import zipfile
import re
from pathlib import Path
from collections import Counter


def extract_brand_name(domain):
    """
    Extract brand name from domain.
    Example: google.com → google
    """
    # Remove www.
    domain = domain.replace('www.', '')

    # Split by dots and take the main part (before TLD)
    parts = domain.split('.')

    if len(parts) >= 2:
        return parts[-2]  # e.g., "google" from "google.com"

    return domain


def load_tranco_from_zip(zip_path, top_n=5000):
    """
    Load domains from Tranco zip file.

    Args:
        zip_path: Path to tranco zip file
        top_n: Number of top domains to load

    Returns:
        List of domains
    """

    print(f"📂 Loading Tranco data from: {zip_path}")

    domains = []

    with zipfile.ZipFile(zip_path, 'r') as z:
        # Get the CSV file inside (usually named like "top-1m.csv")
        csv_files = [f for f in z.namelist() if f.endswith('.csv')]

        if not csv_files:
            raise ValueError("No CSV file found in zip")

        csv_file = csv_files[0]
        print(f"📄 Reading: {csv_file}")

        with z.open(csv_file) as f:
            for i, line in enumerate(f):
                if i >= top_n:
                    break

                # Decode bytes to string
                line = line.decode('utf-8').strip()

                # Format: rank,domain
                parts = line.split(',')
                if len(parts) >= 2:
                    domain = parts[1].strip()
                    if domain:
                        domains.append(domain)

    print(f"✅ Loaded {len(domains)} domains")
    return domains


def filter_brands(domains, min_length=3, max_length=20):
    """
    Filter domains to get clean brand names.
    Remove generic/technical domains, CDNs, etc.
    """

    brands = set()

    # Skip these generic/technical domains
    skip_keywords = [
        'google-analytics', 'googleapis', 'googleusercontent',
        'cloudflare', 'cdn', 'static', 'assets', 'content',
        'localhost', 'wordpress', 'blogspot', 'amazonaws',
        'akamai', 'azure', 'blob', 'storage', 'cloudfront'
    ]

    # Skip pure technical domains
    skip_exact = {
        'www', 'com', 'org', 'net', 'edu', 'gov',
        'api', 'web', 'app', 'mail', 'login'
    }

    for domain in domains:
        brand = extract_brand_name(domain)

        # Filter criteria
        if (
            min_length <= len(brand) <= max_length and
            brand not in skip_exact and
            not any(skip in brand for skip in skip_keywords) and
            not brand.isdigit() and  # Skip pure numbers
            not brand.startswith('xn--')  # Skip punycode
        ):
            brands.add(brand)

    return sorted(list(brands))


def get_priority_brands():
    """
    Priority brands that MUST be included (most targeted in phishing).
    """
    return [
        # Tech Giants
        "google", "microsoft", "amazon", "facebook", "apple", "meta",
        "yahoo", "outlook", "gmail", "hotmail",

        # Social Media
        "instagram", "linkedin", "twitter", "whatsapp", "telegram",
        "snapchat", "tiktok", "reddit", "youtube",

        # E-commerce
        "ebay", "walmart", "shopify", "etsy", "alibaba",

        # Streaming
        "netflix", "spotify", "hulu", "disney", "hbo",

        # Payment & Finance
        "paypal", "stripe", "venmo", "coinbase", "binance",
        "square", "cashapp",

        # US Banks
        "chase", "wellsfargo", "bankofamerica", "citibank", "usbank",
        "capitalone", "americanexpress", "discover",

        # Indian Banks
        "hdfc", "icici", "sbi", "axis", "kotak", "paytm",

        # Business Tools
        "github", "gitlab", "slack", "zoom", "salesforce",
        "dropbox", "box", "adobe", "office365",

        # Government/Shipping
        "irs", "usps", "fedex", "ups", "dhl"
    ]


def combine_brands(tranco_brands, priority_brands, max_total=500):
    """
    Combine priority brands with Tranco brands.
    Priority brands come first, then fill with Tranco brands.

    Args:
        tranco_brands: Brands extracted from Tranco
        priority_brands: Priority brands (most targeted)
        max_total: Maximum total brands (default 500)
    """

    final_brands = []
    seen = set()

    # Add priority brands first
    for brand in priority_brands:
        if brand not in seen:
            final_brands.append(brand)
            seen.add(brand)

    # Fill remaining slots with Tranco brands
    for brand in tranco_brands:
        if brand not in seen and len(final_brands) < max_total:
            final_brands.append(brand)
            seen.add(brand)

    return final_brands


def write_brands_to_file(brands, file_path='popular_brands.txt'):
    """
    Write brands to a text file (one brand per line).
    """

    print(f"\n📝 Writing brands to {file_path}...")

    with open(file_path, 'w') as f:
        for brand in brands:
            f.write(brand + '\n')

    print(f"✅ Wrote {len(brands)} brands to {file_path}")
    return True


def main():
    """Main execution"""

    print("🚀 Extract Brands from Tranco Zip File\n")
    print("=" * 70)

    # Find tranco zip file
    zip_path = Path(__file__).parent / "data" / "tranco_3Q25L-1m.csv.zip"

    if not zip_path.exists():
        print(f"❌ Tranco zip file not found: {zip_path}")
        print("\nSearching for any tranco zip files...")

        # Search in data directory
        data_dir = Path(__file__).parent / "data"
        zip_files = list(data_dir.glob("*.zip"))

        if zip_files:
            print(f"Found: {zip_files}")
            zip_path = zip_files[0]
            print(f"Using: {zip_path}")
        else:
            print("No zip files found in data/ directory")
            return

    # Load domains from Tranco (increase to get more brands)
    tranco_domains = load_tranco_from_zip(zip_path, top_n=10000)  # Read top 10k domains

    # Extract brand names
    print(f"\n🔍 Extracting brand names...")
    tranco_brands = filter_brands(tranco_domains, min_length=3, max_length=20)
    print(f"✅ Extracted {len(tranco_brands)} unique brands from Tranco")

    # Get priority brands
    priority_brands = get_priority_brands()
    print(f"✅ {len(priority_brands)} priority brands (most targeted)")

    # Combine: priority first, then Tranco
    final_brands = combine_brands(tranco_brands, priority_brands, max_total=200)  # Extract 200 brands (better performance)

    print(f"\n🎯 Final list: {len(final_brands)} brands")
    print(f"   - Priority brands: {len(priority_brands)}")
    print(f"   - From Tranco: {len(final_brands) - len(priority_brands)}")

    # Show sample
    print(f"\n📋 First 30 brands:")
    for i in range(0, min(30, len(final_brands)), 10):
        chunk = final_brands[i:i+10]
        print("  " + ", ".join(chunk))

    # Verify critical brands are present
    critical = ["google", "paypal", "facebook", "amazon", "microsoft", "netflix"]
    print(f"\n🔍 Verifying critical brands:")
    for brand in critical:
        status = "✅" if brand in final_brands else "❌ MISSING"
        print(f"  {status} {brand}")

    # Write to text file
    print(f"\n" + "=" * 70)
    success = write_brands_to_file(final_brands, 'popular_brands.txt')

    if success:
        print(f"\n✅ SUCCESS! Brands written to popular_brands.txt")
        print(f"\nNext steps:")
        print(f"  1. features.py will read from popular_brands.txt")
        print(f"  2. Retrain your model: python3 train.py")
    else:
        print(f"\n⚠️  Could not write brands file")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
