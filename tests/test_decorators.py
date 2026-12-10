"""Tests for API key authentication decorator"""

from unittest.mock import patch


class TestRequireApiKey:
    @patch("src.decorators.API_KEY", "test-api-key")
    def test_no_api_key_returns_401(self, client, no_auth_headers):
        resp = client.post("/generate-qr", headers=no_auth_headers, json={
            "apk_url": "https://example.com/app.apk",
            "channel": "#test"
        })
        assert resp.status_code == 401
        assert resp.get_json()["code"] == 401

    @patch("src.decorators.API_KEY", "test-api-key")
    def test_invalid_api_key_returns_403(self, client):
        headers = {"X-API-Key": "wrong-key", "Content-Type": "application/json"}
        resp = client.post("/generate-qr", headers=headers, json={
            "apk_url": "https://example.com/app.apk",
            "channel": "#test"
        })
        assert resp.status_code == 403
        assert resp.get_json()["code"] == 403

    @patch("src.decorators.API_KEY", "test-api-key")
    @patch("src.routes.qr.send_qr_to_slack")
    def test_valid_api_key_passes(self, mock_send, client):
        mock_send.return_value = {"file": {"id": "F1"}}
        headers = {"X-API-Key": "test-api-key", "Content-Type": "application/json"}
        resp = client.post("/generate-qr", headers=headers, json={
            "apk_url": "https://example.com/app.apk",
            "channel": "#test"
        })
        assert resp.status_code == 200

    @patch("src.decorators.API_KEY", "")
    @patch("src.routes.qr.send_qr_to_slack")
    def test_no_api_key_configured_skips_auth(self, mock_send, client):
        mock_send.return_value = {"file": {"id": "F1"}}
        resp = client.post("/generate-qr", headers={"Content-Type": "application/json"}, json={
            "apk_url": "https://example.com/app.apk",
            "channel": "#test"
        })
        assert resp.status_code == 200

    @patch("src.decorators.API_KEY", "test-api-key")
    def test_non_ascii_api_key_is_403_not_500(self, client):
        headers = {"X-API-Key": "caf\u00e9", "Content-Type": "application/json"}
        resp = client.post("/generate-qr", headers=headers, json={
            "apk_url": "https://example.com/app.apk",
            "channel": "#test"
        })
        assert resp.status_code == 403

    @patch("src.decorators.hmac.compare_digest", return_value=False)
    @patch("src.decorators.API_KEY", "test-api-key")
    def test_key_is_compared_in_constant_time(self, mock_compare, client):
        resp = client.post("/generate-qr", headers={"X-API-Key": "test-api-key"}, json={})
        assert resp.status_code == 403
        mock_compare.assert_called_once_with(b"test-api-key", b"test-api-key")
