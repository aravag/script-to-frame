"""Start Explainer Studio: `python -m studio` (run.bat / run.sh do this for you)."""

from __future__ import annotations

import socket
import sys
import threading
import webbrowser

import uvicorn

from studio.app import create_app
from studio.config import load_settings


def port_in_use(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        return sock.connect_ex((host, port)) == 0


def main() -> None:
    settings = load_settings()
    url = f"http://{settings.host}:{settings.port}/"

    # If the port is taken, the studio is probably already running: just open it.
    if port_in_use(settings.host, settings.port):
        print(f"Port {settings.port} is already in use. If Explainer Studio is running, it's at {url}")
        print("Otherwise change `port` in studio/config.toml.")
        if settings.open_browser:
            webbrowser.open(url)
        sys.exit(1)

    print(f"Explainer Studio  ->  {url}")
    print(f"Videos folder     ->  {settings.videos_root}")
    # Open the browser a moment after the server starts listening.
    if settings.open_browser:
        threading.Timer(1.2, webbrowser.open, args=(url,)).start()
    uvicorn.run(create_app(settings), host=settings.host, port=settings.port, log_level="warning")


if __name__ == "__main__":
    main()
