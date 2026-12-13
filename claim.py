#!/usr/bin/env python3
"""Claim the Honeygain daily lucky pot ("honeypot") once a day at a fixed UTC time.

Standard library only. Configuration is by environment variables:

  JWT_TOKEN        Honeygain access token (preferred), or
  EMAIL, PASSWORD  Honeygain login (used to fetch a token if JWT_TOKEN is not set)
  DISCORD_WEBHOOK  Optional Discord webhook URL for notifications
  CLAIM_HOUR       Hour (UTC, 0-23) to claim at. Default 23
  CLAIM_MINUTE     Minute to claim at. Default 0
  RUN_ON_START     "true" to claim once immediately on container start. Default false
  RETRIES          Attempts per run if the request fails. Default 3
"""

import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.request

API = "https://dashboard.honeygain.com/api"
UA = "Mozilla/5.0 (X11; Linux x86_64) honeygain-daily/1.0"


def log(msg: str) -> None:
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    print(f"[{now}] {msg}", flush=True)


def request(method: str, path: str, token: str | None = None, body: dict | None = None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(f"{API}{path}", data=data, method=method)
    req.add_header("User-Agent", UA)
    req.add_header("Accept", "application/json")
    if data is not None:
        req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read().decode() or "{}"
            return resp.status, json.loads(raw)
    except urllib.error.HTTPError as e:
        raw = e.read().decode(errors="replace")
        try:
            return e.code, json.loads(raw)
        except json.JSONDecodeError:
            return e.code, {"raw": raw}


def get_token() -> str:
    token = os.environ.get("JWT_TOKEN", "").strip()
    if token:
        return token
    email, password = os.environ.get("EMAIL"), os.environ.get("PASSWORD")
    if not (email and password):
        raise RuntimeError("Set JWT_TOKEN, or both EMAIL and PASSWORD")
    status, body = request("POST", "/v2/authenticate", body={"email": email, "password": password})
    token = (body.get("data") or {}).get("access_token")
    if status != 200 or not token:
        raise RuntimeError(f"Login failed (HTTP {status})")
    return token


def notify(message: str) -> None:
    url = os.environ.get("DISCORD_WEBHOOK", "").strip()
    if not url:
        return
    req = urllib.request.Request(
        url,
        data=json.dumps({"content": message}).encode(),
        headers={"Content-Type": "application/json", "User-Agent": UA},
        method="POST",
    )
    try:
        urllib.request.urlopen(req, timeout=15).read()
    except Exception as e:  # notifications must never break the claim loop
        log(f"Discord notification failed: {e}")


def claim_once() -> bool:
    """Try to claim the pot. Returns True if the run is finished (claimed or already claimed)."""
    token = get_token()
    status, body = request("POST", "/v1/contest_winnings", token=token)
    if status in (200, 201):
        credits = (body.get("data") or {}).get("credits")
        msg = f"Honeypot claimed: {credits} credits" if credits is not None else "Honeypot claimed"
        log(msg)
        notify(f"🍯 {msg}")
        return True
    if status in (400, 403, 409, 422):
        # Typically means the pot was already opened today.
        msg = f"Honeypot not claimable (HTTP {status}): likely already claimed today"
        log(msg)
        notify(f"🍯 {msg}")
        return True
    if status == 401:
        raise RuntimeError("Unauthorized (HTTP 401): JWT_TOKEN is expired or invalid")
    raise RuntimeError(f"Unexpected response (HTTP {status}): {body}")


def run_with_retries() -> None:
    attempts = max(1, int(os.environ.get("RETRIES", "3")))
    for i in range(1, attempts + 1):
        try:
            if claim_once():
                return
        except Exception as e:
            log(f"Attempt {i}/{attempts} failed: {e}")
            if i == attempts:
                notify(f"🍯 Honeypot claim failed: {e}")
            else:
                time.sleep(60 * i)


def seconds_until_next_run(hour: int, minute: int) -> float:
    now = dt.datetime.now(dt.timezone.utc)
    target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if target <= now:
        target += dt.timedelta(days=1)
    return (target - now).total_seconds()


def main() -> int:
    hour = int(os.environ.get("CLAIM_HOUR", "23"))
    minute = int(os.environ.get("CLAIM_MINUTE", "0"))
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        print("CLAIM_HOUR must be 0-23 and CLAIM_MINUTE 0-59", file=sys.stderr)
        return 2

    if os.environ.get("RUN_ON_START", "false").lower() in ("1", "true", "yes"):
        log("RUN_ON_START set, claiming now")
        run_with_retries()

    while True:
        wait = seconds_until_next_run(hour, minute)
        log(f"Next claim at {hour:02d}:{minute:02d} UTC (in {int(wait // 3600)}h {int(wait % 3600 // 60)}m)")
        time.sleep(wait)
        run_with_retries()
        time.sleep(5)  # guard against re-triggering within the same second


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(0)
