"""Single run command: python run.py   Owner: (1)

Starts the backend (FastAPI, http://127.0.0.1:8000) and the interface
(Gradio, http://127.0.0.1:7860) together and opens the interface in the browser.
Press Ctrl+C once to stop both.

Options:
    python run.py --api-only     backend only (for scripts that call the API)
    python run.py --no-browser   do not open the browser
    python run.py --reload       restart the backend when code changes (development)
Ports can be changed with the environment variables API_PORT and UI_PORT.
"""
import argparse
import os
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HOST = "127.0.0.1"
API_PORT = int(os.getenv("API_PORT", "8000"))
UI_PORT = int(os.getenv("UI_PORT", "7860"))
START_TIMEOUT_S = 120  # first start can be slow (imports, Gradio)


def wait_until_up(url: str, proc: subprocess.Popen, timeout_s: float) -> bool:
    """True when url answers; False if the process exits or the timeout passes."""
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            return False
        try:
            with urllib.request.urlopen(url, timeout=2):
                return True
        except Exception:
            time.sleep(0.5)
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description="Start the receipt extraction app.")
    parser.add_argument("--api-only", action="store_true", help="start only the backend")
    parser.add_argument("--no-browser", action="store_true", help="do not open the browser")
    parser.add_argument("--reload", action="store_true", help="auto-reload the backend on code changes")
    args = parser.parse_args()

    api_url = f"http://{HOST}:{API_PORT}"
    ui_url = f"http://{HOST}:{UI_PORT}"
    env = os.environ.copy()
    env.setdefault("BACKEND_URL", api_url)  # the UI calls the backend at this address
    env["UI_PORT"] = str(UI_PORT)

    procs: list[subprocess.Popen] = []
    try:
        api_cmd = [sys.executable, "-m", "uvicorn", "app.main:app", "--host", HOST, "--port", str(API_PORT)]
        if args.reload:
            api_cmd.append("--reload")
        print(f"Starting backend on {api_url} ...")
        api = subprocess.Popen(api_cmd, cwd=ROOT, env=env)
        procs.append(api)
        if not wait_until_up(f"{api_url}/health", api, START_TIMEOUT_S):
            print(f"\nThe backend did not start (see the error above). Check that the venv is active,\n"
                  f"`pip install -r requirements.txt` was run and port {API_PORT} is not already in use.")
            return 1

        if args.api_only:
            print(f"\nBackend ready: {api_url}/docs   (Ctrl+C to stop)\n")
            return api.wait()

        print(f"Starting interface on {ui_url} ...")
        ui = subprocess.Popen([sys.executable, str(ROOT / "ui" / "app.py")], cwd=ROOT, env=env)
        procs.append(ui)
        if not wait_until_up(ui_url, ui, START_TIMEOUT_S):
            print(f"\nThe interface did not start (see the error above). Is port {UI_PORT} already in use?")
            return 1

        print(f"\nReady. Open {ui_url}   (API docs: {api_url}/docs)\nPress Ctrl+C to stop.\n")
        if not args.no_browser:
            webbrowser.open(ui_url)

        while all(p.poll() is None for p in procs):
            time.sleep(1)
        print("\nOne part of the app stopped (see the error above); stopping the other.")
        return 1
    except KeyboardInterrupt:
        print("\nStopping ...")
        return 0
    finally:
        for p in procs:
            if p.poll() is None:
                p.terminate()
        for p in procs:
            try:
                p.wait(timeout=10)
            except subprocess.TimeoutExpired:
                p.kill()


if __name__ == "__main__":
    sys.exit(main())
