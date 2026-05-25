"""
Test script for the screenshot endpoint.
"""

import requests
import json
from datetime import datetime

API_URL = "http://localhost:8000"


def test_screenshot_endpoint():
    """Test the /screenshot endpoint."""

    print("=" * 60)
    print("Testing Screenshot Endpoint")
    print("=" * 60)

    # Test data
    test_url = "https://www.google.com"
    test_analysis_id = f"test-analysis-{datetime.now().strftime('%Y%m%d-%H%M%S')}"

    print(f"\n📝 Test Data:")
    print(f"   URL: {test_url}")
    print(f"   Analysis ID: {test_analysis_id}")

    # Make request
    print(f"\n🚀 Sending POST request to {API_URL}/screenshot...")

    try:
        response = requests.post(
            f"{API_URL}/screenshot",
            json={
                "url": test_url,
                "url_analysis_id": test_analysis_id
            }
        )

        print(f"\n📊 Response Status: {response.status_code}")

        if response.status_code == 200:
            data = response.json()
            print(f"\n✅ Success! Screenshot job created:")
            print(json.dumps(data, indent=2))

            print(f"\n📌 Job ID: {data['job_id']}")
            print(f"📌 Status: {data['status']}")

            return data['job_id']
        else:
            print(f"\n❌ Error: {response.status_code}")
            print(response.text)
            return None

    except requests.exceptions.ConnectionError:
        print(f"\n❌ Connection Error: Could not connect to {API_URL}")
        print("   Make sure the API is running with: uvicorn api:app --reload --port 8000")
        return None
    except Exception as e:
        print(f"\n❌ Error: {e}")
        return None


def test_invalid_url():
    """Test with invalid URL."""

    print("\n" + "=" * 60)
    print("Testing with Invalid URL")
    print("=" * 60)

    try:
        response = requests.post(
            f"{API_URL}/screenshot",
            json={
                "url": "not-a-valid-url",
                "url_analysis_id": "test-invalid"
            }
        )

        print(f"\n📊 Response Status: {response.status_code}")

        if response.status_code == 400:
            print(f"✅ Correctly rejected invalid URL")
            print(f"   Message: {response.json()['detail']}")
        else:
            print(f"⚠️  Unexpected status code: {response.status_code}")

    except requests.exceptions.ConnectionError:
        print(f"\n❌ Connection Error: Could not connect to {API_URL}")
    except Exception as e:
        print(f"\n❌ Error: {e}")


def check_health():
    """Check API health."""

    print("\n" + "=" * 60)
    print("Checking API Health")
    print("=" * 60)

    try:
        response = requests.get(f"{API_URL}/health")

        if response.status_code == 200:
            data = response.json()
            print(f"\n✅ API is healthy")
            print(f"   Model loaded: {data['model_loaded']}")
            print(f"   Version: {data['version']}")
        else:
            print(f"\n⚠️  Health check returned {response.status_code}")

    except requests.exceptions.ConnectionError:
        print(f"\n❌ Connection Error: Could not connect to {API_URL}")
        print("   Make sure the API is running with: uvicorn api:app --reload --port 8000")
    except Exception as e:
        print(f"\n❌ Error: {e}")


if __name__ == "__main__":
    # Check API health first
    check_health()

    # Test valid request
    job_id = test_screenshot_endpoint()

    # Test invalid URL
    test_invalid_url()

    print("\n" + "=" * 60)
    print("Test Complete")
    print("=" * 60)

    if job_id:
        print(f"\n💡 To check the job in PostgreSQL:")
        print(f"   psql -U postgres -d buildblocks -c \"SELECT * FROM url_analysis_jobs WHERE id = '{job_id}';\"")

        print(f"\n💡 To check Redis queue:")
        print(f"   redis-cli LLEN screenshot_jobs")
        print(f"   redis-cli LRANGE screenshot_jobs 0 -1")
