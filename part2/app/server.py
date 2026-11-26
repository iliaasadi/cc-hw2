"""HTTP API for the lab queue."""

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from time import perf_counter

from app.queue import join, take


def serve(host: str, port: int, data_dir: str, *, backend=None, metrics=None) -> None:
    path = Path(data_dir) / "queue.txt"

    class Handler(BaseHTTPRequestHandler):
        def reply(
            self, status: int, message: str,
            content_type: str = "text/plain; charset=utf-8",
        ) -> None:
            payload = message.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            if metrics is not None and self.path != "/metrics":
                metrics.observe(self.path, self.command, status, perf_counter() - self.started)

        def do_GET(self) -> None:
            self.started = perf_counter()
            if self.path == "/metrics" and metrics is not None:
                self.reply(200, metrics.render(), "text/plain; version=0.0.4; charset=utf-8")
                return
            if self.path == "/health":
                self.reply(200, "ok")
            else:
                self.reply(404, "not found")

        def do_POST(self) -> None:
            self.started = perf_counter()
            if self.path == "/join":
                try:
                    size = int(self.headers.get("Content-Length", "0"))
                    if size <= 0:
                        raise ValueError("missing body")
                    data = json.loads(self.rfile.read(size))
                    if not isinstance(data, dict):
                        raise TypeError("invalid body")
                    name = data.get("name")
                    number = join(path, name) if backend is None else backend.join(name)
                except (TypeError, ValueError):
                    self.reply(400, "invalid name")
                except ConnectionError:
                    self.reply(503, "database unavailable")
                else:
                    self.reply(200, str(number))
            elif self.path == "/next":
                try:
                    name = take(path) if backend is None else backend.take()
                except LookupError:
                    self.reply(404, "empty")
                except ConnectionError:
                    self.reply(503, "database unavailable")
                else:
                    self.reply(200, name)
            else:
                self.reply(404, "not found")

    class Server(ThreadingHTTPServer):
        request_queue_size = 256

    with Server((host, port), Handler) as server:
        server.serve_forever()


def main() -> None:
    port = int(os.environ.get("PORT", "8000"))
    data_dir = os.environ.get("DATA_DIR", "/data")
    serve("0.0.0.0", port, data_dir)


if __name__ == "__main__":
    main()
