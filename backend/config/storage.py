"""
Custom Django storage backend for Cloudinary media files.
Handles both image assets (resource_type='image') and raw documents
(PDF, DOC, DOCX, etc. with resource_type='raw') under a single STORAGES['default'] backend.
"""

import os
import urllib.error
import urllib.request

import cloudinary
import cloudinary.api
import cloudinary.exceptions
import cloudinary.uploader
from cloudinary.utils import cloudinary_url, private_download_url
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.files.base import ContentFile
from django.core.files.storage import Storage
from django.utils.deconstruct import deconstructible

IMAGE_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.webp', '.gif', '.bmp', '.svg'}


@deconstructible
class CloudinaryMediaStorage(Storage):
    """Django File Storage backend backed by Cloudinary."""

    def __init__(self):
        self._configured = False

    def _ensure_configured(self):
        if self._configured:
            return
        cloud_name = getattr(settings, 'CLOUDINARY_CLOUD_NAME', '') or os.getenv('CLOUDINARY_CLOUD_NAME', '')
        api_key = getattr(settings, 'CLOUDINARY_API_KEY', '') or os.getenv('CLOUDINARY_API_KEY', '')
        api_secret = getattr(settings, 'CLOUDINARY_API_SECRET', '') or os.getenv('CLOUDINARY_API_SECRET', '')
        if not (cloud_name and api_key and api_secret):
            raise ImproperlyConfigured(
                "Cloudinary credentials (CLOUDINARY_CLOUD_NAME, CLOUDINARY_API_KEY, CLOUDINARY_API_SECRET) "
                "must be set when USE_CLOUDINARY=True."
            )
        cloudinary.config(
            cloud_name=cloud_name,
            api_key=api_key,
            api_secret=api_secret,
            secure=True,
        )
        self._configured = True

    @staticmethod
    def _normalize_name(name: str) -> str:
        return name.replace('\\', '/').lstrip('/')

    @staticmethod
    def _resource_type(name: str) -> str:
        ext = os.path.splitext(name)[1].lower()
        return 'image' if ext in IMAGE_EXTENSIONS else 'raw'

    @classmethod
    def _public_id(cls, name: str, resource_type: str) -> str:
        clean = cls._normalize_name(name)
        return os.path.splitext(clean)[0] if resource_type == 'image' else clean

    def get_available_name(self, name, max_length=None):
        # Upload paths already include UUIDs or intentionally overwrite (e.g. school/logo).
        return self._normalize_name(name)

    def _save(self, name, content):
        self._ensure_configured()
        clean_name = self._normalize_name(name)
        rtype = self._resource_type(clean_name)
        public_id = self._public_id(clean_name, rtype)

        if hasattr(content, 'seek'):
            content.seek(0)
        file_bytes = content.read()

        result = cloudinary.uploader.upload(
            (os.path.basename(clean_name), file_bytes),
            public_id=public_id,
            resource_type=rtype,
            overwrite=True,
        )

        if rtype == 'image' and result.get('format'):
            return f"{result['public_id']}.{result['format']}"
        return result['public_id']

    def _open(self, name, mode='rb'):
        self._ensure_configured()
        clean_name = self._normalize_name(name)
        rtype = self._resource_type(clean_name)
        public_id = self._public_id(clean_name, rtype)
        fmt = os.path.splitext(clean_name)[1].lstrip('.') if rtype == 'image' else ''
        url = private_download_url(public_id, fmt, resource_type=rtype, type='upload')
        try:
            with urllib.request.urlopen(url, timeout=30) as resp:
                return ContentFile(resp.read(), name=clean_name)
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                raise FileNotFoundError(f"Media file not found in Cloudinary: {clean_name}") from exc
            raise

    def url(self, name):
        self._ensure_configured()
        clean_name = self._normalize_name(name)
        rtype = self._resource_type(clean_name)
        if rtype == 'image':
            delivery_url, _ = cloudinary_url(
                clean_name,
                resource_type='image',
                secure=True,
                fetch_format='auto',
                quality='auto',
            )
        else:
            delivery_url, _ = cloudinary_url(
                clean_name,
                resource_type='raw',
                secure=True,
            )
        return delivery_url

    def exists(self, name):
        self._ensure_configured()
        clean_name = self._normalize_name(name)
        rtype = self._resource_type(clean_name)
        public_id = self._public_id(clean_name, rtype)
        try:
            cloudinary.api.resource(public_id, resource_type=rtype)
            return True
        except cloudinary.exceptions.NotFound:
            return False

    def delete(self, name):
        if not name:
            return
        self._ensure_configured()
        clean_name = self._normalize_name(name)
        rtype = self._resource_type(clean_name)
        public_id = self._public_id(clean_name, rtype)
        cloudinary.uploader.destroy(public_id, resource_type=rtype, invalidate=True)

    def size(self, name):
        self._ensure_configured()
        clean_name = self._normalize_name(name)
        rtype = self._resource_type(clean_name)
        public_id = self._public_id(clean_name, rtype)
        info = cloudinary.api.resource(public_id, resource_type=rtype)
        return info.get('bytes', 0)
