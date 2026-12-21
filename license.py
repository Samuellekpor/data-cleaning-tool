"""Gumroad license gate. The rest of the app does not run until this passes."""

from __future__ import annotations

import requests
import streamlit as st

from ui import unlock_panel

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


def _max_uses() -> int:
    """Optional cap on unlocks per key (GUMROAD_MAX_USES). 0 means no limit.

    Gumroad counts one use each time the key unlocks a new browser session, so
    a cap also limits a real buyer who opens the tool often. Off by default to
    never lock out a paying customer; set it (e.g. 50) to stop wide sharing.
    """
    try:
        return max(0, int(_secret("GUMROAD_MAX_USES") or 0))
    except ValueError:
        return 0


def verify_license(key: str, product_ids: list[str], count_use: bool = False) -> dict:
    """Try the key against every allowed product id. Return the first success.

    When Gumroad never gives a readable answer (network down, timeout, server
    error), the result carries error="unreachable" so the buyer is told to try
    again instead of being told their paid key is invalid.
    """
    if not product_ids:
        return {"success": False}
    reached = False
    for pid in product_ids:
        try:
            resp = requests.post(
                "https://api.gumroad.com/v2/licenses/verify",
                data={
                    "product_id": pid,
                    "license_key": key.strip(),
                    "increment_uses_count": "true" if count_use else "false",
                },
                timeout=10,
            )
            data = resp.json()
        except (requests.RequestException, ValueError):
            continue
        if getattr(resp, "status_code", 200) >= 500:
            continue
        reached = True
        if data.get("success"):
            return data
    if reached:
        return {"success": False}
    return {"success": False, "error": "unreachable"}


def license_gate() -> bool:
    if st.session_state.get("licensed"):
        return True

    buy_url, product_ids = _settings()
    if not product_ids:
        unlock_panel(APP_NAME, on_sale=False, buy_url="")
        return False

    unlock_panel(APP_NAME, on_sale=True, buy_url=buy_url)
    key = st.text_input("License key", placeholder="XXXX-XXXX-XXXX-XXXX")

    if st.button("Verify", type="primary"):
        if not key.strip():
            st.warning("Please paste your license key.")
            return False
        max_uses = _max_uses()
        data = verify_license(key, product_ids, count_use=max_uses > 0)
        if data.get("success"):
            purchase = data.get("purchase", {})
            if purchase.get("refunded") or purchase.get("chargebacked"):
                st.error("This license has been refunded or chargebacked.")
                return False
            if max_uses and int(data.get("uses") or 0) > max_uses:
                st.error(
                    "This license key has reached its activation limit. "
                    "Reply to your Gumroad receipt and we'll sort it out."
                )
                return False
            st.session_state["licensed"] = True
            st.session_state["license_key"] = key.strip()
            st.rerun()
        elif data.get("error") == "unreachable":
            st.error(
                "We couldn't reach Gumroad to check your key. Please try again in a minute."
            )
        else:
            st.error("Invalid license key. Check your Gumroad receipt.")
    return False
