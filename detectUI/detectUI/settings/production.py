"""Settings for deployment."""

from os import environ

from .base import * 

DEBUG = False
SECRET_KEY = environ["SECRET_KEY"]

# Enable these once the public endpoint serves HTTPS.
# SECURE_SSL_REDIRECT = True
# SESSION_COOKIE_SECURE = True
# CSRF_COOKIE_SECURE = True
# SECURE_HSTS_SECONDS = 3600

# Enable only if a trusted reverse proxy strips incoming X-Forwarded-Proto
# headers and sets the header itself.
# SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
