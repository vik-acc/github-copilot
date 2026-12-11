# Basic Calculator

A small browser-based calculator for addition, subtraction, multiplication, division,
power, and nth-root operations.

## Requirements

- Python 3.7 or newer. The server uses `http.server.ThreadingHTTPServer`, available starting in Python 3.7.
- No third-party packages are needed; the application uses only Python's standard library.

Check your installed version with:

```powershell
python --version
```

## Run

```powershell
python test.py
```

Open `http://127.0.0.1:8000` in your browser and enter two numbers to calculate.
Power uses the first number as the base and the second as the exponent. Nth root uses
the first number as the radicand and the second as the root degree.

## Test

Install pytest and run the test suite:

```powershell
python -m pip install -r requirements.txt
python -m pytest -q
```
