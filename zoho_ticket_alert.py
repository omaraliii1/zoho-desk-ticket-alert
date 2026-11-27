"""Zoho Desk new-ticket alert.

Polls Zoho Desk for open tickets, shows a desktop notification and beeps
when a new one arrives. Optionally assigns unassigned tickets to you and
posts a public acknowledgement comment (off by default).

Windows only for the beep (msvcrt / winsound). Notifications use plyer.
"""
import os
import time

import requests
from plyer import notification

try:
    import msvcrt
    import winsound
except ImportError:
    msvcrt = None
    winsound = None


def env(name, default=None, required=False):
    value = os.environ.get(name, default)
    if required and not value:
        raise SystemExit(f"Missing required environment variable: {name}")
    return value


# ===== Settings (environment variables) =====
CLIENT_ID = env("ZOHO_CLIENT_ID", required=True)
CLIENT_SECRET = env("ZOHO_CLIENT_SECRET", required=True)
REFRESH_TOKEN = env("ZOHO_REFRESH_TOKEN", required=True)
ORG_ID = env("ZOHO_ORG_ID", required=True)
DEPARTMENT_ID = env("ZOHO_DEPARTMENT_ID", "")
ACCOUNTS_URL = env("ZOHO_ACCOUNTS_URL", "https://accounts.zoho.com")
DESK_URL = env("ZOHO_DESK_URL", "https://desk.zoho.com")
POLL_SECONDS = int(env("POLL_SECONDS", "20"))
BEEP_SECONDS = int(env("BEEP_SECONDS", "50"))
ALERT_LABEL = env("ALERT_LABEL", "Zoho Desk")

# Auto-reply: assign unassigned new tickets to AGENT_ID and add a public comment.
# On by default, but it only acts when ZOHO_AGENT_ID is set. Set AUTO_REPLY=false to disable.
AUTO_REPLY = env("AUTO_REPLY", "true").lower() == "true"
AGENT_ID = env("ZOHO_AGENT_ID", "")
DRY_RUN = env("DRY_RUN", "false").lower() == "true"
REPLY_TEXT = env(
    "REPLY_TEXT",
    "Hello,\n\n"
    "Thank you for contacting us. I am currently checking the issue. "
    "I will update you as soon as I have more information.\n\n"
    "Best regards",
)
# =========================================

_token = {"value": None, "exp": 0}


def get_access_token():
    if _token["value"] and time.time() < _token["exp"]:
        return _token["value"]
    r = requests.post(
        f"{ACCOUNTS_URL}/oauth/v2/token",
        data={
            "refresh_token": REFRESH_TOKEN,
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "grant_type": "refresh_token",
        },
        timeout=30,
    )
    r.raise_for_status()
    data = r.json()
    _token["value"] = data["access_token"]
    _token["exp"] = time.time() + int(data.get("expires_in", 3600)) - 120
    return _token["value"]


def api_headers():
    return {"Authorization": f"Zoho-oauthtoken {get_access_token()}", "orgId": ORG_ID}


def fetch_open_tickets():
    params = {"status": "Open", "sortBy": "-createdTime", "limit": 50}
    if DEPARTMENT_ID:
        params["departmentId"] = DEPARTMENT_ID
    r = requests.get(
        f"{DESK_URL}/api/v1/tickets",
        headers=api_headers(),
        params=params,
        timeout=30,
    )
    if r.status_code == 204:
        return []
    r.raise_for_status()
    return r.json().get("data", [])


def alert(tickets):
    count = len(tickets)
    title = f"{count} Open ticket(s) in {ALERT_LABEL}"
    msg = "\n".join(f"#{t['ticketNumber']} - {t['subject'][:60]}" for t in tickets[:3])
    print(title)
    for t in tickets:
        print(f"  #{t['ticketNumber']} | {t['status']} | {t['subject'][:60]}")
    notification.notify(title=title, message=msg, timeout=10)

    if winsound and msvcrt:
        while msvcrt.kbhit():  # clear old key presses
            msvcrt.getch()
        print(f"Beeping for {BEEP_SECONDS}s... press any key to stop.")
        end = time.time() + BEEP_SECONDS
        while time.time() < end:
            if msvcrt.kbhit():
                msvcrt.getch()
                print("Stopped.")
                break
            winsound.Beep(1200, 300)
            time.sleep(0.2)


def auto_handle(t):
    if not AUTO_REPLY or not AGENT_ID:
        return
    if t.get("assigneeId"):
        return
    if DRY_RUN:
        print(f"[DRY RUN] #{t['ticketNumber']} -> assign to me and add public comment")
        return
    try:
        r = requests.patch(
            f"{DESK_URL}/api/v1/tickets/{t['id']}",
            headers=api_headers(),
            json={"assigneeId": AGENT_ID},
            timeout=30,
        )
        r.raise_for_status()
        r = requests.post(
            f"{DESK_URL}/api/v1/tickets/{t['id']}/comments",
            headers=api_headers(),
            json={"isPublic": True, "contentType": "plainText", "content": REPLY_TEXT},
            timeout=30,
        )
        print("comment:", r.status_code, r.text[:200])
        r.raise_for_status()
        print(f"Assigned and commented on #{t['ticketNumber']}")
    except Exception as e:
        print(f"Auto-handle failed for #{t['ticketNumber']}:", e)


def main():
    previous = {t["id"] for t in fetch_open_tickets()}
    print(f"Started. {len(previous)} existing open tickets ignored.")
    while True:
        time.sleep(POLL_SECONDS)
        try:
            tickets = fetch_open_tickets()
            new_tickets = [t for t in tickets if t["id"] not in previous]
            previous = {t["id"] for t in tickets}
            for t in new_tickets:
                auto_handle(t)
            if new_tickets:
                alert(new_tickets)
            else:
                print(time.strftime("%H:%M:%S"), "- no new tickets")
        except Exception as e:
            print("Error:", e)


if __name__ == "__main__":
    main()
