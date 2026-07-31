"""
diagnose_network.py

Standalone check: can this machine reach export.arxiv.org at all?
Run this BEFORE assuming the bug is in arxiv-agent's code.

Usage:
    python diagnose_network.py
"""
import socket
import sys
import time

HOST = "export.arxiv.org"
PORT = 443
TIMEOUT = 10


def check_dns():
    print(f"[1/3] Resolving DNS for {HOST} ...")
    try:
        ip = socket.gethostbyname(HOST)
        print(f"      OK — resolved to {ip}")
        return True
    except socket.gaierror as exc:
        print(f"      FAILED — DNS resolution error: {exc}")
        print("      -> Likely a DNS/proxy config issue, not an app bug.")
        return False


def check_tcp_connect():
    print(f"[2/3] Opening TCP connection to {HOST}:{PORT} (timeout={TIMEOUT}s) ...")
    start = time.time()
    try:
        with socket.create_connection((HOST, PORT), timeout=TIMEOUT) as s:
            elapsed = time.time() - start
            print(f"      OK — connected in {elapsed:.2f}s")
            return True
    except socket.timeout:
        print(f"      FAILED — timed out after {TIMEOUT}s")
        print("      -> A proxy/firewall is very likely silently dropping the connection.")
        return False
    except OSError as exc:
        print(f"      FAILED — {exc}")
        print("      -> Connection actively refused/blocked (this is at least a clear error,")
        print("         unlike a silent timeout — check proxy settings or corporate firewall rules).")
        return False


def check_http_request():
    print(f"[3/3] Making a real HTTPS request to arxiv's API ...")
    try:
        import urllib.request
        req = urllib.request.Request(
            f"https://{HOST}/api/query?search_query=all:test&max_results=1"
        )
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            print(f"      OK — HTTP {resp.status}")
            return True
    except Exception as exc:
        print(f"      FAILED — {exc}")
        return False


if __name__ == "__main__":
    print("=" * 60)
    print("arxiv-agent network diagnostic")
    print("=" * 60)

    dns_ok = check_dns()
    tcp_ok = check_tcp_connect() if dns_ok else False
    http_ok = check_http_request() if tcp_ok else False

    print("\n" + "=" * 60)
    if http_ok:
        print("RESULT: Network path to ArXiv is working.")
        print("If `python cli.py search ...` still hangs, the issue is")
        print("likely in the app/agent logic, not the network — use pdb")
        print("(see DEBUGGING.md) to step through search_arxiv_papers().")
    else:
        print("RESULT: Network path to ArXiv is BLOCKED or unreliable.")
        print("This confirms the hang is a network/proxy issue, not a bug")
        print("in arxiv-agent. See RUN_AND_TEST.md Section 5 for proxy fixes,")
        print("or ask your network/IT team whether outbound HTTPS to")
        print(f"{HOST}:443 is permitted from this machine.")
    print("=" * 60)

    sys.exit(0 if http_ok else 1)
