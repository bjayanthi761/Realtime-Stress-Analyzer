import pytest
from auth_logic import login

# -------------------------
# LOGIN UNIT TESTS
# -------------------------

def test_valid_login():
    assert login("admin", "admin123") == True

def test_invalid_password():
    assert login("admin", "wrongpass") == False

def test_invalid_username():
    assert login("unknown", "admin123") == False

def test_empty_username():
    assert login("", "admin123") == False

def test_empty_password():
    assert login("admin", "") == False
