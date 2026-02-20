import time
import uuid
from collections import defaultdict
from threading import Lock

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from app.core.logging import get_logger, request_id_ctx

logger = get_logger(__name__)

# Simple in-memory metrics (thread-safe)
_metrics_lock = Lock()
metrics_data: dict = {
    "total_requests": 0,
    "total_errors": 0,
    "status_codes": defaultdict(int),
    "latency_buckets": {
        "lt_50ms": 0,
        "lt_200ms": 0,
        "lt_1s": 0,
        "gt_1s": 0,
    },
}


def get_metrics() -> dict:
    with _metrics_lock:
        return {
            "total_requests": metrics_data["total_requests"],
            "total_errors": metrics_data["total_errors"],
            "status_codes": dict(metrics_data["status_codes"]),
            "latency_buckets": dict(metrics_data["latency_buckets"]),
        }


class RequestIDMiddleware(BaseHTTPMiddleware):
    """Attach a unique request ID to each request and include it in the response."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        request_id_ctx.set(request_id)
        request.state.request_id = request_id

        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response


class MetricsMiddleware(BaseHTTPMiddleware):
    """Collect basic request metrics: counts, status codes, latency buckets."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        start = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - start) * 1000

        with _metrics_lock:
            metrics_data["total_requests"] += 1
            status_group = f"{response.status_code // 100}xx"
            metrics_data["status_codes"][status_group] += 1
            if response.status_code >= 400:
                metrics_data["total_errors"] += 1
            if elapsed_ms < 50:
                metrics_data["latency_buckets"]["lt_50ms"] += 1
            elif elapsed_ms < 200:
                metrics_data["latency_buckets"]["lt_200ms"] += 1
            elif elapsed_ms < 1000:
                metrics_data["latency_buckets"]["lt_1s"] += 1
            else:
                metrics_data["latency_buckets"]["gt_1s"] += 1

        return response
