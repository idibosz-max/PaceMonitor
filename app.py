"""Local teaching server. Only expose the host port on loopback."""
import json
import math
import os
import threading
import time
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

owner = os.getenv("DEMO_NAME", "Local demo")
counts = Counter()
lock = threading.Lock()


def pace(query):
    """Return the average running pace rounded to the nearest second."""
    params = parse_qs(query, keep_blank_values=True)
    try:
        km, minutes = [float(params[k][0]) for k in ("km", "minutes")]
        if any(len(params[k]) != 1 for k in ("km", "minutes")):
            raise ValueError
        if not (0.01 <= km <= 1000 and 0 < minutes <= 100000):
            raise ValueError
    except (KeyError, ValueError):
        return 400, {"error": "Supply km (0.01–1000) and minutes (>0 to 100000) once each"}
    m, s = divmod(math.floor(minutes * 60 / km + 0.5), 60)
    return 200, {"pace_per_km": f"{m}:{s:02d}"}


def metrics():
    lines = ["# HELP pace_requests_total HTTP requests excluding scrapes.",
             "# TYPE pace_requests_total counter"]
    with lock:
        for (route, status), n in sorted(counts.items()):
            lines.append(f'pace_requests_total{{route="{route}",status="{status}"}} {n}')
    return "\n".join(lines) + "\n"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # Emit one structured event instead of the default access log.

    def do_GET(self):
        start = time.perf_counter()
        route = "unknown"
        try:
            url = urlsplit(self.path)
            if url.path == "/metrics":
                return self.reply(200, metrics(), "text/plain; version=0.0.4")
            if url.path == "/health":
                route = "/health"
                status, data = 200, {"status": "ok", "name": owner}
            elif url.path == "/pace":
                route = "/pace"
                status, data = pace(url.query)
            else:
                status, data = 404, {"error": "Try /pace?km=5&minutes=25"}
        except Exception as exc:
            status, data = 500, {"error": "Internal error"}
            print(json.dumps(dict(level="ERROR", exception=type(exc).__name__)), flush=True)
        with lock:
            counts[route, status] += 1
        level = "ERROR" if status >= 500 else "WARNING" if status >= 400 else "INFO"
        print(json.dumps(dict(level=level, name=owner, route=route, status=status,
                              processing_ms=round(1000*(time.perf_counter()-start), 3))), flush=True)
        self.reply(status, json.dumps(data), "application/json")

    def reply(self, status, text, mime):
        body = text.encode()
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
