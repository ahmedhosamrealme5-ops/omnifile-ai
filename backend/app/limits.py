"""Modular usage-limit system (freemium-ready, no fake payments).
The active plan is config only; a real payment provider can set it later."""
import os
import time

from fastapi import HTTPException

from . import storage

PLANS = {
    "free": {"daily_actions": int(os.environ.get("OMNIFILE_FREE_DAILY_ACTIONS", "100")),
             "max_upload_mb": int(os.environ.get("OMNIFILE_MAX_UPLOAD_MB", "25"))},
    "premium": {"daily_actions": 10000, "max_upload_mb": 200},
}

ACTIVE_PLAN = os.environ.get("OMNIFILE_PLAN", "free")


def plan():
    p = PLANS.get(ACTIVE_PLAN, PLANS["free"])
    return {"name": ACTIVE_PLAN, **p}


def used_today() -> int:
    day_start = time.time() - (time.time() % 86400)
    return sum(1 for h in storage.history() if h["ts"] >= day_start and h["action"] != "upload")


def check():
    p = plan()
    if used_today() >= p["daily_actions"]:
        raise HTTPException(429, f"Daily processing limit reached for the {p['name']} plan "
                                 f"({p['daily_actions']} actions). Try again tomorrow.")


def status() -> dict:
    p = plan()
    return {"plan": p["name"], "daily_actions_limit": p["daily_actions"],
            "used_today": used_today(), "max_upload_mb": p["max_upload_mb"],
            "note": "Plan limits are config-driven; no payment provider is connected."}
