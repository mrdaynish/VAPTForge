"""Desktop entry point shared by all Linux packages."""
import argparse
import os
import socket
import sys
from pathlib import Path

import uvicorn
from .studio import application


def data_path():
    xdg = Path(os.environ.get("XDG_DATA_HOME", ""))
    parent = xdg if xdg.is_absolute() else Path.home() / ".local" / "share"
    return parent / "vaptforge" / "private" / "forge.vf4"


def main():
    parser = argparse.ArgumentParser(prog="vaptforge", description="VAPTForge local assessment dashboard")
    parser.add_argument("--version", action="version", version="VAPTForge 4.0.0 (Linux x86_64)")
    parser.add_argument("--no-browser", action="store_true", help="Use the printed URL without opening a browser")
    parser.add_argument("--data-path", action="store_true", help="Print the vault location and exit")
    args = parser.parse_args()
    path = data_path()
    if args.data_path:
        print(path)
        return 0
    os.umask(0o077)
    url = "http://127.0.0.1:8765"
    with socket.socket() as listener:
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            listener.bind(("127.0.0.1", 8765))
            listener.listen(128)
        except OSError as exc:
            print("Cannot start on port 8765. Check for another running instance.", exc, file=sys.stderr)
            return 1
        path.parent.mkdir(parents=True, exist_ok=True)
        if not os.access(path.parent, os.W_OK):
            print("Vault directory is not writable:", path.parent, file=sys.stderr)
            return 1
        print(f"VAPTForge 4.0 • {url}\nVault: {path}\nKeep this window open. Press Ctrl+C to stop.", flush=True)
        app = application(path, None if args.no_browser else url)
        server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=8765,
                                access_log=False, log_level="warning", workers=1))
        try:
            server.run(sockets=[listener])
        except KeyboardInterrupt:
            return 0
        return 0 if server.started else 1


if __name__ == "__main__":
    sys.exit(main())
