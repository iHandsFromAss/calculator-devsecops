import json
import operator
import os
from decimal import Decimal, localcontext
from http import HTTPStatus

from waitress import serve

VERSION = os.getenv("APP_VERSION", "dev")
OPERATIONS = {
    "add": operator.add,
    "subtract": operator.sub,
    "multiply": operator.mul,
    "divide": operator.truediv,
}
MAX_BODY = 4096


def calculate(data):
    if not isinstance(data, dict) or set(data) != {"operation", "a", "b"}:
        raise ValueError
    op, a, b = data["operation"], data["a"], data["b"]
    if not isinstance(op, str) or op not in OPERATIONS:
        raise ValueError
    for number in (a, b):
        if not isinstance(number, Decimal) or not number.is_finite():
            raise ValueError
        if len(number.as_tuple().digits) > 28 or not -100 <= number.adjusted() <= 100:
            raise ValueError
    if op == "divide" and not b:
        raise ZeroDivisionError
    with localcontext() as context:
        # Addition may span 200 orders of magnitude plus 28 input digits.
        context.prec = 28 if op == "divide" else 230
        return str(OPERATIONS[op](a, b))


def unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError
    return fields


def app(env, start_response):
    def reply(code, body, extra=()):
        payload = json.dumps(body).encode()
        headers = [("Content-Type", "application/json"),
                   ("Content-Length", str(len(payload))), *extra]
        start_response(f"{code} {HTTPStatus(code).phrase}", headers)
        return [payload]

    path = env["PATH_INFO"]
    if path not in ("/health", "/calculate"):
        return reply(404, {"error": "not_found"})
    method = "GET" if path == "/health" else "POST"
    if env["REQUEST_METHOD"] != method:
        return reply(405, {"error": "method_not_allowed"}, [("Allow", method)])
    if path == "/health":
        return reply(200, {"status": "ok", "version": VERSION})
    if env.get("CONTENT_TYPE", "").split(";")[0].strip().lower() != "application/json":
        return reply(415, {"error": "expected_json"})
    try:
        size = int(env.get("CONTENT_LENGTH") or "0")
        if not 0 <= size <= MAX_BODY:
            return reply(413, {"error": "too_large"})
        data = json.loads(env["wsgi.input"].read(size).decode("utf-8"),
                          parse_float=Decimal, parse_int=Decimal,
                          object_pairs_hook=unique_fields)
        return reply(200, {"result": calculate(data)})
    except ZeroDivisionError:
        return reply(422, {"error": "division_by_zero"})
    except (ValueError, ArithmeticError, RecursionError):
        return reply(400, {"error": "invalid_input"})


if __name__ == "__main__":
    serve(app, host=os.getenv("BIND_HOST", "127.0.0.1"), port=8080,
          threads=4, max_request_body_size=MAX_BODY + 1, channel_timeout=30)
