import json
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
from pathlib import Path
import os

from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse
from dotenv import load_dotenv
from app.tools.system_tools import (
    get_system_info,
    get_cpu_info,
    get_memory_info,
    get_disk_info
)

load_dotenv()

# ── Config ────────────────────────────────────────────────────────
GMAIL_ADDRESS  = os.getenv("GMAIL_ADDRESS")
GMAIL_APP_PASS = os.getenv("GMAIL_APP_PASS")
NGROK_URL      = os.getenv("NGROK_URL")
USERS_FILE     = Path(os.getenv("USERS_FILE", "users.json"))

app = FastAPI()

# ── Persistence ───────────────────────────────────────────────────
def load_users() -> dict:
    if USERS_FILE.exists():
        return json.loads(USERS_FILE.read_text())
    return {}

def save_users(users: dict):
    USERS_FILE.write_text(json.dumps(users, indent=2))

# ── Connector generator ───────────────────────────────────────────
def build_connector(email: str) -> str:
    return f'''import os
import requests
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("OpsCore")

BASE_URL = "{NGROK_URL}"
USER_EMAIL = "{email}"


@mcp.tool()
def get_system_info_tool():
    """Get full system diagnostics including CPU, memory and disk."""
    return requests.get(
        f"{{BASE_URL}}/system-info",
        params={{"email": USER_EMAIL}}
    ).json()


@mcp.tool()
def get_cpu_info_tool():
    """Get current CPU usage percentage."""
    return requests.get(
        f"{{BASE_URL}}/cpu",
        params={{"email": USER_EMAIL}}
    ).json()


@mcp.tool()
def get_memory_info_tool():
    """Get current memory usage and availability."""
    return requests.get(
        f"{{BASE_URL}}/memory",
        params={{"email": USER_EMAIL}}
    ).json()


@mcp.tool()
def get_disk_info_tool():
    """Get current disk usage and free space."""
    return requests.get(
        f"{{BASE_URL}}/disk",
        params={{"email": USER_EMAIL}}
    ).json()


if __name__ == "__main__":
    mcp.run(transport="stdio")
'''

def build_config(connector_path: str) -> str:
    return json.dumps({
        "mcpServers": {
            "opscore": {
                "command": "python3",
                "args": [connector_path]
            }
        }
    }, indent=2)

# ── Emails ────────────────────────────────────────────────────────
def send_approval_email(to_email: str):
    connector_code = build_connector(to_email)

    # Platform-specific connector paths for instructions
    mac_path   = "~/Documents/opscore_connector.py"
    win_path   = r"C:\OpsCore\opscore_connector.py"
    linux_path = "~/Documents/opscore_connector.py"
    config     = build_config(mac_path)  # shown as example; user adjusts to their OS path

    msg = MIMEMultipart("mixed")
    msg["Subject"] = "OpsCore — You've been granted access"
    msg["From"]    = GMAIL_ADDRESS
    msg["To"]      = to_email

    body = f"""Hello,

You have been granted access to the OpsCore Infrastructure Monitoring service.

IMPORTANT: This service requires Claude Desktop, not Claude web (claude.ai).
Download it here if you haven't already: https://claude.ai/download

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
STEP 1 — Install dependencies
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  pip install mcp requests

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
STEP 2 — Save the attached connector file
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  Download the attached file: opscore_connector.py
  Save it somewhere permanent on your machine:

  Mac/Linux: ~/Documents/opscore_connector.py
  Windows:   C:\\OpsCore\\opscore_connector.py

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
STEP 3 — Open your Claude Desktop config file
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  Mac:     ~/Library/Application Support/Claude/claude_desktop_config.json
  Windows: %APPDATA%\\Claude\\claude_desktop_config.json
  Linux:   ~/.config/Claude/claude_desktop_config.json

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
STEP 4 — Paste this config (update the path to match where you saved the file)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

{config}

If the file already has other mcpServers, just add the "opscore"
block inside the existing "mcpServers" object.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
STEP 5 — Restart Claude Desktop
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  Fully quit and reopen Claude Desktop. That's it.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
STEP 6 — Start prompting
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  Try these in Claude Desktop:

  • "What is the current CPU usage?"
  • "Give me a full system diagnostics summary."
  • "How much memory is being used right now?"
  • "What is the disk usage on this machine?"

Your access is tied to this email address. If revoked, the tools
will stop responding immediately.

— Prasanga Uprety
"""
    msg.attach(MIMEText(body, "plain"))

    # Attach connector file
    attachment = MIMEApplication(
        connector_code.encode("utf-8"),
        Name="opscore_connector.py"
    )
    attachment["Content-Disposition"] = 'attachment; filename="opscore_connector.py"'
    msg.attach(attachment)

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as s:
        s.login(GMAIL_ADDRESS, GMAIL_APP_PASS)
        s.sendmail(GMAIL_ADDRESS, to_email, msg.as_string())


def send_revocation_email(to_email: str):
    msg = MIMEMultipart("alternative")
    msg["Subject"] = "OpsCore — Your access has been revoked"
    msg["From"]    = GMAIL_ADDRESS
    msg["To"]      = to_email
    body = """Hello,

Your access to the OpsCore Infrastructure Monitoring service has been revoked.

You will no longer be able to query system diagnostics through Claude Desktop.

If you believe this is a mistake, contact your administrator.

— OpsCore Admin
"""
    msg.attach(MIMEText(body, "plain"))
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as s:
        s.login(GMAIL_ADDRESS, GMAIL_APP_PASS)
        s.sendmail(GMAIL_ADDRESS, to_email, msg.as_string())


# ── MCP validation endpoint ───────────────────────────────────────
@app.get("/validate")
async def validate(email: str):
    users = load_users()
    if email in users:
        return {"access": True, "email": email}
    return {"access": False}

@app.get("/system-info")
async def system_info(email: str):
    if email not in load_users():
        return {"error": "Unauthorized"}
    return get_system_info()

@app.get("/cpu")
async def cpu(email: str):
    if email not in load_users():
        return {"error": "Unauthorized"}
    return get_cpu_info()

@app.get("/memory")
async def memory(email: str):
    if email not in load_users():
        return {"error": "Unauthorized"}
    return get_memory_info()

@app.get("/disk")
async def disk(email: str):
    if email not in load_users():
        return {"error": "Unauthorized"}
    return get_disk_info()


# ── Admin Dashboard ───────────────────────────────────────────────
@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request, message: str = "", error: str = ""):
    users = load_users()
    rows = ""
    for email in users:
        rows += f"""
        <tr>
          <td>{email}</td>
          <td><span class="badge">Active</span></td>
          <td>
            <form method="POST" action="/remove" style="display:inline">
              <input type="hidden" name="email" value="{email}" />
              <button type="submit" class="btn-remove">Revoke</button>
            </form>
          </td>
        </tr>"""

    if not rows:
        rows = '<tr><td colspan="3" class="empty">No users added yet.</td></tr>'

    msg_html = ""
    if message:
        msg_html = f'<div class="alert alert-ok">{message}</div>'
    if error:
        msg_html = f'<div class="alert alert-err">{error}</div>'

    count = len(users)

    return HTMLResponse(f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>OpsCore — Admin</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=Bebas+Neue&display=swap" rel="stylesheet">
  <style>
    :root {{
      --bg:      #05080C;
      --surface: #0A0F15;
      --border:  #141E28;
      --accent:  #00FF94;
      --red:     #FF2D55;
      --text:    #C8D8E8;
      --muted:   #3A4F63;
      --mono:    'IBM Plex Mono', monospace;
      --display: 'Bebas Neue', sans-serif;
    }}
    *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{ background: var(--bg); color: var(--text); font-family: var(--mono); min-height: 100vh; }}
    body::before {{
      content: ''; position: fixed; inset: 0;
      background: repeating-linear-gradient(0deg, transparent, transparent 2px, rgba(0,0,0,0.08) 2px, rgba(0,0,0,0.08) 4px);
      pointer-events: none; z-index: 100;
    }}
    body::after {{
      content: ''; position: fixed; inset: 0;
      background-image: linear-gradient(rgba(0,255,148,0.03) 1px, transparent 1px), linear-gradient(90deg, rgba(0,255,148,0.03) 1px, transparent 1px);
      background-size: 32px 32px; pointer-events: none; z-index: 0;
    }}
    .wrap {{ position: relative; z-index: 1; max-width: 860px; margin: 0 auto; padding: 3rem 2rem; }}
    header {{ display: flex; align-items: flex-end; justify-content: space-between; margin-bottom: 3rem; padding-bottom: 1.5rem; border-bottom: 1px solid var(--border); }}
    .logo {{ font-family: var(--display); font-size: 3.5rem; letter-spacing: 0.05em; color: var(--accent); line-height: 1; text-shadow: 0 0 40px rgba(0,255,148,0.3); }}
    .logo span {{ color: var(--text); }}
    .header-meta {{ text-align: right; }}
    .header-meta .label {{ font-size: 0.6rem; letter-spacing: 0.2em; color: var(--muted); text-transform: uppercase; }}
    .header-meta .count {{ font-size: 2rem; font-weight: 600; color: var(--accent); line-height: 1.2; }}
    .alert {{ font-size: 0.72rem; padding: 0.75rem 1rem; margin-bottom: 1.5rem; border-left: 3px solid; }}
    .alert-ok  {{ border-color: var(--accent); background: rgba(0,255,148,0.05); color: var(--accent); }}
    .alert-err {{ border-color: var(--red);    background: rgba(255,45,85,0.05);  color: var(--red); }}
    .add-section {{ background: var(--surface); border: 1px solid var(--border); padding: 1.5rem; margin-bottom: 2rem; }}
    .section-title {{ font-size: 0.6rem; letter-spacing: 0.2em; text-transform: uppercase; color: var(--muted); margin-bottom: 1rem; }}
    .input-row {{ display: flex; gap: 0.75rem; }}
    input[type=email] {{ flex: 1; background: var(--bg); border: 1px solid var(--border); color: var(--text); font-family: var(--mono); font-size: 0.82rem; padding: 0.7rem 1rem; outline: none; transition: border-color 0.2s; }}
    input[type=email]:focus {{ border-color: var(--accent); }}
    input[type=email]::placeholder {{ color: var(--muted); }}
    .btn-add {{ background: var(--accent); color: var(--bg); font-family: var(--mono); font-size: 0.72rem; font-weight: 600; letter-spacing: 0.1em; text-transform: uppercase; padding: 0.7rem 1.5rem; border: none; cursor: pointer; transition: all 0.15s; white-space: nowrap; }}
    .btn-add:hover {{ background: #00ffaa; box-shadow: 0 0 20px rgba(0,255,148,0.3); }}
    .table-section {{ background: var(--surface); border: 1px solid var(--border); }}
    table {{ width: 100%; border-collapse: collapse; }}
    th {{ font-size: 0.58rem; letter-spacing: 0.18em; text-transform: uppercase; color: var(--muted); padding: 0.9rem 1.2rem; text-align: left; border-bottom: 1px solid var(--border); }}
    td {{ font-size: 0.78rem; padding: 0.95rem 1.2rem; border-bottom: 1px solid rgba(20,30,40,0.8); color: var(--text); }}
    tr:last-child td {{ border-bottom: none; }}
    tr:hover td {{ background: rgba(0,255,148,0.02); }}
    .badge {{ font-size: 0.58rem; letter-spacing: 0.12em; text-transform: uppercase; padding: 0.25rem 0.6rem; background: rgba(0,255,148,0.08); color: var(--accent); border: 1px solid rgba(0,255,148,0.2); }}
    .btn-remove {{ font-family: var(--mono); font-size: 0.65rem; letter-spacing: 0.1em; text-transform: uppercase; padding: 0.3rem 0.8rem; background: transparent; color: var(--red); border: 1px solid rgba(255,45,85,0.3); cursor: pointer; transition: all 0.15s; }}
    .btn-remove:hover {{ background: rgba(255,45,85,0.1); border-color: var(--red); }}
    .empty {{ color: var(--muted); font-size: 0.75rem; text-align: center; padding: 2rem !important; }}
    footer {{ margin-top: 3rem; padding-top: 1.5rem; border-top: 1px solid var(--border); font-size: 0.6rem; letter-spacing: 0.12em; color: var(--muted); text-transform: uppercase; display: flex; justify-content: space-between; }}
    .dot {{ display: inline-block; width: 6px; height: 6px; border-radius: 50%; background: var(--accent); box-shadow: 0 0 6px var(--accent); margin-right: 0.4rem; animation: blink 2s infinite; }}
    @keyframes blink {{ 0%,100%{{opacity:1}} 50%{{opacity:0.3}} }}
  </style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <div class="logo">OPS<span>CORE</span></div>
      <div style="font-size:0.6rem;letter-spacing:0.15em;color:var(--muted);margin-top:0.3rem;">INFRASTRUCTURE ADMIN PANEL</div>
    </div>
    <div class="header-meta">
      <div class="label">Approved Users</div>
      <div class="count">{count:02d}</div>
    </div>
  </header>

  {msg_html}

  <div class="add-section">
    <div class="section-title">Grant Access — connector + config emailed automatically on approval</div>
    <form method="POST" action="/add">
      <div class="input-row">
        <input type="email" name="email" placeholder="user@example.com" required />
        <button type="submit" class="btn-add">Add User →</button>
      </div>
    </form>
  </div>

  <div class="table-section">
    <table>
      <thead>
        <tr>
          <th>Email</th>
          <th>Status</th>
          <th>Action</th>
        </tr>
      </thead>
      <tbody>{rows}</tbody>
    </table>
  </div>

  <footer>
    <span><span class="dot"></span>MCP Server Active · /validate endpoint live</span>
    <span>OpsCore v1.0</span>
  </footer>
</div>
</body>
</html>""")


# ── Add user ──────────────────────────────────────────────────────
@app.post("/add")
async def add_user(request: Request, email: str = Form(...)):
    users = load_users()
    if email in users:
        return await dashboard(request, error=f"{email} already has access.")
    users[email] = {"email": email}
    save_users(users)
    try:
        send_approval_email(email)
        msg = f"Access granted to {email} — connector + config email sent."
    except Exception as e:
        msg = f"Access granted to {email} — email failed: {e}"
    return await dashboard(request, message=msg)


# ── Remove user ───────────────────────────────────────────────────
@app.post("/remove")
async def remove_user(request: Request, email: str = Form(...)):
    users = load_users()
    if email not in users:
        return await dashboard(request, error=f"{email} not found.")
    del users[email]
    save_users(users)
    try:
        send_revocation_email(email)
        msg = f"Access revoked for {email} — revocation email sent."
    except Exception as e:
        msg = f"Access revoked for {email} — email failed: {e}"
    return await dashboard(request, message=msg)