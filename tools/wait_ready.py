"""Wait for the local test service on slow CI workers."""
from time import sleep, monotonic
from urllib.request import build_opener, ProxyHandler

def wait_ready(proc,port):
    client=build_opener(ProxyHandler({}))
    until=monotonic()+45
    while monotonic()<until:
        if proc.poll() is not None:
            raise RuntimeError("Test server exited before startup")
        try:
            with client.open(f"http://127.0.0.1:{port}/api/health",timeout=2) as resp:
                if resp.status==200:
                    return
        except OSError:
            sleep(.2)
    raise TimeoutError("Test server failed to start")
