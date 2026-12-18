"""Gumroad license gate. The rest of the app does not run until this passes."""

from __future__ import annotations

import requests
import streamlit as st

APP_NAME = "Data Cleaning Tool"


def _secret(name: str) -> str:
    """Read one setting from Streamlit secrets; empty when unset or no secrets file."""
    try:
        return str(st.secrets.get(name, "")).strip()
    except Exception:  # no secrets.toml at all
        return ""


def _settings() -> tuple[str, list[str]]:
    """Buy link and the Gumroad product ids that unlock this app.

    Set in .streamlit/secrets.toml (or the Streamlit Cloud secrets box):
      GUMROAD_BUY_URL     public sales page, e.g. https://you.gumroad.com/l/data-cleaner
      GUMROAD_PRODUCT_ID  this app's own product ($19)
      GUMROAD_BUNDLE_ID   optional "Complete Toolkit" bundle ($29) that unlocks both tools
    """
    ids = [i for i in (_secret("GUMROAD_PRODUCT_ID"), _secret("GUMROAD_BUNDLE_ID")) if i]
    return _secret("GUMROAD_BUY_URL"), ids


def verify_license(key: str, product_ids: list[str]) -> dict:
    """Try the key against every allowed product id. Return the first success."""
    for pid in product_ids:
        try:
            resp = requests.post(
                "https://api.gumroad.com/v2/licenses/verify",
                data={
                    "product_id": pid,
                    "license_key": key.strip(),
                    "increment_uses_count": "false",
                },
                timeout=10,
            )
            data = resp.json()
            if data.get("success"):
                return data
        except (requests.RequestException, ValueError):
            continue
    return {"success": False}


def license_gate() -> bool:
    if st.session_state.get("licensed"):
        return True

    buy_url, product_ids = _settings()
    st.title(f"🔑 Unlock {APP_NAME}")
    if not product_ids:
        st.info(f"{APP_NAME} is not on sale yet. Check back soon.")
        return False

    st.write(f"{APP_NAME} — $19 · Complete Toolkit (both tools) — $29")
    if buy_url:
        st.link_button("Buy a license →", buy_url)

    key = st.text_input("License key", placeholder="XXXX-XXXX-XXXX-XXXX")

    if st.button("Verify", type="primary"):
        if not key.strip():
            st.warning("Please paste your license key.")
            return False
        data = verify_license(key, product_ids)
        if data.get("success"):
            purchase = data.get("purchase", {})
            if purchase.get("refunded") or purchase.get("chargebacked"):
                st.error("This license has been refunded or chargebacked.")
                return False
            st.session_state["licensed"] = True
            st.session_state["license_key"] = key.strip()
            st.rerun()
        else:
            st.error("Invalid license key. Check your Gumroad receipt.")
    return False
