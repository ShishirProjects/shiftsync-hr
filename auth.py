"""
auth.py — Password hashing and session helpers.
Uses bcrypt for secure password hashing.
"""

import bcrypt
import streamlit as st
from database import get_user_by_email


def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt()).decode()


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode(), hashed.encode())
    except Exception:
        return False


def login(email: str, password: str):
    """Attempt login. Returns user dict on success, None on failure."""
    user = get_user_by_email(email)
    if user and verify_password(password, user["password"]):
        return user
    return None


def set_session(user: dict):
    st.session_state["user"] = user
    st.session_state["logged_in"] = True


def logout():
    for key in ["user", "logged_in"]:
        st.session_state.pop(key, None)


def current_user():
    return st.session_state.get("user")


def is_logged_in():
    return st.session_state.get("logged_in", False)


def require_role(*roles):
    """Returns True if current user has one of the given roles."""
    u = current_user()
    return u and u["role"] in roles
