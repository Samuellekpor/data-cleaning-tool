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


class _StatusResp(_Resp):
    def __init__(self, payload, status_code=200):
        super().__init__(payload)
        self.status_code = status_code


def test_network_failure_is_reported_as_unreachable_not_invalid(monkeypatch):
    def down(url, data, timeout):
        raise license.requests.ConnectionError("offline")

    monkeypatch.setattr(license.requests, "post", down)
    assert license.verify_license("KEY", ["single"]) == {
        "success": False,
        "error": "unreachable",
    }


def test_rejected_key_is_plain_invalid(monkeypatch):
    monkeypatch.setattr(
        license.requests,
        "post",
        lambda url, data, timeout: _StatusResp({"success": False}, 404),
    )
    assert license.verify_license("KEY", ["single"]) == {"success": False}


def test_uses_are_counted_only_when_a_cap_is_set(monkeypatch):
    sent = []

    def fake_post(url, data, timeout):
        sent.append(data["increment_uses_count"])
        return _Resp({"success": True, "uses": 1})

    monkeypatch.setattr(license.requests, "post", fake_post)
    license.verify_license("KEY", ["single"])
    license.verify_license("KEY", ["single"], count_use=True)
    assert sent == ["false", "true"]


def test_max_uses_defaults_to_no_limit(monkeypatch):
    monkeypatch.setattr(license, "_secret", lambda name: "")
    assert license._max_uses() == 0
    monkeypatch.setattr(license, "_secret", lambda name: "50")
    assert license._max_uses() == 50
    monkeypatch.setattr(license, "_secret", lambda name: "lots")
    assert license._max_uses() == 0
