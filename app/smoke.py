"""Exercise the deployed Day 16 HTTP API using only the Python standard library."""
import json
import os
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


# Windows terminals/pipes can default to cp1258, which cannot encode all Vietnamese.
sys.stdout.reconfigure(encoding="utf-8")

base_url = os.environ["DAY16_SERVICE_URL"].rstrip("/")
token = os.environ.get("DAY16_ID_TOKEN", "")


def request(path, payload=None):
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = None
    if payload is not None:
        data = json.dumps(payload).encode()
        headers["Content-Type"] = "application/json"
    with urlopen(Request(base_url + path, data=data, headers=headers), timeout=45) as response:
        return json.load(response)


health_path = os.environ.get("DAY16_HEALTH_PATH", "/healthz")
try:
    health = request(health_path)
    if health.get("status") != "ok":
        sys.exit(f"Unexpected {health_path} response.")
    version = request("/version")
    result = request("/chat", {"message": "Theo ghi chú Day 16, triển khai chatbot trên cloud gồm những bước nào?"})
except (HTTPError, URLError, TimeoutError) as error:
    sys.exit(f"API verification failed ({getattr(error, 'code', type(error).__name__)}).")

release_fields = ("version", "provider", "model")
if not result.get("reply") or not result.get("request_id"):
    sys.exit("Missing chatbot reply or request ID.")
if any(result.get(field) != version.get(field) for field in release_fields):
    sys.exit("/chat and /version report different runtime settings.")

print("DAY16_SMOKE " + json.dumps({
    "status": health["status"],
    "version": result["version"],
    "model": result["model"],
    "provider": result.get("provider", "openrouter"),
    "request_id": result["request_id"],
    "reply": result["reply"],
}, ensure_ascii=False))
