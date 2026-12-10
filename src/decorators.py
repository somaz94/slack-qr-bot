"""Flask decorators"""

import hmac
import logging
from functools import wraps
from flask import request
from flask_limiter.util import get_remote_address

from .config import API_KEY
from .utils import respond, unauthorized, forbidden

logger = logging.getLogger(__name__)


def _key_bytes(value):
    """Encode an API key for a constant-time compare without ever raising.

    werkzeug decodes headers as latin-1, so a header can carry code points a
    strict utf-8 encode refuses; `surrogateescape` keeps that a 403, not a 500.
    """
    return value.encode('utf-8', 'surrogateescape')


def require_api_key(f):
    """
    API key authentication decorator

    Requires authentication only when API_KEY environment variable is set.
    Validates API key passed via X-API-Key header.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Skip authentication if API key is not set
        if not API_KEY:
            return f(*args, **kwargs)

        # Check API key in headers
        provided_key = request.headers.get('X-API-Key')

        if not provided_key:
            logger.warning("API call without API key", extra={
                "remote_addr": get_remote_address(),
                "endpoint": request.endpoint
            })
            return respond(unauthorized("API key required"))

        # compare_digest raises TypeError on non-ASCII str, so compare bytes.
        if not hmac.compare_digest(_key_bytes(provided_key), _key_bytes(API_KEY)):
            logger.warning("API call with invalid API key", extra={
                "remote_addr": get_remote_address(),
                "endpoint": request.endpoint
            })
            return respond(forbidden("Invalid API key"))

        return f(*args, **kwargs)
    return decorated_function
