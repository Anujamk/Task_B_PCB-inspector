"""Launcher: ``python -m app``.

Picks a free port on 127.0.0.1, starts uvicorn, and opens the browser once the
server answers. Done in Python rather than in run.bat because port probing and
"wait until ready" are fragile in batch.
"""

import socket
import threading
import time
import urllib.request
import webbrowser

import uvicorn

HOST = "127.0.0.1"  # local only: never expose the app on the network
PREFERRED_PORT = 8000
READY_TIMEOUT_S = 15.0


def find_free_port(preferred: int = PREFERRED_PORT) -> int:
    """Return ``preferred`` if it is free on HOST, else any free port from the OS."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        try:
            sock.bind((HOST, preferred))
            return preferred
        except OSError:
            pass
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind((HOST, 0))
        return sock.getsockname()[1]


def open_browser_when_ready(url: str) -> None:
    """Poll the health endpoint, then open the browser (avoids a 'connection refused' page)."""
    deadline = time.monotonic() + READY_TIMEOUT_S
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(f"{url}api/health", timeout=1):
                webbrowser.open(url)
                return
        except OSError:
            time.sleep(0.2)
    print(f"Server did not respond in {READY_TIMEOUT_S:.0f}s; open {url} manually.")


def main() -> None:
    port = find_free_port()
    url = f"http://{HOST}:{port}/"
    print(f"PCB Inspector running at {url}  (Ctrl+C to stop)")
    threading.Thread(target=open_browser_when_ready, args=(url,), daemon=True).start()
    uvicorn.run("app.main:app", host=HOST, port=port, log_level="warning")


if __name__ == "__main__":
    main()
