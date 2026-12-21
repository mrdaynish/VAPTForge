"""Windows entry point. Keep local records outside the installed application."""

import os
import socket
import sys
from pathlib import Path

import uvicorn
from .studio import application


def database():
    return Path(os.environ["LOCALAPPDATA"]) / "VAPTForge" / "private" / "forge.vf4"


def main():
    path = database()
    with socket.socket() as listener:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        elif os.name != "nt":
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            listener.bind(("127.0.0.1", 8765))
        except OSError:
            print("Port 8765 is busy. Close the other server, then reopen VAPTForge.")
            return 1
        url = "http://127.0.0.1:8765"
        print(
            f"VAPTForge 5.0   |   {url}\nData: {path}\nKeep this window open. Press Ctrl+C to stop.",
            flush=True,
        )
        app = application(path, None if "--no-browser" in sys.argv else url)
        config = uvicorn.Config(
            app, host="127.0.0.1", port=8765, access_log=False, log_level="warning"
        )
        server = uvicorn.Server(config)
        try:
            server.run(sockets=[listener])
        except KeyboardInterrupt:
            return 0
        return 0 if server.started else 1


if __name__ == "__main__":
    sys.exit(main())
