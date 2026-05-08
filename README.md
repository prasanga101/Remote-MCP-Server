# OpsCore

OpsCore is an AI-powered infrastructure monitoring system that lets approved users query live machine diagnostics from Claude Desktop using natural language.

It exposes CPU, memory, and disk metrics from your machine through a FastAPI server, then bridges Claude Desktop to that server with a small local MCP connector.

## What It Does

- Reads real system metrics with `psutil`
- Exposes diagnostics over HTTP with FastAPI
- Uses ngrok to make the local FastAPI server reachable from another machine
- Provides an admin dashboard for granting and revoking user access
- Emails approved users a generated `opscore_connector.py` file and Claude Desktop config instructions
- Checks every diagnostics request against `users.json`

## Architecture

```text
Your machine
├── FastAPI server
├── psutil system metrics
├── ngrok public tunnel
├── users.json access list
└── admin dashboard

User machine
├── Claude Desktop
└── opscore_connector.py
    └── calls your ngrok FastAPI URL with the approved email
```

Claude Desktop runs the connector as a local MCP server. The connector does not read the user's machine metrics. It calls your OpsCore FastAPI server, which returns diagnostics from your machine.

## Project Structure

```text
.
├── app/
│   ├── main.py                  # FastAPI app, admin dashboard, email flow, API endpoints
│   ├── server.py                # Local-only MCP variant
│   ├── auth/
│   │   └── access_control.py    # users.json validation helper
│   └── tools/
│       └── system_tools.py      # psutil CPU, memory, and disk functions
├── opscore_connnector.py        # standalone connector draft
├── users.json                   # approved users
├── requirements.txt
└── README.md
```

## Setup

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file:

```env
GMAIL_ADDRESS=your-gmail-address@gmail.com
GMAIL_APP_PASS=your-gmail-app-password
NGROK_URL=https://your-ngrok-url.ngrok-free.app
USERS_FILE=users.json
```

`NGROK_URL` must be the active public URL pointing to your FastAPI server.

## Run OpsCore

Start the FastAPI server:

```bash
uvicorn app.main:app --reload --port 8000
```

In another terminal, expose it with ngrok:

```bash
ngrok http 8000
```

Copy the ngrok HTTPS URL into `.env` as `NGROK_URL`, then restart the FastAPI server so new generated connectors use the current URL.

Open the admin dashboard:

```text
http://localhost:8000
```

Add a user's email. OpsCore will:

1. Save the email to `users.json`
2. Generate a connector with that email embedded
3. Email the connector and Claude Desktop setup instructions

## Claude Desktop User Setup

The approved user should:

1. Install dependencies:

```bash
pip install mcp requests
```

2. Save the emailed attachment as:

```text
~/Documents/opscore_connector.py
```

3. Add this to Claude Desktop config:

```json
{
  "mcpServers": {
    "opscore": {
      "command": "python3",
      "args": ["~/Documents/opscore_connector.py"]
    }
  }
}
```

4. Fully quit and reopen Claude Desktop.

Then they can ask Claude things like:

```text
What is the current CPU usage?
Give me a full system diagnostics summary.
How much memory is being used right now?
What is the disk usage on this machine?
```

## API Endpoints

```text
GET /validate?email=user@example.com
GET /system-info?email=user@example.com
GET /cpu?email=user@example.com
GET /memory?email=user@example.com
GET /disk?email=user@example.com
```

Each diagnostics endpoint checks whether the supplied email exists in `users.json`.

## Access Control

Access is controlled by `users.json`.

Granting access adds an email:

```json
{
  "user@example.com": {
    "email": "user@example.com"
  }
}
```

Revoking access removes the email. Since the server checks `users.json` on every request, revocation takes effect immediately.

## Important Notes

- The dashboard-generated connector is the one users should install.
- The checked-in `opscore_connnector.py` is a standalone draft and may need the email and ngrok URL updated manually.
- If your ngrok URL changes after sending an email, existing connectors will still point to the old URL.
- This project uses email as an access identifier, not strong authentication. Anyone who knows an approved email could spoof it unless you add tokens or signed requests.
- Protect the admin dashboard before exposing it beyond local development.

## Local-Only MCP Variant

`app/server.py` is a separate local MCP server variant. It reads metrics directly from the machine where it is running and checks `OPSCORE_USER_EMAIL` against `users.json`.

The main ngrok-based OpsCore flow uses `app/main.py`.
