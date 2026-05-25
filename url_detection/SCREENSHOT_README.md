# Screenshot Job Endpoint

## Overview

The `/screenshot` endpoint allows you to create screenshot jobs for URLs. Jobs are queued in Redis and stored in PostgreSQL for tracking.

## Database Setup

### 1. Create PostgreSQL Database

```bash
# Connect to PostgreSQL
psql -U postgres

# Create database
CREATE DATABASE buildblocks;

# Connect to the database
\c buildblocks
```

The table will be created automatically when the API starts.

### 2. Install Redis

```bash
# macOS
brew install redis
brew services start redis

# Linux (Ubuntu/Debian)
sudo apt-get install redis-server
sudo systemctl start redis

# Verify Redis is running
redis-cli ping  # should return "PONG"
```

## Installation

```bash
# Install dependencies
pip install -r requirements.txt
```

## Environment Variables (Optional)

You can configure database and Redis connections via environment variables:

```bash
# PostgreSQL
export DB_HOST=localhost
export DB_PORT=5432
export DB_NAME=buildblocks
export DB_USER=postgres
export DB_PASSWORD=postgres

# Redis
export REDIS_HOST=localhost
export REDIS_PORT=6379
export REDIS_DB=0
```

## API Usage

### Create Screenshot Job

**Endpoint:** `POST /screenshot`

**Request Body:**
```json
{
  "url": "https://example.com",
  "url_analysis_id": "unique-analysis-id-123"
}
```

**Response:**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "url": "https://example.com",
  "url_analysis_id": "unique-analysis-id-123",
  "status": "pending",
  "message": "Screenshot job created and queued successfully"
}
```

**Status Codes:**
- `200 OK` - Job created successfully
- `400 Bad Request` - Invalid URL or missing parameters
- `500 Internal Server Error` - Database or Redis connection failure

### Example cURL Request

```bash
curl -X POST "http://localhost:8000/screenshot" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://example.com",
    "url_analysis_id": "test-analysis-001"
  }'
```

### Example Python Request

```python
import requests

response = requests.post(
    "http://localhost:8000/screenshot",
    json={
        "url": "https://example.com",
        "url_analysis_id": "test-analysis-001"
    }
)

print(response.json())
# {
#   "job_id": "550e8400-e29b-41d4-a716-446655440000",
#   "url": "https://example.com",
#   "url_analysis_id": "test-analysis-001",
#   "status": "pending",
#   "message": "Screenshot job created and queued successfully"
# }
```

## Database Schema

```sql
CREATE TABLE url_analysis_jobs (
    id UUID PRIMARY KEY,
    url TEXT NOT NULL,
    url_analysis_id TEXT NOT NULL,
    status VARCHAR(50) NOT NULL,
    screenshot_url TEXT,
    error_message TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMP
);

-- Indexes for performance
CREATE INDEX idx_url_analysis_jobs_status ON url_analysis_jobs(status);
CREATE INDEX idx_url_analysis_jobs_url_analysis_id ON url_analysis_jobs(url_analysis_id);
CREATE INDEX idx_url_analysis_jobs_created_at ON url_analysis_jobs(created_at DESC);
```

## Job Status Flow

1. **pending** - Job created and queued in Redis
2. **processing** - Worker has picked up the job (set by worker)
3. **completed** - Screenshot captured successfully (set by worker)
4. **failed** - Screenshot capture failed (set by worker)

## Worker Implementation

You'll need to implement a worker that:

1. Pops jobs from Redis queue using `redis_queue.pop_screenshot_job()`
2. Updates job status to 'processing'
3. Captures screenshot (e.g., using Playwright/Puppeteer)
4. Uploads screenshot and updates `screenshot_url` field
5. Updates job status to 'completed' or 'failed'

Example worker structure:

```python
from redis_queue import pop_screenshot_job
from database import execute_query

while True:
    job = pop_screenshot_job()
    if job:
        job_id = job['job_id']
        url = job['url']
        
        # Update to processing
        execute_query(
            "UPDATE url_analysis_jobs SET status = %s, updated_at = NOW() WHERE id = %s",
            ('processing', job_id)
        )
        
        try:
            # Capture screenshot (your implementation)
            screenshot_url = capture_screenshot(url)
            
            # Update to completed
            execute_query(
                "UPDATE url_analysis_jobs SET status = %s, screenshot_url = %s, completed_at = NOW(), updated_at = NOW() WHERE id = %s",
                ('completed', screenshot_url, job_id)
            )
        except Exception as e:
            # Update to failed
            execute_query(
                "UPDATE url_analysis_jobs SET status = %s, error_message = %s, updated_at = NOW() WHERE id = %s",
                ('failed', str(e), job_id)
            )
```

## Testing

### 1. Check if services are running

```bash
# Check PostgreSQL
psql -U postgres -c "SELECT 1"

# Check Redis
redis-cli ping
```

### 2. Start the API

```bash
cd url_detection
uvicorn api:app --reload --port 8000
```

### 3. Test the endpoint

```bash
curl -X POST "http://localhost:8000/screenshot" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://google.com", "url_analysis_id": "test-001"}'
```

### 4. Verify in database

```sql
SELECT * FROM url_analysis_jobs ORDER BY created_at DESC LIMIT 5;
```

### 5. Verify in Redis

```bash
redis-cli LLEN screenshot_jobs  # Check queue length
redis-cli LRANGE screenshot_jobs 0 -1  # View all jobs
```
