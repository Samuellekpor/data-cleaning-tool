"""Smoke test: the app imports and renders its first screen without an exception."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parent.parent / "app.py"


def test_app_renders_upload_screen():
    at = AppTest.from_file(str(APP), default_timeout=60)
    at.session_state["licensed"] = True
    at.run()
    assert not at.exception, [e.value for e in at.exception]
