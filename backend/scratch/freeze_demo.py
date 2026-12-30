"""
Freeze demo: does one slow /analyze request block everyone else?

How it works:
  1. Start 3 /analyze requests at the same time (each calls the AI).
  2. While they run, keep pinging the tiny health check "/" every 0.1 s.
  3. Print how long the health check had to wait.

If the server is healthy, "/" answers in a few milliseconds even while
the AI calls are running. If the event loop is blocked, "/" has to
wait until the AI calls finish.

Run it (with the server already running in another terminal):
    python scratch/freeze_demo.py
"""
import threading
import time
import urllib.parse
import urllib.request

BASE = "http://127.0.0.1:8000"
SCAM_TEXT = (
    "Hello, this is SBI bank. Your account will be blocked today. "
    "Share the OTP sent to your phone to keep it active."
)


def call_analyze(i: int) -> None:
    body = urllib.parse.urlencode({"text": SCAM_TEXT}).encode()
    start = time.perf_counter()
    urllib.request.urlopen(f"{BASE}/api/v1/analyze", data=body, timeout=60).read()
    print(f"  /analyze #{i} finished after {time.perf_counter() - start:.2f} s")


def main() -> None:
    print("Starting 3 /analyze requests at once...")
    workers = [threading.Thread(target=call_analyze, args=(i,)) for i in range(1, 4)]
    for w in workers:
        w.start()

    waits = []
    while any(w.is_alive() for w in workers):
        start = time.perf_counter()
        urllib.request.urlopen(f"{BASE}/", timeout=60).read()
        waits.append(time.perf_counter() - start)
        time.sleep(0.1)

    for w in workers:
        w.join()

    print()
    print(f"Health check '/' was pinged {len(waits)} times while the AI was busy.")
    print(f"Slowest health check: {max(waits) * 1000:.0f} ms")
    print("(A few ms = healthy.  Hundreds or thousands of ms = the server froze.)")


if __name__ == "__main__":
    main()
