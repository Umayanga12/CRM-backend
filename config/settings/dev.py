"""
Development settings.
"""
from .base import *  # noqa: F401, F403
import os

DEBUG = True

ALLOWED_HOSTS = ['localhost', '127.0.0.1']

# Use local file storage when S3 env vars are absent
if not AWS_ACCESS_KEY_ID or not AWS_STORAGE_BUCKET_NAME:  # noqa: F405
    STORAGES = {
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }
    MEDIA_URL = '/media/'
    MEDIA_ROOT = BASE_DIR / 'media'  # noqa: F405
else:
    STORAGES = {
        "default": {"BACKEND": "storages.backends.s3boto3.S3Boto3Storage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }
