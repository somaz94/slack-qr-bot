"""Route Blueprint module"""

from .health import health_bp
from .qr import qr_bp
from .channels import channels_bp

__all__ = ['health_bp', 'qr_bp', 'channels_bp']
