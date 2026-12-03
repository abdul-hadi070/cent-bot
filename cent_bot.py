"""
CENT@CASA seat watcher -> phone alerts (ntfy app, Telegram optional).

Checks the official CISIA calendar for CEnT-S and sends you a Telegram
message when a CENT@CASA date has open seats (or a new CENT@CASA date appears).

Usage:
  python cent_bot.py            # check once (used by GitHub Actions)
  python cent_bot.py --loop     # keep checking every CHECK_EVERY_SECONDS (run on your PC)
  python cent_bot.py --test     # send a test message to make sure Telegram works

Settings come from environment variables:
  NTFY_TOPIC        - your secret topic name in the ntfy app (recommended, works without VPN)
  TELEGRAM_TOKEN    - optional, from @BotFather
  TELEGRAM_CHAT_ID  - optional, your Telegram chat id
  INCLUDE_UNI=1     - optional: also alert for CENT@UNI (in-person) sessions
"""
import json
import os
import sys
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup

CALENDAR_URL = "https://testcisia.it/calendario.php?tolc=cents&lingua=inglese"
STATE_FILE = Path(__file__).with_name("state.json")
CHECK_EVERY_SECONDS = int(os.environ.get("CHECK_EVERY_SECONDS", "60"))  # --loop mode on your PC

NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "").strip()
TOKEN = os.environ.get("TELEGRAM_TOKEN", "")
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")
INCLUDE_UNI = os.environ.get("INCLUDE_UNI") == "1"

CLOSED_WORDS = ("ESAURITI", "CHIUS", "SOLD OUT", "CLOSED", "FULL")
HEADERS = {"User-Agent": "Mozilla/5.0 (personal CENT@CASA seat watcher)"}


def send(text: str, urgent: bool = False) -> None:
    sent = False
    if NTFY_TOPIC:
        try:
            r = requests.post(
                f"https://ntfy.sh/{NTFY_TOPIC}",
                data=text.encode("utf-8"),
                headers={
                    "Title": "CENT@CASA alert",
                    "Priority": "urgent" if urgent else "default",
                    "Tags": "rotating_light" if urgent else "bell",
                    "Click": CALENDAR_URL,
                },
                timeout=20,
            )
            sent = r.ok
            if not r.ok:
                print("ntfy error:", r.text)
        except Exception as e:
            print("ntfy failed:", e)
    if TOKEN and CHAT_ID:
        try:
            r = requests.post(
                f"https://api.telegram.org/bot{TOKEN}/sendMessage",
                data={"chat_id": CHAT_ID, "text": text, "disable_web_page_preview": True},
                timeout=20,
            )
            sent = sent or r.ok
            if not r.ok:
                print("Telegram error:", r.text)
        except Exception as e:
            print("Telegram failed:", e)
    if not sent:
        print("[not sent - check NTFY_TOPIC] " + text)


def fetch_sessions(html: str) -> list[dict]:
    """Parse every row of the calendar table into a dict keyed by column header."""
    soup = BeautifulSoup(html, "html.parser")
    sessions = []
    for table in soup.find_all("table"):
        rows = table.find_all("tr")
        if not rows:
            continue
        header = [c.get_text(" ", strip=True).upper() for c in rows[0].find_all(["th", "td"])]
        if not any("MODALIT" in h for h in header):
            continue
        for tr in rows[1:]:
            cells = [c.get_text(" ", strip=True) for c in tr.find_all(["td", "th"])]
            if len(cells) < len(header):
                continue
            row = dict(zip(header, cells))
            get = lambda key: next((v for k, v in row.items() if key in k), "")
            sessions.append({
                "mode": get("MODALIT"),
                "university": get("UNIVERSIT"),
                "city": get("CITT"),
                "deadline": get("FINE ISCRIZ") or get("DEADLINE"),
                "seats": get("POSTI"),
                "status": get("STATO") or get("STATUS"),
                "date": get("DATA") or get("DATE"),
            })
    return sessions


def is_open(s: dict) -> bool:
    status = s["status"].upper()
    if any(w in status for w in CLOSED_WORDS):
        return False
    return "DISPONIBIL" in status or "AVAILABLE" in status or s["seats"].strip().isdigit()


def key(s: dict) -> str:
    return f'{s["mode"]}|{s["university"]}|{s["date"]}'


def describe(s: dict) -> str:
    return (f'{s["mode"]} - {s["date"]}\n{s["university"]} ({s["city"]})\n'
            f'Seats: {s["seats"]} | Status: {s["status"]}\nRegister by: {s["deadline"]}')


def check_once() -> None:
    r = requests.get(CALENDAR_URL, headers=HEADERS, timeout=30)
    r.raise_for_status()
    sessions = fetch_sessions(r.text)
    if not sessions:
        print("Warning: no sessions parsed - the page layout may have changed.")
        return

    wanted = [s for s in sessions if "CASA" in s["mode"].upper() or INCLUDE_UNI]
    old = json.loads(STATE_FILE.read_text()) if STATE_FILE.exists() else {"open": [], "seen": []}
    first_run = not STATE_FILE.exists()

    open_now = {key(s): s for s in wanted if is_open(s)}
    newly_open = [s for k, s in open_now.items() if k not in old["open"]]
    new_dates = [s for s in wanted if key(s) not in old["seen"] and key(s) not in open_now]

    for s in newly_open:
        send("🟢 CENT SEATS AVAILABLE!\n\n" + describe(s) + "\n\nBook now: " + CALENDAR_URL, urgent=True)
    if not first_run:
        for s in new_dates:
            send("🆕 New CENT date listed (no seats yet)\n\n" + describe(s))

    STATE_FILE.write_text(json.dumps({
        "open": list(open_now),
        "seen": sorted(set(old["seen"]) | {key(s) for s in wanted}),
    }, indent=1))
    print(f"Checked {len(sessions)} rows, {len(wanted)} watched, {len(open_now)} open, "
          f"{len(newly_open)} new alerts.")


if __name__ == "__main__":
    if "--test" in sys.argv:
        send("✅ CENT@CASA watcher is connected. You'll get an alert here when seats open.", urgent=True)
    elif "--loop" in sys.argv:
        send("👀 CENT@CASA watcher started.")
        while True:
            try:
                check_once()
            except Exception as e:
                print("Check failed:", e)
            time.sleep(CHECK_EVERY_SECONDS)
    else:
        check_once()
