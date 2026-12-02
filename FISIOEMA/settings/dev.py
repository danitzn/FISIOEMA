"""Desarrollo local."""
from .base import *  # noqa: F401,F403
from .base import ALLOWED_HOSTS as _HOSTS, SECRET_KEY as _KEY

DEBUG = True
# Solo para desarrollo: en cualquier otro entorno la clave debe venir de DJANGO_SECRET_KEY.
SECRET_KEY = _KEY or 'django-insecure-solo-para-desarrollo-local'
ALLOWED_HOSTS = _HOSTS or ['localhost', '127.0.0.1', '[::1]']
