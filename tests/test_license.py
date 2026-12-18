import license


class _Resp:
    def __init__(self, payload):
        self._payload = payload

    def json(self):
        return self._payload


def test_bundle_key_unlocks_when_own_product_rejects(monkeypatch):
    seen = []

    def fake_post(url, data, timeout):
        seen.append(data["product_id"])
        return _Resp({"success": data["product_id"] == "bundle"})

    monkeypatch.setattr(license.requests, "post", fake_post)
    assert license.verify_license("KEY", ["single", "bundle"])["success"] is True
    assert seen == ["single", "bundle"]


def test_no_product_ids_never_calls_gumroad(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("Gumroad should not be called")

    monkeypatch.setattr(license.requests, "post", boom)
    assert license.verify_license("KEY", []) == {"success": False}
