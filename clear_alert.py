#!/usr/bin/env python3
"""
Meural Alert Clear — call this when Brian responds.

Re-enables the slideshow cron and disables the alert repeat cron.
"""

import subprocess
import json
from pathlib import Path

SLIDESHOW_CRON_ID = "431fb24b-2433-4635-9de2-dd38300e821a"
ALERT_CRON_ID = "8984fc2f-d721-480d-a9eb-d4cfff7fced9"
STATE_FILE = Path(__file__).parent / "alert_state.json"


def set_cron_enabled(cron_id: str, enabled: bool):
    action = "enable" if enabled else "disable"
    cmd = ["openclaw", "cron", action, cron_id]
    result = subprocess.run(cmd, capture_output=True, text=True)
    print(f"[clear] cron {action} ({cron_id}): {result.returncode}")
    if result.stderr:
        print(f"[clear] stderr: {result.stderr.strip()}")


def save_state(active: bool):
    with open(STATE_FILE, "w") as f:
        json.dump({"active": active}, f)


if __name__ == "__main__":
    print("[clear] clearing alert mode")
    # Disable the repeat cron
    set_cron_enabled(ALERT_CRON_ID, enabled=False)
    # Re-enable slideshow
    set_cron_enabled(SLIDESHOW_CRON_ID, enabled=True)
    save_state(active=False)
    print("[clear] ✓ slideshow resumed, alert cleared")
