"""Tests for QR code routes"""

from unittest.mock import patch

import pytest
from tests.conftest import parse_response


class TestGenerateQr:
    @patch("src.decorators.API_KEY", "")
    def test_missing_params(self, client):
        resp = client.post("/generate-qr", json={})
        body, code = parse_response(resp)
        assert code == 400

    @patch("src.decorators.API_KEY", "")
    def test_missing_channel(self, client):
        resp = client.post("/generate-qr", json={
            "apk_url": "https://example.com/app.apk"
        })
        body, code = parse_response(resp)
        assert code == 400

    @patch("src.decorators.API_KEY", "")
    def test_missing_apk_url(self, client):
        resp = client.post("/generate-qr", json={"channel": "#test"})
        body, code = parse_response(resp)
        assert code == 400

    @patch("src.decorators.API_KEY", "")
    @patch("src.routes.qr.send_qr_to_slack")
    def test_success(self, mock_send, client):
        mock_send.return_value = {"file": {"id": "F123"}}
        resp = client.post("/generate-qr", json={
            "apk_url": "https://example.com/app.apk",
            "channel": "#test",
            "build_number": "42"
        })
        body, code = parse_response(resp)
        assert code == 200
        assert body["data"]["file_id"] == "F123"

    @patch("src.decorators.API_KEY", "")
    @patch("src.routes.qr.send_qr_to_slack")
    def test_slack_error(self, mock_send, client):
        mock_send.side_effect = Exception("Slack API error")
        resp = client.post("/generate-qr", json={
            "apk_url": "https://example.com/app.apk",
            "channel": "#test"
        })
        body, code = parse_response(resp)
        assert code == 500


class TestBroadcastQr:
    @patch("src.decorators.API_KEY", "")
    def test_missing_params(self, client):
        resp = client.post("/generate-qr/broadcast", json={})
        body, code = parse_response(resp)
        assert code == 400

    @patch("src.decorators.API_KEY", "")
    def test_empty_channels(self, client):
        resp = client.post("/generate-qr/broadcast", json={
            "apk_url": "https://example.com/app.apk",
            "channels": []
        })
        body, code = parse_response(resp)
        assert code == 400

    @patch("src.decorators.API_KEY", "")
    def test_channels_not_list(self, client):
        resp = client.post("/generate-qr/broadcast", json={
            "apk_url": "https://example.com/app.apk",
            "channels": "#single"
        })
        body, code = parse_response(resp)
        assert code == 400

    @patch("src.decorators.API_KEY", "")
    @patch("src.routes.qr.send_qr_to_slack")
    def test_success(self, mock_send, client):
        mock_send.return_value = {"file": {"id": "F123"}}
        resp = client.post("/generate-qr/broadcast", json={
            "apk_url": "https://example.com/app.apk",
            "channels": ["#ch1", "#ch2"]
        })
        body, code = parse_response(resp)
        assert code == 200
        assert body["data"]["success_count"] == 2
        assert body["data"]["failed_count"] == 0

    @patch("src.decorators.API_KEY", "")
    @patch("src.routes.qr.send_qr_to_slack")
    def test_partial_failure(self, mock_send, client):
        mock_send.side_effect = [{"file": {"id": "F1"}}, Exception("fail")]
        resp = client.post("/generate-qr/broadcast", json={
            "apk_url": "https://example.com/app.apk",
            "channels": ["#ch1", "#ch2"]
        })
        body, code = parse_response(resp)
        assert code == 200
        assert body["data"]["success_count"] == 1
        assert body["data"]["failed_count"] == 1


class TestCustomQr:
    @patch("src.decorators.API_KEY", "")
    def test_missing_params(self, client):
        resp = client.post("/generate-qr/custom", json={})
        body, code = parse_response(resp)
        assert code == 400

    @patch("src.decorators.API_KEY", "")
    @patch("src.routes.qr.send_qr_to_slack")
    def test_success(self, mock_send, client):
        mock_send.return_value = {"file": {"id": "F456"}}
        resp = client.post("/generate-qr/custom", json={
            "apk_url": "https://example.com/app.apk",
            "channel": "#test",
            "qr_options": {"box_size": 15, "fill_color": "blue"}
        })
        body, code = parse_response(resp)
        assert code == 200
        assert body["data"]["file_id"] == "F456"

    @patch("src.decorators.API_KEY", "")
    @patch("src.routes.qr.send_qr_to_slack")
    def test_error(self, mock_send, client):
        mock_send.side_effect = Exception("Slack error")
        resp = client.post("/generate-qr/custom", json={
            "apk_url": "https://example.com/app.apk",
            "channel": "#test"
        })
        body, code = parse_response(resp)
        assert code == 500


class TestBroadcastAll:
    @patch("src.decorators.API_KEY", "")
    def test_missing_apk_url(self, client):
        resp = client.post("/generate-qr/broadcast-all", json={})
        body, code = parse_response(resp)
        assert code == 400

    @patch("src.decorators.API_KEY", "")
    @patch("src.routes.qr.get_bot_channels")
    def test_no_channels(self, mock_channels, client):
        mock_channels.return_value = []
        resp = client.post("/generate-qr/broadcast-all", json={
            "apk_url": "https://example.com/app.apk"
        })
        body, code = parse_response(resp)
        assert code == 400

    @patch("src.decorators.API_KEY", "")
    @patch("src.routes.qr.send_qr_to_slack")
    @patch("src.routes.qr.get_bot_channels")
    def test_success(self, mock_channels, mock_send, client):
        mock_channels.return_value = [
            {"id": "C1", "name": "ch1"},
            {"id": "C2", "name": "ch2"}
        ]
        mock_send.return_value = {"file": {"id": "F789"}}
        resp = client.post("/generate-qr/broadcast-all", json={
            "apk_url": "https://example.com/app.apk"
        })
        body, code = parse_response(resp)
        assert code == 200
        assert body["data"]["total_channels"] == 2
        assert body["data"]["success_count"] == 2

    @patch("src.decorators.API_KEY", "")
    @patch("src.routes.qr.get_bot_channels")
    def test_get_channels_error(self, mock_channels, client):
        mock_channels.side_effect = Exception("Slack down")
        resp = client.post("/generate-qr/broadcast-all", json={
            "apk_url": "https://example.com/app.apk"
        })
        body, code = parse_response(resp)
        assert code == 500

    @patch("src.decorators.API_KEY", "")
    @patch("src.routes.qr.send_qr_to_slack")
    @patch("src.routes.qr.get_bot_channels")
    def test_send_partial_failure(self, mock_channels, mock_send, client):
        mock_channels.return_value = [
            {"id": "C1", "name": "ch1"},
            {"id": "C2", "name": "ch2"}
        ]
        mock_send.side_effect = [{"file": {"id": "F1"}}, Exception("fail")]
        resp = client.post("/generate-qr/broadcast-all", json={
            "apk_url": "https://example.com/app.apk"
        })
        body, code = parse_response(resp)
        assert code == 200
        assert body["data"]["success_count"] == 1
        assert body["data"]["failed_count"] == 1


class TestRequestValidation:
    ROUTES = [
        ("/generate-qr", {"channel": "#test"}),
        ("/generate-qr/custom", {"channel": "#test"}),
        ("/generate-qr/broadcast", {"channels": ["#test"]}),
        ("/generate-qr/broadcast-all", {}),
    ]

    @pytest.mark.parametrize("path", [r[0] for r in ROUTES])
    @pytest.mark.parametrize("raw", [b"5", b"true", b"[1, 2]", b"null", b"not json"])
    @patch("src.decorators.API_KEY", "")
    @patch("src.routes.qr.get_bot_channels")
    @patch("src.routes.qr.send_qr_to_slack")
    def test_non_object_body_is_400(self, mock_send, mock_channels, path, raw, client):
        resp = client.post(path, data=raw, content_type="application/json")
        body, code = parse_response(resp)
        assert code == 400
        assert body["message"].startswith("Missing required parameter")
        mock_send.assert_not_called()

    @pytest.mark.parametrize("path,extra", ROUTES)
    @pytest.mark.parametrize("url,expected", [
        ("javascript:alert(1)", "http:// or https://"),
        ("https://example.com/" + "a" * 2100, "at most 2048 bytes"),
    ])
    @patch("src.decorators.API_KEY", "")
    @patch("src.routes.qr.get_bot_channels")
    @patch("src.routes.qr.send_qr_to_slack")
    def test_bad_url_is_400(self, mock_send, mock_channels, path, extra, url, expected, client):
        resp = client.post(path, json={"apk_url": url, **extra})
        body, code = parse_response(resp)
        assert code == 400
        assert expected in body["message"]
        mock_send.assert_not_called()
        mock_channels.assert_not_called()

    @pytest.mark.parametrize("path,extra", [r for r in ROUTES if "custom" in r[0] or "all" in r[0]])
    @pytest.mark.parametrize("options,expected", [
        ({"box_size": 100, "border": 32}, "px wide (max 3000px)"),
        ({"box_size": 1000}, "box_size must be between 1 and 100"),
        ({"fill_color": "nope"}, "fill_color is not a recognized color"),
    ])
    @patch("src.decorators.API_KEY", "")
    @patch("src.routes.qr.get_bot_channels")
    @patch("src.routes.qr.send_qr_to_slack")
    def test_bad_qr_options_are_400(self, mock_send, mock_channels, path, extra, options, expected, client):
        resp = client.post(path, json={"apk_url": "https://example.com/app.apk", "qr_options": options, **extra})
        body, code = parse_response(resp)
        assert code == 400
        assert expected in body["message"]
        mock_send.assert_not_called()
        mock_channels.assert_not_called()
