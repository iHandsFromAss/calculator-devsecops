import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection


def check(index):
    client = HTTPConnection("127.0.0.1", 8080, timeout=5)
    try:
        if index is None:
            client.request("GET", "/health")
            expected = {"status": "ok", "version": sys.argv[1]}
        else:
            body = json.dumps(dict(operation="multiply", a=index, b=2))
            client.request("POST", "/calculate", body, {"Content-Type": "application/json"})
            expected = {"result": str(index * 2)}
        response = client.getresponse()
        if response.status != 200 or json.load(response) != expected:
            raise RuntimeError(f"Unexpected response for {index}")
    finally:
        client.close()


check(None)
start = time.perf_counter()
with ThreadPoolExecutor(8) as pool:
    list(pool.map(check, range(500)))
elapsed = time.perf_counter() - start
print(f"Version {sys.argv[1]}, 500 OK, {elapsed:.3f} s, {500 / elapsed:.1f} req/s")
