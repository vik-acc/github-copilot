import json
import random
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

QUOTES = [
    "The only way to do great work is to love what you do.",
    "Believe you can and you're halfway there.",
    "Success is not final; failure is not fatal.",
    "The future depends on what you do today.",
    "You miss 100% of the shots you don't take.",
    "It always seems impossible until it's done.",
]


class QuoteHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path not in ("/", "/quote"):
            self.send_error(404, "Not found")
            return

        response = {
            "quote": random.choice(QUOTES),
        }
        body = json.dumps(response).encode("utf-8")

        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        print(f"{self.address_string()} - {format % args}")


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 8000), QuoteHandler)
    print("Quote server running at http://127.0.0.1:8000")
    print("Press Ctrl+C to stop")
    server.serve_forever()
