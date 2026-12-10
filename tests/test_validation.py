"""Tests for request validation"""

from unittest.mock import patch

import pytest

from src import validation
from src.validation import (MAX_APK_URL_BYTES, build_qr, missing_fields, validate_apk_url,
                            validate_qr_options, validate_qr_render, validate_qr_request)

URL = "https://example.com/app.apk"


class TestMissingFields:
    def test_all_present(self):
        assert missing_fields({"a": 1, "b": 2}, "a", "b") == []

    def test_some_missing(self):
        assert missing_fields({"a": 1}, "a", "b") == ["b"]

    @pytest.mark.parametrize("body", [None, 5, True, "text", [1, 2], {}])
    def test_non_object_or_empty_body_misses_everything(self, body):
        assert missing_fields(body, "a", "b") == ["a", "b"]


class TestValidateApkUrl:
    @pytest.mark.parametrize("url", [URL, "http://example.com/a.apk", "  HTTPS://EXAMPLE.COM/A.APK "])
    def test_valid(self, url):
        assert validate_apk_url(url) is None

    @pytest.mark.parametrize("url", [None, 5, "", "   ", ["x"]])
    def test_not_a_string_or_blank(self, url):
        assert validate_apk_url(url) == "apk_url must be a non-empty string"

    @pytest.mark.parametrize("url", ["javascript:alert(1)", "ftp://example.com/a.apk", "example.com"])
    def test_scheme(self, url):
        assert "http:// or https://" in validate_apk_url(url)

    def test_byte_limit(self):
        base = "https://example.com/"
        assert validate_apk_url(base + "a" * (MAX_APK_URL_BYTES - len(base))) is None
        assert "at most" in validate_apk_url(base + "a" * (MAX_APK_URL_BYTES - len(base) + 1))

    def test_byte_limit_counts_utf8_bytes(self):
        base = "https://example.com/"
        # Each "é" is 2 bytes, so this is under the limit in characters but over it in bytes.
        assert "at most" in validate_apk_url(base + "é" * MAX_APK_URL_BYTES)


class TestValidateQrOptions:
    @pytest.mark.parametrize("options", [None, {}, {"box_size": 1, "border": 0},
                                         {"box_size": 100, "border": 32, "fill_color": "#000000",
                                          "back_color": "white"}])
    def test_valid(self, options):
        assert validate_qr_options(options) is None

    def test_not_an_object(self):
        assert validate_qr_options([1]) == "qr_options must be an object"

    @pytest.mark.parametrize("value", [True, "10", 1.5, None])
    def test_size_must_be_integer(self, value):
        assert validate_qr_options({"box_size": value}) == "box_size must be an integer"

    @pytest.mark.parametrize("options,field", [({"box_size": 0}, "box_size"), ({"box_size": 101}, "box_size"),
                                               ({"border": -1}, "border"), ({"border": 33}, "border")])
    def test_size_range(self, options, field):
        assert validate_qr_options(options).startswith(f"{field} must be between")

    def test_color_type(self):
        assert validate_qr_options({"fill_color": 0}) == "fill_color must be a string"

    def test_color_unknown(self):
        assert validate_qr_options({"back_color": "not-a-colour"}) == "back_color is not a recognized color"


class TestValidateQrRender:
    def test_defaults_fit(self):
        assert validate_qr_render(URL, None) is None

    def test_side_formula(self):
        modules = build_qr(URL).modules_count
        side = (modules + 2 * 32) * 100
        assert validate_qr_render(URL, {"box_size": 100, "border": 32}) == (
            f"QR image would be {side}px wide (max 3000px); lower box_size or border")

    def test_exact_limit_is_allowed(self):
        modules = build_qr(URL).modules_count
        with patch.object(validation, "QR_MAX_SIDE_PX", (modules + 8) * 20):
            assert validate_qr_render(URL, {"box_size": 20, "border": 4}) is None
            assert validate_qr_render(URL, {"box_size": 21, "border": 4}) is not None

    def test_url_too_long_to_encode(self):
        assert validate_qr_render("https://" + "a" * 3000, None) == "apk_url is too long to encode as a QR code"


class TestValidateQrRequest:
    def test_valid(self):
        assert validate_qr_request(URL, {"box_size": 10}) is None

    def test_url_checked_first(self):
        assert "http://" in validate_qr_request("ftp://x", {"box_size": "big"})

    def test_options_checked_before_render(self):
        assert validate_qr_request(URL, {"box_size": 1000}) == "box_size must be between 1 and 100"
