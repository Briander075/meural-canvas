#!/usr/bin/env python3
"""
Batsignal — triggered by launchd WatchPaths when Proteus drops .batsignal file.
Pushes the lobster image and pauses the slideshow.
Clear by dropping .batsignal-clear file.
"""
import subprocess
import sys
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

TRIGGER = Path(__file__).parent / ".batsignal"
CLEAR_TRIGGER = Path(__file__).parent / ".batsignal-clear"
ALERT_IMAGE = Path(__file__).parent / "alert-lobster.jpg"
SLIDESHOW_PLIST = str(Path.home() / "Library/LaunchAgents/com.proteus.meural-slideshow.plist")
LOG = Path.home() / "meural-library/logs/batsignal.log"

def log(msg):
    print(msg, flush=True)  # goes to plist StandardOutPath

def push_lobster():
    from meural_api import MeuralLocal
    local = MeuralLocal()
    result = local.postcard(ALERT_IMAGE)
    log(f"[batsignal] postcard result: {result}")
    return result.get("status") == "pass"

def pause_slideshow():
    r = subprocess.run(["launchctl", "unload", SLIDESHOW_PLIST], capture_output=True, text=True)
    log(f"[batsignal] slideshow unload: rc={r.returncode} {r.stderr.strip()}")

def resume_slideshow():
    r = subprocess.run(["launchctl", "load", SLIDESHOW_PLIST], capture_output=True, text=True)
    log(f"[batsignal] slideshow load: rc={r.returncode} {r.stderr.strip()}")

log(f"[batsignal] fired — trigger={TRIGGER.exists()} clear={CLEAR_TRIGGER.exists()}")

if CLEAR_TRIGGER.exists():
    CLEAR_TRIGGER.unlink()
    resume_slideshow()
    log("[batsignal] alert cleared ✓")
elif TRIGGER.exists():
    TRIGGER.unlink()
    pause_slideshow()
    if push_lobster():
        log("[batsignal] 🦞 lobster on screen ✓")
    else:
        log("[batsignal] push failed ✗")
else:
    log("[batsignal] no trigger file found — spurious wake, ignoring")
