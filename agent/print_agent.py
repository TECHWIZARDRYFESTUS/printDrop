"""
PrintDrop local print agent (Windows/Linux).
This starter agent polls a trusted PrintDrop backend for paid jobs and prints
only after the operator confirms the job. It is intentionally not remotely
auto-printing by default to prevent unwanted/unsafe print jobs.

This standalone example expects you to add authenticated agent API endpoints
and a shop-specific API token before enabling unattended printing.
"""
import os, time, requests, subprocess, platform
from pathlib import Path

SERVER = os.getenv("PRINTDROP_SERVER", "http://127.0.0.1:5000")
AGENT_TOKEN = os.getenv("PRINTDROP_AGENT_TOKEN", "")
POLL_SECONDS = int(os.getenv("POLL_SECONDS", "15"))
DOWNLOAD_DIR = Path(os.getenv("PRINTDROP_DOWNLOAD_DIR", "./print_jobs"))
DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)

def print_file(path):
    system = platform.system()
    if system == "Windows":
        os.startfile(str(path), "print")
    elif system == "Linux":
        subprocess.run(["lp", str(path)], check=True)
    else:
        raise RuntimeError("Configure a printer command for this operating system.")

def main():
    if not AGENT_TOKEN:
        raise SystemExit("Set PRINTDROP_AGENT_TOKEN after configuring a secure agent token.")
    print(f"PrintDrop agent ready for {SERVER}.")
    while True:
        # API endpoint is deliberately not exposed until token authentication and
        # signed job delivery are implemented for the specific shop deployment.
        print("Waiting: configure /api/agent/next and /api/agent/ack before enabling printing.")
        time.sleep(POLL_SECONDS)

if __name__ == "__main__":
    main()
