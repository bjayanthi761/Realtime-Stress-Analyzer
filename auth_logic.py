# auth_logic.py

USERS = {
    "admin": "admin123",
    "user1": "pass123"
}

def login(username, password):
    if not username or not password:
        return False
    if username in USERS and USERS[username] == password:
        return True
    return False
