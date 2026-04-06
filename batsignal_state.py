#!/usr/bin/env python3
"""
Batsignal state management — arm/disarm/check.
Called by Proteus to manage escalation state.

Usage:
  python3 batsignal_state.py arm "message context"
  python3 batsignal_state.py disarm
  python3 batsignal_state.py check   # exits 0 if armed, 1 if disarmed
  python3 batsignal_state.py trigger  # write .batsignal if still armed
"""
import sys
import json
from pathlib import Path
from datetime import datetime

STATE_FILE = Path(__file__).parent / ".batsignal_armed"
TRIGGER = Path(__file__).parent / ".batsignal"


def arm(context: str = ""):
    STATE_FILE.write_text(json.dumps({
        "armed_at": datetime.now().isoformat(),
        "context": context,
    }))
    print(f"[batsignal_state] armed — {context[:60]}")


def disarm():
    if STATE_FILE.exists():
        STATE_FILE.unlink()
        print("[batsignal_state] disarmed")
    else:
        print("[batsignal_state] already disarmed")


def check() -> bool:
    armed = STATE_FILE.exists()
    print(f"[batsignal_state] {'ARMED' if armed else 'disarmed'}")
    return armed


def trigger():
    if STATE_FILE.exists():
        state = json.loads(STATE_FILE.read_text())
        print(f"[batsignal_state] still armed since {state['armed_at']} — triggering lobster")
        TRIGGER.write_text("signal")
        STATE_FILE.unlink()
    else:
        print("[batsignal_state] disarmed — no action needed")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    ctx = sys.argv[2] if len(sys.argv) > 2 else ""

    if cmd == "arm":
        arm(ctx)
    elif cmd == "disarm":
        disarm()
    elif cmd == "check":
        sys.exit(0 if check() else 1)
    elif cmd == "trigger":
        trigger()
