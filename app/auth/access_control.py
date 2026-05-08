import json
from pathlib import Path

USERS_FILE = Path(__file__).parent.parent.parent / "users.json"

def validate_user(email: str) -> bool:
    if not email:
        return False
    if not USERS_FILE.exists():
        return False
    users = json.loads(USERS_FILE.read_text())
    return email in users