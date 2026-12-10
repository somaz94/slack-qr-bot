"""Request validation for the QR routes.

Each check returns an error message for a 400, or None when the input is fine.
A bad request is the caller's fault, so it never reaches the renderer or Slack.
"""

import qrcode
from PIL import ImageColor
from qrcode.exceptions import DataOverflowError

from .config import QR_MAX_SIDE_PX

# The QR is scanned by a phone browser, so only real web URLs make sense.
ALLOWED_URL_SCHEMES = ('http://', 'https://')

# The caps bound MEMORY. box_size multiplies both dimensions, so the bitmap grows
# quadratically while the request stays a few bytes (box_size=1000 draws
# 33,000 x 33,000 px). The per-field caps reject the obvious cases;
# QR_MAX_SIDE_PX is what actually bounds a render, because the side also grows
# with the URL and any colour but black-on-white renders RGB at 4 bytes per pixel.
MIN_BOX_SIZE = 1
MAX_BOX_SIZE = 100
MIN_BORDER = 0
MAX_BORDER = 32
DEFAULT_BOX_SIZE = 10
DEFAULT_BORDER = 4

# qrcode cannot encode much past this at all (~2,953 bytes), and no download link needs more.
MAX_APK_URL_BYTES = 2048

_QR_SIZE_FIELDS = (
    ('box_size', MIN_BOX_SIZE, MAX_BOX_SIZE),
    ('border', MIN_BORDER, MAX_BORDER),
)
_QR_COLOR_FIELDS = ('fill_color', 'back_color')


def missing_fields(data, *required):
    """Return the required fields absent from a JSON body.

    A body that is not an object (`5`, `true`, a list, or no JSON at all) holds
    no fields, so every required one is missing; indexing it used to be a 500.
    """
    if not isinstance(data, dict):
        return list(required)
    return [name for name in required if name not in data]


def validate_apk_url(url):
    """Return an error message if `url` is not a usable download link."""
    if not isinstance(url, str) or not url.strip():
        return "apk_url must be a non-empty string"
    if not url.strip().lower().startswith(ALLOWED_URL_SCHEMES):
        return "apk_url must start with http:// or https://"
    if len(url.encode('utf-8')) > MAX_APK_URL_BYTES:
        return f"apk_url must be at most {MAX_APK_URL_BYTES} bytes"
    return None


def validate_qr_options(options):
    """Return an error message if `qr_options` would break or overwhelm the renderer.

    Booleans are rejected although `isinstance(True, int)` holds: `box_size: true`
    would render an unscannable 1-pixel-per-module QR.
    """
    if options is None:
        return None
    if not isinstance(options, dict):
        return "qr_options must be an object"

    for name, low, high in _QR_SIZE_FIELDS:
        if name not in options:
            continue
        value = options[name]
        if isinstance(value, bool) or not isinstance(value, int):
            return f"{name} must be an integer"
        if value < low or value > high:
            return f"{name} must be between {low} and {high}"

    for name in _QR_COLOR_FIELDS:
        if name not in options:
            continue
        value = options[name]
        if not isinstance(value, str):
            return f"{name} must be a string"
        try:
            ImageColor.getrgb(value)
        except ValueError:
            return f"{name} is not a recognized color"

    return None


def build_qr(url, box_size=DEFAULT_BOX_SIZE, border=DEFAULT_BORDER):
    """Build the QR matrix for `url`. The renderer and the size check share it, so they measure the same QR."""
    qr = qrcode.QRCode(version=1, error_correction=qrcode.constants.ERROR_CORRECT_L,
                       box_size=box_size, border=border)
    qr.add_data(url)
    qr.make(fit=True)
    return qr


def validate_qr_render(url, options):
    """Return an error message if the QR for `url` would be drawn wider than QR_MAX_SIDE_PX.

    Run it after `validate_apk_url` and `validate_qr_options`, which leave a
    bounded URL and integer sizes to measure.
    """
    options = options or {}
    box_size = options.get('box_size', DEFAULT_BOX_SIZE)
    border = options.get('border', DEFAULT_BORDER)
    try:
        modules = build_qr(url).modules_count
    # With fit=True, qrcode reports overflow as a ValueError ("Invalid version ...").
    except (ValueError, DataOverflowError):
        return "apk_url is too long to encode as a QR code"
    side = (modules + 2 * border) * box_size
    if side > QR_MAX_SIDE_PX:
        return f"QR image would be {side}px wide (max {QR_MAX_SIDE_PX}px); lower box_size or border"
    return None


def validate_qr_request(url, options=None):
    """Run the URL, options and render-size checks in order; return the first error."""
    return validate_apk_url(url) or validate_qr_options(options) or validate_qr_render(url, options)
