"""Tests for health check route"""

from unittest.mock import patch
from tests.conftest import parse_response


class TestHealthCheck:
    @patch("src.routes.health.check_slack_connection")
    def test_healthy(self, mock_check, client):
        mock_check.return_value = {
            "connected": True,
            "team": "TestTeam",
            "user": "bot",
            "bot_id": "B123"
        }
        resp = client.get("/health")
        body, code = parse_response(resp)
        assert code == 200
        assert body["message"] == "Service is healthy"
        assert body["data"]["status"] == "healthy"
        assert body["data"]["slack_connection"]["connected"] is True

    @patch("src.routes.health.check_slack_connection")
    def test_unhealthy(self, mock_check, client):
        mock_check.return_value = {
            "connected": False,
            "error": "invalid_auth"
        }
        resp = client.get("/health")
        body, code = parse_response(resp)
        assert code == 503
        assert body["data"]["status"] == "unhealthy"


class TestLiveness:
    @patch("src.routes.health.check_slack_connection")
    def test_healthz_never_calls_slack(self, mock_check, client):
        resp = client.get("/healthz")
        body, code = parse_response(resp)
        assert code == 200
        assert body["data"]["status"] == "alive"
        mock_check.assert_not_called()

    @patch("src.routes.health.check_slack_connection")
    def test_health_degraded_is_a_real_503(self, mock_check, client):
        mock_check.return_value = {"connected": False, "error": "invalid_auth"}
        assert client.get("/health").status_code == 503


class TestProbeRateLimit:
    @patch("src.routes.health.check_slack_connection")
    def test_healthz_is_exempt_but_health_is_limited(self, mock_check, monkeypatch):
        monkeypatch.setattr("src.app.RATE_LIMIT_ENABLED", True)
        mock_check.return_value = {"connected": True}
        from src.app import create_app
        client = create_app().test_client()
        assert all(client.get("/healthz").status_code == 200 for _ in range(30))
        codes = [client.get("/health").status_code for _ in range(11)]
        assert codes[:10] == [200] * 10
        assert codes[10] == 429
