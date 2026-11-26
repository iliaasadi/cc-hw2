"""Redis queue and metrics for the optional Compose setup."""

import os

from prometheus_client import Counter, Gauge, Histogram, generate_latest
from redis import Redis
from redis.backoff import NoBackoff
from redis.retry import Retry
from redis.exceptions import RedisError

from app.queue import clean_name
from app.server import serve

REQUESTS = Counter("queue_http_requests", "HTTP responses", ["route", "method", "status"])
ERRORS = Counter("queue_http_errors", "HTTP errors", ["kind"])
LATENCY = Histogram("queue_http_duration_seconds", "HTTP response time")
DB_TIME = Histogram("queue_db_duration_seconds", "Redis operation time", ["operation"])
LENGTH = Gauge("queue_length", "Current length of the shared Redis list")


class RedisQueue:
    def __init__(self, url):
        self.client = Redis.from_url(
            url, decode_responses=True, socket_timeout=1, socket_connect_timeout=1,
            retry=Retry(NoBackoff(), 0),
        )
        self.key = "lab-queue"

    def call(self, operation, *args):
        with DB_TIME.labels(operation).time():
            try:
                return getattr(self.client, operation)(self.key, *args)
            except RedisError as error:
                raise ConnectionError("Redis operation failed") from error

    def join(self, name):
        return self.call("rpush", clean_name(name))

    def take(self):
        name = self.call("lpop")
        if name is None:
            raise LookupError("empty")
        return name


class QueueMetrics:
    def __init__(self, queue):
        self.queue = queue

    def observe(self, path, method, status, elapsed):
        route = path if path in {"/health", "/join", "/next"} else "unknown"
        REQUESTS.labels(route, method, str(status)).inc()
        LATENCY.observe(elapsed)
        if status >= 400:
            kind = {400: "invalid_input", 503: "database_unavailable"}.get(status, "not_found")
            ERRORS.labels(kind).inc()

    def render(self):
        try:
            LENGTH.set(self.queue.call("llen"))
        except ConnectionError:
            LENGTH.set(float("nan"))
        return generate_latest().decode("utf-8")


if __name__ == "__main__":
    queue = RedisQueue(os.environ["REDIS_URL"])
    serve("0.0.0.0", int(os.environ.get("PORT", "8000")), "/data",
          backend=queue, metrics=QueueMetrics(queue))
