import json
import threading
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from test import CalculatorHandler, PAGE, OPERATIONS, _is_finite_number


@pytest.fixture
def server_url():
    server = ThreadingHTTPServer(("127.0.0.1", 0), CalculatorHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def post_json(url, payload):
    body = json.dumps(payload).encode("utf-8")
    request = Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urlopen(request, timeout=5) as response:
            return response.status, json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        with error:
            return error.code, json.loads(error.read().decode("utf-8"))


@pytest.mark.parametrize(
    ("operator", "left", "right", "expected"),
    [
        ("+", 2, 3, 5),
        ("-", 9, 4, 5),
        ("*", 6, 7, 42),
        ("/", 20, 5, 4),
        ("^", 2, 8, 256),
        ("√", 16, 2, 4),
        ("√", -8, 3, -2),
    ],
)
def test_operations(operator, left, right, expected):
    assert OPERATIONS[operator](left, right) == expected


@pytest.mark.parametrize(
    "value",
    [True, False, None, "1", [], {}, float("-inf"), float("nan")],
)
def test_is_finite_number_rejects_invalid_values(value):
    assert _is_finite_number(value) is False


@pytest.mark.parametrize("value", [0, 1, -1.25, 1.0])
def test_is_finite_number_accepts_finite_numbers(value):
    assert _is_finite_number(value) is True


def test_get_root_returns_calculator_page(server_url):
    with urlopen(f"{server_url}/", timeout=5) as response:
        body = response.read().decode("utf-8")
        assert response.status == 200
        assert response.headers["Content-Type"].startswith("text/html")

    assert body == PAGE


def test_get_unknown_route_returns_404(server_url):
    with pytest.raises(HTTPError) as error:
        urlopen(f"{server_url}/missing", timeout=5)

    assert error.value.code == 404


@pytest.mark.parametrize(
    ("payload", "expected"),
    [
        ({"left": 2, "operator": "+", "right": 3}, {"result": 5}),
        ({"left": 9, "operator": "-", "right": 4}, {"result": 5}),
        ({"left": 6, "operator": "*", "right": 7}, {"result": 42}),
        ({"left": 20, "operator": "/", "right": 5}, {"result": 4}),
        ({"left": 2, "operator": "^", "right": 8}, {"result": 256}),
        ({"left": 16, "operator": "√", "right": 2}, {"result": 4}),
    ],
)
def test_calculate_supported_operations(server_url, payload, expected):
    status, response = post_json(f"{server_url}/calculate", payload)
    assert status == 200
    assert response == expected


@pytest.mark.parametrize(
    ("payload", "error"),
    [
        (
            {"left": True, "operator": "+", "right": 1},
            "Both numbers must be finite numeric values.",
        ),
        (
            {"left": "2", "operator": "-", "right": 1},
            "Both numbers must be finite numeric values.",
        ),
        (
            {"left": 1, "operator": "%", "right": 1},
            "Operation must be +, -, *, /, ^, or √.",
        ),
        (
            {"left": 1, "operator": "/", "right": 0},
            "Cannot divide by zero.",
        ),
        (
            {"left": 0, "operator": "^", "right": -1},
            "Cannot raise zero to a negative exponent.",
        ),
        (
            {"left": 0, "operator": "√", "right": -2},
            "Cannot take a negative-degree root of zero.",
        ),
        (
            {"left": -8, "operator": "√", "right": 2},
            "Cannot take an even root of a negative number.",
        ),
        (
            {"left": -8, "operator": "√", "right": 1.5},
            "Cannot take a fractional root of a negative number.",
        ),
        (
            {"left": 1e308, "operator": "*", "right": 1e308},
            "The result is too large to represent.",
        ),
    ],
)
def test_calculate_rejects_invalid_requests(server_url, payload, error):
    status, response = post_json(f"{server_url}/calculate", payload)
    assert status == 400
    assert response == {"error": error}


def test_calculate_requires_json_object(server_url):
    status, response = post_json(f"{server_url}/calculate", [1, 2, 3])
    assert status == 400
    assert response == {"error": "Request must be a JSON object."}


def test_calculate_rejects_malformed_json(server_url):
    request = Request(
        f"{server_url}/calculate",
        data=b"{not json",
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    with pytest.raises(HTTPError) as error:
        urlopen(request, timeout=5)

    with error.value:
        status = error.value.code
        response = json.loads(error.value.read().decode("utf-8"))

    assert status == 400
    assert response == {"error": "Request must contain valid JSON."}


def test_post_unknown_route_returns_404(server_url):
    request = Request(
        f"{server_url}/missing",
        data=b"{}",
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    with pytest.raises(HTTPError) as error:
        urlopen(request, timeout=5)

    assert error.value.code == 404
