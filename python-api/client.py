import time
import httpx

NODE_SERVICE_URL = "http://localhost:3000"
REQUEST_TIMEOUT = 12.0

# Circuit breaker state
FAILURE_THRESHOLD = 5
RECOVERY_TIMEOUT = 30


class CircuitBreaker:
    def __init__(self, threshold=FAILURE_THRESHOLD, recovery_timeout=RECOVERY_TIMEOUT):
        self.threshold = threshold
        self.recovery_timeout = recovery_timeout
        self.failure_count = 0
        self.last_failure_time = 0
        self.state = "closed"  # closed, open

    def record_success(self):
        self.failure_count = 0
        self.state = "closed"

    def record_failure(self):
        self.failure_count += 1
        self.last_failure_time = time.time()
        if self.failure_count >= self.threshold:
            self.state = "open"

    def is_open(self):
        if self.state == "open":
            if time.time() - self.last_failure_time > self.recovery_timeout:
                self.state = "closed"
                self.failure_count = 0
                return False
            return True
        return False


circuit_breaker = CircuitBreaker()


async def call_node_service(endpoint, body, request_id=""):
    if circuit_breaker.is_open():
        return {
            "success": False,
            "error": "circuit_open",
            "message": "下游服务暂时不可用，熔断器已开启",
        }

    headers = {}
    if request_id:
        headers["X-Request-ID"] = request_id

    try:
        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
            resp = await client.post(
                f"{NODE_SERVICE_URL}{endpoint}",
                json=body,
                headers=headers,
            )

        if resp.status_code == 429:
            return {
                "success": False,
                "error": "service_busy",
                "message": "当前请求过多，请稍后重试",
            }

        result = resp.json()
        if result.get("success"):
            circuit_breaker.record_success()
        else:
            circuit_breaker.record_failure()
        return result

    except httpx.ConnectError:
        circuit_breaker.record_failure()
        return {
            "success": False,
            "error": "service_unavailable",
            "message": "Node.js 服务不可达",
        }
    except httpx.TimeoutException:
        circuit_breaker.record_failure()
        return {
            "success": False,
            "error": "timeout",
            "message": "查询超时，请缩小搜索范围后重试",
        }


async def check_node_health():
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            resp = await client.get(f"{NODE_SERVICE_URL}/health")
            return resp.json()
    except Exception:
        return {"status": "down"}
