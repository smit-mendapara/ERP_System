"""
Development settings for School ERP project.
"""

from .base import *

DEBUG = True

# In development, relax CORS if needed, while maintaining secure credentials
CORS_ALLOW_ALL_ORIGINS = False

# Ensure media directory exists
MEDIA_ROOT.mkdir(parents=True, exist_ok=True)
STATIC_ROOT.mkdir(parents=True, exist_ok=True)
(BASE_DIR / 'static').mkdir(parents=True, exist_ok=True)
(BASE_DIR / 'templates').mkdir(parents=True, exist_ok=True)

# Email configuration for development (console backend using Django 6.1+ MAILERS)
MAILERS = {
    'default': {
        'BACKEND': 'django.core.mail.backends.console.EmailBackend',
    },
}
