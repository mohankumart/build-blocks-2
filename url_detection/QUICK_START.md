# Screenshot Endpoint - Quick Start Guide

## 🎯 What You Got

A new `/screenshot` endpoint that:
- ✅ Accepts URL and analysis ID
- ✅ Generates unique job ID (UUID)
- ✅ Stores job in PostgreSQL
- ✅ Queues job in Redis for worker processing
- ✅ Returns job details immediately

## 📁 New Files

```
url_detection/
├── database.py              # PostgreSQL utilities
├── redis_queue.py           # Redis queue management
├── test_screenshot.py       # Test script
├── setup_screenshot.sh      # Setup automation
├── SCREENSHOT_README.md     # Detailed documentation
├── IMPLEMENTATION_SUMMARY.md # What was built
└── QUICK_START.md          # This file
```

## 🚀 Quick Setup (5 minutes)

### 1. Run Setup Script
```bash
cd url_detection
./setup_screenshot.sh
```

This will:
- Install Python dependencies (redis, psycopg2-binary, asyncpg)
- Check PostgreSQL and Redis installations
- Create database if needed
- Test connections

### 2. Start the API
```bash
uvicorn api:app --reload --port 8000
```

### 3. Test It
```bash
# In another terminal
python test_screenshot.py
```

## 💡 Usage Example

```bash
curl -X POST "http://localhost:8000/screenshot" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://example.com",
    "url_analysis_id": "my-analysis-123"
  }'
```

**Response:**
```json
{
  "job_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "url": "https://example.com",
  "url_analysis_id": "my-analysis-123",
  "status": "pending",
  "message": "Screenshot job created and queued successfully"
}
```

## 🔍 Verify It Works

### Check Database
```bash
psql -U postgres -d buildblocks -c "SELECT id, url, status, created_at FROM url_analysis_jobs ORDER BY created_at DESC LIMIT 5;"
```

### Check Redis Queue
```bash
redis-cli LLEN screenshot_jobs
redis-cli LRANGE screenshot_jobs 0 -1
```

## 📊 Database Schema

```sql
CREATE TABLE url_analysis_jobs (
    id UUID PRIMARY KEY,
    url TEXT NOT NULL,
    url_analysis_id TEXT NOT NULL,
    status VARCHAR(50) NOT NULL,          -- 'pending', 'processing', 'completed', 'failed'
    screenshot_url TEXT,                   -- Set by worker
    error_message TEXT,                    -- Set by worker if failed
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL,
    completed_at TIMESTAMP                 -- Set by worker when done
);
```

## 🔧 Configuration

Default values (override with environment variables):

```bash
# PostgreSQL
DB_HOST=localhost
DB_PORT=5432
DB_NAME=buildblocks
DB_USER=postgres
DB_PASSWORD=postgres

# Redis
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
```

## 🎯 What's Next?

The endpoint is complete and working! To process the jobs, you need to implement a worker that:

1. **Pops jobs from Redis**
   ```python
   from redis_queue import pop_screenshot_job
   job = pop_screenshot_job()
   ```

2. **Captures screenshots**
   - Use Playwright, Puppeteer, or Selenium
   - Upload to S3 or local storage

3. **Updates the database**
   ```python
   from database import execute_query
   execute_query(
       "UPDATE url_analysis_jobs SET status=%s, screenshot_url=%s WHERE id=%s",
       ('completed', 'https://s3.../screenshot.png', job_id)
   )
   ```

See [SCREENSHOT_README.md](SCREENSHOT_README.md) for worker implementation guide.

## 🆘 Troubleshooting

### PostgreSQL not connecting?
```bash
# Check if running
psql -U postgres -c "SELECT 1"

# Create database manually
psql -U postgres -c "CREATE DATABASE buildblocks;"
```

### Redis not connecting?
```bash
# Check if running
redis-cli ping

# Start Redis
brew services start redis  # macOS
sudo systemctl start redis  # Linux
```

### Dependencies not installing?
```bash
# Upgrade pip first
pip install --upgrade pip

# Install dependencies
pip install -r requirements.txt
```

## 📚 Documentation

- **[SCREENSHOT_README.md](SCREENSHOT_README.md)** - Complete documentation
- **[IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md)** - Technical details
- **[test_screenshot.py](test_screenshot.py)** - Test script with examples

## ✅ API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/screenshot` | POST | Create screenshot job |
| `/predict` | POST | URL phishing detection |
| `/health` | GET | Health check |
| `/` | GET | API info |

## 📝 Example Python Client

```python
import requests

def create_screenshot_job(url, analysis_id):
    response = requests.post(
        "http://localhost:8000/screenshot",
        json={
            "url": url,
            "url_analysis_id": analysis_id
        }
    )
    return response.json()

# Usage
result = create_screenshot_job("https://example.com", "analysis-001")
print(f"Job ID: {result['job_id']}")
print(f"Status: {result['status']}")
```

---

**🎉 That's it! Your screenshot endpoint is ready to use.**

For questions or issues, see the detailed documentation in SCREENSHOT_README.md.
