from __future__ import annotations

import streamlit as st
import streamlit_authenticator as stauth


def ensure_authenticated() -> str:
    """Require successful authentication before rendering the app.

    Returns:
        str: Username supplied by the authenticator.

    Raises:
        RuntimeError: If required secrets are missing.
    """
    try:
        users = st.secrets["credentials"]["users"]
        cookie = st.secrets["cookie"]
    except Exception as exc:  # pragma: no cover - configuration guard
        raise RuntimeError(
            "Streamlit secrets for authentication are not configured"
        ) from exc

    credentials = {"usernames": {}}
    for user in users:
        credentials["usernames"][user["username"]] = {
            "name": user["name"],
            "password": user["password"],
        }

    authenticator = stauth.Authenticate(
        credentials=credentials,
        cookie_name=cookie["name"],
        key=cookie["key"],
        cookie_expiry_days=int(cookie["expiry_days"]),
    )

    name, auth_status, username = authenticator.login("Вход", "main")
    if auth_status is False:
        st.error("Неверные учетные данные")
        st.stop()
    if auth_status is None:
        st.warning("Пожалуйста, войдите")
        st.stop()

    st.sidebar.write(f"👤 {name}")
    if st.sidebar.button("Выйти", key="logout_btn"):
        authenticator.logout("Вы вышли", "sidebar")
        st.stop()
    return username
