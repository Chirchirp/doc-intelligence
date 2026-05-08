"""
Document Intelligence RAG Platform — Object Storage Client
Wraps MinIO (local) / AWS S3 (production) for document storage
"""
import io
import asyncio
from typing import Optional
import structlog
from minio import Minio
from minio.error import S3Error

from app.core.config import settings

logger = structlog.get_logger()


class StorageClient:
    """
    Async-friendly wrapper around MinIO client.
    All I/O runs in a thread executor to avoid blocking the async event loop.
    """

    def __init__(self):
        self._client: Optional[Minio] = None

    def _get_client(self) -> Minio:
        if self._client is None:
            self._client = Minio(
                endpoint=settings.MINIO_ENDPOINT,
                access_key=settings.MINIO_ROOT_USER,
                secret_key=settings.MINIO_ROOT_PASSWORD,
                secure=settings.MINIO_USE_SSL,
            )
        return self._client

    async def ensure_bucket(self, bucket: str):
        """Create bucket if it doesn't exist."""
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, self._ensure_bucket_sync, bucket)

    def _ensure_bucket_sync(self, bucket: str):
        client = self._get_client()
        if not client.bucket_exists(bucket):
            client.make_bucket(bucket)
            logger.info("storage_bucket_created", bucket=bucket)

    async def upload(
        self,
        bucket: str,
        key: str,
        data: bytes,
        content_type: str = "application/octet-stream",
    ):
        """Upload bytes to object storage."""
        await self.ensure_bucket(bucket)
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(
            None,
            lambda: self._get_client().put_object(
                bucket_name=bucket,
                object_name=key,
                data=io.BytesIO(data),
                length=len(data),
                content_type=content_type,
            )
        )
        logger.debug("storage_upload_complete", bucket=bucket, key=key, size=len(data))

    async def download(self, bucket: str, key: str) -> bytes:
        """Download bytes from object storage."""
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None,
            lambda: self._get_client().get_object(bucket_name=bucket, object_name=key),
        )
        data = response.read()
        response.close()
        response.release_conn()
        return data

    async def delete(self, bucket: str, key: str):
        """Delete an object from storage."""
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(
            None,
            lambda: self._get_client().remove_object(bucket_name=bucket, object_name=key),
        )
        logger.debug("storage_delete_complete", bucket=bucket, key=key)

    async def get_presigned_url(self, bucket: str, key: str, expires_hours: int = 1) -> str:
        """Generate a temporary download URL."""
        from datetime import timedelta
        loop = asyncio.get_event_loop()
        url = await loop.run_in_executor(
            None,
            lambda: self._get_client().presigned_get_object(
                bucket_name=bucket,
                object_name=key,
                expires=timedelta(hours=expires_hours),
            )
        )
        return url


# Global singleton
storage_client = StorageClient()
