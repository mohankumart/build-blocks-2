# Screenshot Endpoint Implementation Summary

## What Was Added

### 1. New Dependencies (`requirements.txt`)
- `redis` - Redis client for job queue
- `psycopg2-binary` - PostgreSQL database adapter
- `asyncpg` - Async PostgreSQL support

### 2. New Files Created

#### `database.py`
- Database connection utilities
- Context manager for safe connection handling
- `initialize_database()` - Creates table schema on startup
- `execute_query()` - Helper for executing SQL queries
- Automatic table creation with indexes

#### `redis_queue.py`
- Redis queue management utilities
- `push_screenshot_job()` - Add jobs to queue
- `pop_screenshot_job()` - Retrieve jobs from queue (FIFO)
- `get_queue_length()` - Check queue size
- Configurable via environment variables

#### `SCREENSHOT_README.md`
- Complete documentation for the screenshot feature
- Setup instructions for PostgreSQL and Redis
- API usage examples
- Database schema details
- Worker implementation guide

#### `test_screenshot.py`
- Automated test script for the endpoint
- Tests valid and invalid requests
- Health check verification
- Helpful debugging output

### 3. Modified Files

#### `api.py`
**Imports Added:**
- `uuid` - For generating unique job IDs
- `datetime`, `timezone` - For timestamps
- Database and Redis utilities
- New Pydantic models

**Startup Event Modified:**
- Now initializes database schema on startup
- Graceful failure if database is unavailable

**New Endpoint Added:**
- `POST /screenshot` - Creates screenshot jobs
- Validates URL
- Generates UUID for job tracking
- Creates PostgreSQL record
- Pushes to Redis queue
- Returns job details

**Root Endpoint Updated:**
- Added `/screenshot` to endpoint list

#### `pydantic_models.py`
**New Models Added:**
- `ScreenshotRequest` - Request validation for screenshot endpoint
  - `url`: URL to capture
  - `url_analysis_id`: Tracking ID
- `ScreenshotResponse` - Response model
  - `job_id`: Generated UUID
  - `url`: Submitted URL
  - `url_analysis_id`: Tracking ID
  - `status`: Job status
  - `message`: Success message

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
```

**Indexes:**
- `idx_url_analysis_jobs_status` - Query by status
- `idx_url_analysis_jobs_url_analysis_id` - Query by analysis ID
- `idx_url_analysis_jobs_created_at` - Query by creation time

## Job Flow

1. **Client** sends POST request to `/screenshot`
2. **API** validates URL and creates job
3. **Database** stores job with status='pending'
4. **Redis** receives job in queue
5. **Worker** (to be implemented) processes jobs:
   - Pop job from Redis
   - Update status to 'processing'
   - Capture screenshot
   - Upload to storage
   - Update status to 'completed' with screenshot_url
   - Or set status to 'failed' with error_message

## Configuration

### PostgreSQL (Environment Variables)
```bash
DB_HOST=localhost        # default
DB_PORT=5432            # default
DB_NAME=buildblocks     # default
DB_USER=postgres        # default
DB_PASSWORD=postgres    # default
```

### Redis (Environment Variables)
```bash
REDIS_HOST=localhost    # default
REDIS_PORT=6379        # default
REDIS_DB=0             # default
REDIS_PASSWORD=        # optional
```

## Testing

### Prerequisites
```bash
# Install dependencies
pip install -r requirements.txt

# Start PostgreSQL (if not running)
# Create database: CREATE DATABASE buildblocks;

# Start Redis
brew services start redis  # macOS
# or
sudo systemctl start redis  # Linux
```

### Run Tests
```bash
# Start API
cd url_detection
uvicorn api:app --reload --port 8000

# In another terminal, run test
python test_screenshot.py
```

### Manual Testing
```bash
# Test endpoint
curl -X POST "http://localhost:8000/screenshot" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://example.com",
    "url_analysis_id": "test-001"
  }'

# Check database
psql -U postgres -d buildblocks -c "SELECT * FROM url_analysis_jobs ORDER BY created_at DESC LIMIT 5;"

# Check Redis queue
redis-cli LLEN screenshot_jobs
redis-cli LRANGE screenshot_jobs 0 -1
```

## Next Steps (Worker Implementation)

To complete the system, implement a worker that:

1. Continuously polls Redis queue
2. Captures screenshots using Playwright/Puppeteer/Selenium
3. Uploads screenshots to storage (S3, local, etc.)
4. Updates database with results

See `SCREENSHOT_README.md` for worker implementation guide.

## Error Handling

The endpoint handles:
- ✅ Empty URLs (400 Bad Request)
- ✅ Invalid URLs (400 Bad Request)
- ✅ Missing url_analysis_id (400 Bad Request)
- ✅ Database connection failures (500 Internal Server Error)
- ✅ Redis connection failures (500 Internal Server Error)
- ✅ Graceful startup if database unavailable
