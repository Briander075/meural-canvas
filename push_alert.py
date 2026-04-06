#!/usr/bin/env python3
"""
Meural Alert — pushes the lobster alert image and keeps it cycling.

Usage:
    python3 push_alert.py          # push once (used by repeat cron)
    python3 push_alert.py --start  # push + pause slideshow + enable repeat cron
    python3 push_alert.py --stop   # alias for clear_alert.py (re-enables slideshow)

The --start flag is what Proteus calls when Brian goes unresponsive.
The repeat cron (meural:alert-repeat) re-pushes every 5 minutes to prevent
the canvas from timing out or reverting.
"""

import sys
import subprocess
import json
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

from meural_api import MeuralLocal

ALERT_IMAGE = Path(__file__).parent / "alert-lobster.jpg"
SLIDESHOW_CRON_ID = "431fb24b-2433-4635-9de2-dd38300e821a"
ALERT_CRON_ID = "8984fc2f-d721-480d-a9eb-d4cfff7fced9"
STATE_FILE = Path(__file__).parent / "alert_state.json"


def push_lobster():
    local = MeuralLocal()
    result = local.postcard(ALERT_IMAGE)
    if result.get("status") == "pass":
        print("[alert] 🦞 lobster pushed successfully")
    else:
        print(f"[alert] unexpected response: {result}")
    return result


def set_cron_enabled(cron_id: str, enabled: bool):
    action = "enable" if enabled else "disable"
    cmd = ["openclaw", "cron", action, cron_id]
    result = subprocess.run(cmd, capture_output=True, text=True)
    print(f"[alert] cron {action} ({cron_id}): {result.returncode}")
    if result.stderr:
        print(f"[alert] stderr: {result.stderr.strip()}")


def save_state(active: bool):
    with open(STATE_FILE, "w") as f:
        json.dump({"active": active}, f)


def load_state() -> dict:
    if STATE_FILE.exists():
        with open(STATE_FILE) as f:
            return json.load(f)
    return {"active": False}


def start_alert():
    print("[alert] starting alert mode")
    push_lobster()
    # Pause slideshow so it doesn't overwrite the lobster
    set_cron_enabled(SLIDESHOW_CRON_ID, enabled=False)
    # Enable repeat cron (disabled by default)
    set_cron_enabled(ALERT_CRON_ID, enabled=True)
    save_state(active=True)
    print("[alert] 🦞 alert active — lobster will repeat every 5 min until cleared")


def stop_alert():
    """Delegate to clear_alert.py"""
    script = Path(__file__).parent / "clear_alert.py"
    subprocess.run(["python3", str(script)], check=True)


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--start" in args:
        start_alert()
    elif "--stop" in args:
        stop_alert()
    else:
        # Called by repeat cron — just push, no cron management
        push_lobster()
