"""
Redis queue utilities for screenshot jobs.
"""

import redis
import json
import os
from typing import Dict, Any

# Redis configuration
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_DB = int(os.getenv("REDIS_DB", "0"))
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", None)

# Queue name
SCREENSHOT_QUEUE = "screenshot_jobs"


def get_redis_connection():
    """
    Get a Redis connection.

    Returns:
        Redis connection object
    """
    return redis.Redis(
        host=REDIS_HOST,
        port=REDIS_PORT,
        db=REDIS_DB,
        password=REDIS_PASSWORD,
        decode_responses=True
    )


def push_screenshot_job(job_data: Dict[str, Any]) -> bool:
    """
    Push a screenshot job to the Redis queue.

    Args:
        job_data: Dictionary containing job information
                  (job_id, url, url_analysis_id)

    Returns:
        True if successful, False otherwise
    """
    try:
        redis_client = get_redis_connection()
        job_json = json.dumps(job_data)
        redis_client.rpush(SCREENSHOT_QUEUE, job_json)
        return True
    except Exception as e:
        print(f"Error pushing job to Redis: {e}")
        return False


def pop_screenshot_job() -> Dict[str, Any] | None:
    """
    Pop a screenshot job from the Redis queue (FIFO).

    Returns:
        Job data dictionary or None if queue is empty
    """
    try:
        redis_client = get_redis_connection()
        job_json = redis_client.lpop(SCREENSHOT_QUEUE)
        if job_json:
            return json.loads(job_json)
        return None
    except Exception as e:
        print(f"Error popping job from Redis: {e}")
        return None


def get_queue_length() -> int:
    """
    Get the current length of the screenshot queue.

    Returns:
        Number of jobs in the queue
    """
    try:
        redis_client = get_redis_connection()
        return redis_client.llen(SCREENSHOT_QUEUE)
    except Exception as e:
        print(f"Error getting queue length: {e}")
        return 0
