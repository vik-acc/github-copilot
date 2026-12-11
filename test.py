import json
import math
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


PAGE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Basic Calculator</title>
  <style>
    body { font-family: system-ui, sans-serif; margin: 3rem auto; max-width: 24rem; padding: 0 1rem; }
    form { display: grid; gap: 1rem; }
    input, select, button { font: inherit; padding: .6rem; }
    #result { min-height: 1.5em; }
  </style>
</head>
<body>
  <h1>Basic Calculator</h1>
  <form id="calculator">
    <label>First number <input name="left" type="number" step="any" required></label>
    <label>Operation
      <select name="operator">
        <option value="+">Add (+)</option>
        <option value="-">Subtract (-)</option>
        <option value="*">Multiply (×)</option>
        <option value="/">Divide (÷)</option>
        <option value="^">Power (^)</option>
        <option value="√">Nth root (√)</option>
      </select>
    </label>
    <label>Second number <input name="right" type="number" step="any" required></label>
    <button type="submit">Calculate</button>
  </form>
  <p id="result" aria-live="polite"></p>
  <script>
    const form = document.querySelector("#calculator");
    const result = document.querySelector("#result");
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const values = new FormData(form);
      const response = await fetch("/calculate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          left: Number(values.get("left")),
          operator: values.get("operator"),
          right: Number(values.get("right"))
        })
      });
      const data = await response.json();
      result.textContent = response.ok ? `Result: ${data.result}` : data.error;
    });
  </script>
</body>
</html>
"""

def _power(left, right):
    if left == 0 and right < 0:
        return float("nan")

    try:
        result = left ** right
    except OverflowError:
        return float("inf")
    except ZeroDivisionError:
        return float("nan")
    return result if isinstance(result, (int, float)) else float("nan")


def _nth_root(left, right):
    if right == 0:
        return float("nan")
    if left == 0 and right < 0:
        return float("nan")

    if left < 0:
        if not float(right).is_integer():
            return float("nan")
        degree = int(right)
        if degree % 2 == 0:
            return float("nan")
        try:
            return -((-left) ** (1 / degree))
        except OverflowError:
            return float("inf")
        except ZeroDivisionError:
            return float("nan")

    try:
        return left ** (1 / right)
    except OverflowError:
        return float("inf")
    except ZeroDivisionError:
        return float("nan")


def _square_root(left, right=None):
    return math.sqrt(left) if left >= 0 else float("nan")


OPERATIONS = {
    "+": lambda left, right: left + right,
    "-": lambda left, right: left - right,
    "*": lambda left, right: left * right,
    "/": lambda left, right: left / right,
    "^": _power,
    "**": _power,
    "p": _power,
    "pow": _power,
    "power": _power,
    "√": _nth_root,
    "r": _nth_root,
    "root": _nth_root,
    "sqrt": _square_root,
}


def _is_finite_number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


class CalculatorHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/":
            self.send_error(404, "Not found")
            return

        body = PAGE.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path != "/calculate":
            self.send_error(404, "Not found")
            return

        try:
            length = int(self.headers.get("Content-Length", ""))
            if length < 0:
                raise ValueError
            request = json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            self._send_json({"error": "Request must contain valid JSON."}, 400)
            return

        if not isinstance(request, dict):
            self._send_json({"error": "Request must be a JSON object."}, 400)
            return

        left = request.get("left")
        right = request.get("right")
        operator = request.get("operator")
        if not _is_finite_number(left) or not _is_finite_number(right):
            self._send_json({"error": "Both numbers must be finite numeric values."}, 400)
            return

        if not isinstance(operator, str) or operator not in OPERATIONS:
            self._send_json({"error": "Operation must be +, -, *, /, ^, or √."}, 400)
            return

        if operator == "/" and right == 0:
            self._send_json({"error": "Cannot divide by zero."}, 400)
            return

        if operator in ("^", "**", "p", "pow", "power") and left == 0 and right < 0:
            self._send_json({"error": "Cannot raise zero to a negative exponent."}, 400)
            return

        if operator in ("^", "**", "p", "pow", "power") and left < 0 and not float(right).is_integer():
            self._send_json({"error": "Cannot raise a negative number to a fractional exponent."}, 400)
            return

        if operator in ("√", "r", "root") and right == 0:
            self._send_json({"error": "Cannot take the zeroth root."}, 400)
            return

        if operator in ("√", "r", "root") and left == 0 and right < 0:
            self._send_json({"error": "Cannot take a negative-degree root of zero."}, 400)
            return

        if operator in ("√", "r", "root") and left < 0:
            degree_is_integer = float(right).is_integer()
            if not degree_is_integer:
                self._send_json({"error": "Cannot take a fractional root of a negative number."}, 400)
                return
            if int(right) % 2 == 0:
                self._send_json({"error": "Cannot take an even root of a negative number."}, 400)
                return

        if operator == "sqrt" and left < 0:
            self._send_json({"error": "Cannot take the square root of a negative number."}, 400)
            return

        result = OPERATIONS[operator](left, right)
        if not _is_finite_number(result):
            self._send_json({"error": "The result is too large to represent."}, 400)
            return
        self._send_json({"result": result})

    def _send_json(self, response, status=200):
        body = json.dumps(response).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        print(f"{self.address_string()} - {format % args}")


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 8000), CalculatorHandler)
    print("Calculator running at http://127.0.0.1:8000")
    print("Press Ctrl+C to stop")
    server.serve_forever()
