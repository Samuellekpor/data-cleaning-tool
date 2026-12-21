"""Smoke test: the app imports and renders its first screen without an exception."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parent.parent / "app.py"


def test_app_renders_upload_screen():
    at = AppTest.from_file(str(APP), default_timeout=60)
    at.session_state["licensed"] = True
    at.run()
    assert not at.exception, [e.value for e in at.exception]


def test_unconfigured_license_shows_not_on_sale():
    at = AppTest.from_file(str(APP), default_timeout=60)
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    assert any("Not on sale yet" in m.value for m in at.markdown)


def test_license_screen_uses_the_app_theme():
    at = AppTest.from_file(str(APP), default_timeout=60)
    at.run()
    assert any("--era-bg" in m.value for m in at.markdown)


def test_license_screen_shows_offer_and_buy_link_when_on_sale():
    at = AppTest.from_file(str(APP), default_timeout=60)
    at.secrets["GUMROAD_PRODUCT_ID"] = "prod_123"
    at.secrets["GUMROAD_BUY_URL"] = "https://seller.gumroad.com/l/data-cleaner"
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    page = " ".join(m.value for m in at.markdown)
    assert "$19" in page and "https://seller.gumroad.com/l/data-cleaner" in page
    assert at.text_input[0].label == "License key"
