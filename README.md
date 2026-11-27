# zoho-desk-ticket-alert

A small Python script that watches Zoho Desk for new open tickets and alerts you right away with a desktop notification and a loud beep, so you don't miss a ticket on a quiet shift. It can also assign unassigned tickets to you and post a first public reply.

## Why I built this

On a night shift it is easy to miss a new ticket, and a missed ticket means a slow first response. I wanted something that wakes me up when a ticket lands and, if I am away from the keyboard, lets the customer know someone is on it. This script does both, and it is small enough to read in five minutes and change to fit your own setup.

## Features

- Polls the Zoho Desk API for open tickets (optionally limited to one department).
- Ignores tickets that were already open when the script started.
- Desktop notification plus a beep (Windows) until you press any key or the timer ends.
- Auto-reply: assigns an unassigned new ticket to you and adds a public comment. On by default once `ZOHO_AGENT_ID` is set; turn it off with `AUTO_REPLY=false`. Has a dry-run mode.
- All settings come from environment variables. No secrets in the code.

## Requirements

- Python 3.8+
- A Zoho Desk OAuth client with a refresh token (scopes: `Desk.tickets.READ`, plus `Desk.tickets.UPDATE` and `Desk.tickets.CREATE` if you use auto-reply)
- Windows for the beep and key-press stop (`msvcrt`, `winsound`). On other systems the script still runs and shows notifications, without the beep.

```
pip install -r requirements.txt
```

## Setup

1. Create a self-client in the Zoho API Console and generate a refresh token. See the [Zoho Desk OAuth docs](https://desk.zoho.com/DeskAPIDocument#OauthTokens).
2. Copy `.env.example` and fill in your values, then load them into your environment. For example in PowerShell:

```powershell
$env:ZOHO_CLIENT_ID = "..."
$env:ZOHO_CLIENT_SECRET = "..."
$env:ZOHO_REFRESH_TOKEN = "..."
$env:ZOHO_ORG_ID = "..."
python zoho_ticket_alert.py
```

Never commit your real credentials. `.env` is already in `.gitignore`.

## Configuration

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `ZOHO_CLIENT_ID` | yes | | OAuth client ID |
| `ZOHO_CLIENT_SECRET` | yes | | OAuth client secret |
| `ZOHO_REFRESH_TOKEN` | yes | | OAuth refresh token |
| `ZOHO_ORG_ID` | yes | | Zoho Desk organization ID |
| `ZOHO_DEPARTMENT_ID` | no | all | Only watch this department |
| `ZOHO_ACCOUNTS_URL` | no | `https://accounts.zoho.com` | Use your data center domain (.eu, .in, ...) |
| `ZOHO_DESK_URL` | no | `https://desk.zoho.com` | Same, for the Desk API |
| `POLL_SECONDS` | no | `20` | Polling interval. 60 is gentler on rate limits |
| `BEEP_SECONDS` | no | `50` | How long to beep |
| `ALERT_LABEL` | no | `Zoho Desk` | Name shown in the notification title |
| `AUTO_REPLY` | no | `true` | Set to `false` to disable auto-assign and reply |
| `ZOHO_AGENT_ID` | with auto-reply | | Agent ID tickets get assigned to. Without it, auto-reply does nothing |
| `DRY_RUN` | no | `false` | Print what auto-reply would do without doing it |
| `REPLY_TEXT` | no | generic acknowledgement | Text of the public comment |

## Auto-reply: use with care

With `AUTO_REPLY` on (the default) and `ZOHO_AGENT_ID` set, every new ticket with no assignee is assigned to `ZOHO_AGENT_ID` and gets a public comment visible to the customer. Before using it:

- Check that your company allows API access and automated replies. Some teams treat an automatic "I'm working on it" reply as SLA manipulation.
- Test with `DRY_RUN=true` first.
- Zoho Desk also has built-in workflow rules and notifications that may do the same job officially.

## Notes

- API calls are rate limited by Zoho. Keep `POLL_SECONDS` reasonable.
- The script is an independent project and is not affiliated with Zoho.
