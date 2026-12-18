import io
import json
import unittest

from app import app, VERSION


def request(body="", path="/calculate", method="POST", media="application/json"):
    raw = body.encode()
    env = {"PATH_INFO": path, "REQUEST_METHOD": method, "CONTENT_TYPE": media,
           "CONTENT_LENGTH": str(len(raw)), "wsgi.input": io.BytesIO(raw)}
    status = []
    response = app(env, lambda code, headers: status.append(int(code[:3])))
    return status[0], json.loads(response[0])


class CalculatorTest(unittest.TestCase):
    def test_operations(self):
        for op, a, b, expected in [
            ("add", 1e30, 1, "1" + "0" * 29 + "1"), ("add", 0.1, 0.2, "0.3"), ("subtract", 2, 5, "-3"),
            ("multiply", -3, -4, "12"), ("divide", 3, 2, "1.5")
        ]:
            with self.subTest(op=op):
                body = json.dumps(dict(operation=op, a=a, b=b))
                self.assertEqual(request(body), (200, {"result": expected}))

    def test_zero(self):
        self.assertEqual(request('{"operation":"divide","a":1,"b":0}'),
                         (422, {"error": "division_by_zero"}))

    def test_invalid(self):
        for body in ["{", "[]", "{}", "[" * 1500 + "]" * 1500,
                     '{"operation":"pow","a":2,"b":3}',
                     '{"operation":"add","a":1,"a":2,"b":3}'] + [
                         '{"operation":"add","a":1,"b":' + value + "}"
                         for value in ["true", "null", '"1"', "NaN", "12345678901234567890123456789", "1e101", "1e-101"]
                     ]:
            with self.subTest(body=body):
                self.assertEqual(request(body)[0], 400)

    def test_http(self):
        self.assertEqual(request(path="/health", method="GET"),
                         (200, {"status": "ok", "version": VERSION}))
        self.assertEqual(request(method="GET")[0], 405)
        self.assertEqual(request(path="/other")[0], 404)
        self.assertEqual(request(media="text/plain")[0], 415)
        self.assertEqual(request(" " * 4097)[0], 413)
