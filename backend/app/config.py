from pydantic import BaseModel


class Settings(BaseModel):
    redis_url: str = "redis://localhost:6379/0"
    db_path: str = "tickets.db"
    lock_ttl_seconds: int = 900  # 15 minutes
    order_expire_seconds: int = 900
    expire_check_interval: int = 10
    queue_batch_size: int = 20
    queue_admit_interval: int = 5
    rate_limit_requests_per_minute: int = 60
    token_bucket_capacity: int = 10
    token_refill_rate: float = 2.0
    # Anti-bot settings
    bot_history_window_seconds: int = 600  # 10 min tracking window
    bot_history_max_entries: int = 50      # track last 50 requests
    bot_min_sample_for_timing: int = 10    # need 10+ samples for timing analysis
    bot_timing_variance_threshold: float = 0.01  # stddev < 100ms → suspicious
    bot_ip_user_threshold: int = 3         # >3 users from same IP → suspicious
    bot_ip_count_threshold: int = 20       # >20 requests/min from IP → suspicious
    bot_ip_window_seconds: int = 600       # IP tracking window


settings = Settings()
